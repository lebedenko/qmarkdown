#!/usr/bin/env python3
"""Freeze a live session, then run one serial persistent-window attempt.

Desktop changes are made by the coordinator; finally restores all output settings.
No live client is started by freeze or offline tests.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import queue
import resource
import shutil
import selectors
import signal
import subprocess
import threading
import time

RUNTIME_SNAPSHOT = None

from diagnosis import (SCHEDULE, canonical, checkpoint, limits, protocol, reserve,
                       save, sha, verify_output, is_file_code, cached_sha)


def command(args):
    return subprocess.check_output(args, text=True, timeout=10)


def outputs():
    return json.loads(command(['wlr-randr', '--json']))


def mapped_runtime(pid):
    maps = Path(f'/proc/{pid}/maps').read_text()
    paths = set()
    for line in maps.splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) != 6 or not fields[5].startswith('/'):
            continue
        if fields[5].endswith(' (deleted)'):
            # Deleted executable/library mappings cannot be matched to disk.
            if is_file_code(fields[1], fields[5]):
                raise RuntimeError('running runtime has deleted code mappings')
            continue
        path = Path(fields[5])
        if path.is_file():
            paths.add(str(path))
    return dict(maps=maps, hashes={p: cached_sha(p) for p in sorted(paths)})


def observed_runtime(pid):
    if RUNTIME_SNAPSHOT is None:
        process = Path(f'/proc/{pid}')
        return dict(pid=int(pid), compositor=str((process / 'exe').resolve(strict=True)),
                    startTime=(process / 'stat').read_text().rsplit(')', 1)[1].split()[19],
                    **mapped_runtime(pid))
    # Ignore an in-progress final write; use only a complete JSONL record.
    with RUNTIME_SNAPSHOT.open('rb') as stream:
        stream.seek(0, 2)
        stream.seek(max(0, stream.tell() - 2 * 1024**2))
        lines = stream.read().decode('utf-8').splitlines(keepends=True)
    complete = [line for line in lines if line.endswith('\n')]
    if not complete:
        raise RuntimeError('no complete privileged runtime observation')
    row = json.loads(complete[-1])
    age = time.monotonic_ns() - row.pop('monoNs')
    row.pop('observerPid', None)
    if row['pid'] != int(pid) or not 0 <= age <= 3_000_000_000:
        raise RuntimeError('stale or wrong privileged runtime observation')
    if Path(row['compositor']).name != 'labwc':
        raise RuntimeError('wrong observed executable')
    return row


def inventory(binary):
    pids = command(['pgrep', '-x', 'labwc']).split()
    if len(pids) != 1:
        raise RuntimeError('require exactly one visible labwc process')
    pid = pids[0]
    runtime = observed_runtime(pid)
    exe = Path(runtime['compositor'])
    maps = runtime['maps']
    libraries = set(runtime['hashes']) | {str(exe), str(binary.resolve())}
    linked = command(['ldd', str(binary.resolve())])
    for line in linked.splitlines():
        for word in line.split():
            if word.startswith('/'):
                libraries.add(word)
    protocols = Path(command(['pkg-config', '--variable=pkgdatadir', 'wayland-protocols']).strip())
    for name in ('stable/xdg-shell/xdg-shell.xml', 'stable/viewporter/viewporter.xml',
                 'staging/fractional-scale/fractional-scale-v1.xml'):
        libraries.add(str(protocols / name))
    for path in Path(__file__).parent.iterdir():
        if path.is_file():
            libraries.add(str(path.resolve()))
    gpu = {}
    for path in Path('/sys/class/drm').glob('card*/device/driver'):
        gpu[str(path)] = str(path.resolve())
    gpu['pci'] = command(['lspci', '-nnk']) if shutil.which('lspci') else 'lspci unavailable'
    return dict(pid=int(pid), startTime=runtime['startTime'],
                compositor=str(exe), maps=maps, ldd=linked,
                hashes={p: cached_sha(p) for p in sorted(libraries)}, gpu=gpu,
                packages=command(['pacman', '-Q', 'labwc', 'sdl3', 'wayland', 'wayland-protocols']),
                kernel=command(['uname', '-a']))


def same_identity(current, frozen):
    # Anonymous memory mappings can grow; executable/file hashes define identity.
    return {k: v for k, v in current.items() if k not in ('maps', 'ldd')} == {k: v for k, v in frozen.items() if k not in ('maps', 'ldd')}


class Budget:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.started = clock()
        self.waited = 0
        self.paused = None

    @property
    def elapsed(self):
        return (self.clock() if self.paused is None else self.paused) - self.started - self.waited

    def pause(self):
        self.paused = self.clock()

    def resume(self):
        self.waited += self.clock() - self.paused
        self.paused = None


def restore(original):
    """Restore all outputs in one atomic wlr-randr configuration request."""
    args = ['wlr-randr']
    for output in original:
        args += ['--output', output['name']]
        args += ['--on' if output['enabled'] else '--off']
        modes = [m for m in output.get('modes', []) if m.get('current')]
        if modes:
            mode, = modes
            args += ['--mode', f"{mode['width']}x{mode['height']}@{mode['refresh']:.6f}Hz"]
        if output.get('position'):
            pos = output['position']
            args += ['--pos', f"{pos['x']},{pos['y']}"]
        if output.get('transform') is not None:
            args += ['--transform', output['transform']]
        if output.get('scale') is not None:
            args += ['--scale', str(output['scale'])]
        if output.get('adaptive_sync') is not None:
            args += ['--adaptive-sync', 'enabled' if output['adaptive_sync'] else 'disabled']
    subprocess.run(args, check=True, timeout=10)
    if canonical(outputs()) != canonical(original):
        raise RuntimeError('complete original output restoration failed')


def append(path, row):
    with path.open('a') as stream:
        stream.write(json.dumps(row) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def read_events(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def freeze(directory, build, target):
    original = outputs()  # Fail before creating a run directory without display.
    verify_output(original, original, target, next(o['scale'] for o in original if o['name'] == target))
    identities = {client: inventory(build / name) for client, name in
                  [('sdl', 'sdl3-probe'), ('direct', 'direct-probe')]}
    directory.mkdir(parents=True, exist_ok=False)
    save(directory / 'frozen.json', dict(original=original, identities=identities,
         schedule=SCHEDULE, target=target, build=str(build.resolve())))


def limit_address_space():
    # Linux does not enforce RLIMIT_RSS; use a stricter address-space ceiling as
    # well as observed RSS in the supervisor.
    resource.setrlimit(resource.RLIMIT_AS, (4 * 1024**3, 4 * 1024**3))


def run(directory, attempt, automatic=False):
    frozen = json.loads((directory / 'frozen.json').read_text())
    if frozen['schedule'] != SCHEDULE:
        raise RuntimeError('schedule drift')
    journal = directory / 'journal.jsonl'
    with (directory / 'lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        remaining = reserve(read_events(journal), attempt)
        cell, = [c for c in SCHEDULE if c['id'] == attempt]
        binary = Path(frozen['build']) / ('sdl3-probe' if cell['client'] == 'sdl' else 'direct-probe')
        identity = frozen['identities'][cell['client']]
        if not same_identity(inventory(binary), identity):
            raise RuntimeError('runtime identity drift')
        original = frozen['original']
        if canonical(outputs()) != canonical(original):
            raise RuntimeError('restore original configuration before starting attempt')
        folder = directory / attempt
        folder.mkdir(exist_ok=False)
        process = None
        client_runtime = None
        peak_rss = 0
        budget = Budget()
        failure = None
        trace, samples, results = [], [], []
        selector = selectors.DefaultSelector()
        pending = {}
        raw = (folder / 'receipts.jsonl').open('x')
        def pump():
            nonlocal peak_rss
            for key, _ in selector.select(.02):
                data = os.read(key.fd, 65536)
                if not data:
                    selector.unregister(key.fd)
                    continue
                pending[key.fd] += data
                while b'\n' in pending[key.fd]:
                    line, pending[key.fd] = pending[key.fd].split(b'\n', 1)
                    record = dict(monoNs=time.monotonic_ns(), channel=key.data,
                                  line=line.decode('utf-8', errors='replace'))
                    raw.write(json.dumps(record) + '\n'); raw.flush()
                    if key.data == 'stderr':
                        trace.append(record)
                    else:
                        samples.append(json.loads(record['line']))
            if process:
                status = Path(f'/proc/{process.pid}/status').read_text() if process.poll() is None else ''
                rss = next((int(l.split()[1]) * 1024 for l in status.splitlines() if l.startswith('VmRSS:')), 0)
                peak_rss = max(peak_rss, rss)
                limits(budget.elapsed, rss, remaining, alive=process.poll() is None)
        def wait_for_user(message):
            answer = queue.Queue()
            def read():
                try:
                    answer.put(input(message))
                except EOFError:
                    answer.put(None)
            threading.Thread(target=read, daemon=True).start()
            budget.pause()
            last_identity = time.monotonic()
            try:
                while answer.empty():
                    pump()
                    if time.monotonic() - last_identity >= 1:
                        outputs()  # Display loss must stop even during a user wait.
                        if not same_identity(inventory(binary), identity):
                            raise RuntimeError('runtime identity drift')
                        if client_runtime is not None and not same_identity(mapped_runtime(process.pid), client_runtime):
                            raise RuntimeError('client runtime identity drift')
                        last_identity = time.monotonic()
            finally:
                budget.resume()
            if answer.get() != 'ready':
                raise RuntimeError('coordinator interruption')
        def stop_signal(signum, frame):
            raise KeyboardInterrupt(f'signal {signum}')
        previous = {s: signal.signal(s, stop_signal) for s in (signal.SIGTERM, signal.SIGINT)}
        # Persist reservation before launch. Interrupted attempts are never retried.
        append(journal, dict(event='start', id=attempt, monoNs=time.monotonic_ns()))
        try:
            since = time.monotonic_ns()
            for index, scale in enumerate(cell['scales']):
                if automatic:
                    subprocess.run(['wlr-randr', '--output', frozen['target'], '--scale', str(scale)],
                                   check=True, timeout=10)
                else:
                    wait_for_user(f'Set {frozen["target"]} to {scale * 100:g}%; type ready: ')
                observed = outputs()
                verify_output(observed, original, frozen['target'], scale)
                if not same_identity(inventory(binary), identity):
                    raise RuntimeError('runtime identity drift')
                save(folder / f'output-{index}.json', observed)
                if process is None:
                    env = os.environ.copy()
                    env.update(WAYLAND_DEBUG='1', SDL_VIDEO_DRIVER='wayland', SDL_VIDEODRIVER='wayland')
                    for key in ('SDL_VIDEO_WAYLAND_SCALE_TO_DISPLAY', 'SDL_VIDEO_WAYLAND_SCALE_TO_DISPLAY_ENABLED'):
                        env.pop(key, None)
                    process = subprocess.Popen([str(binary)], stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, env=env, preexec_fn=limit_address_space)
                    for pipe, channel in ((process.stdout, 'stdout'), (process.stderr, 'stderr')):
                        os.set_blocking(pipe.fileno(), False)
                        selector.register(pipe, selectors.EVENT_READ, channel); pending[pipe.fileno()] = b''
                start = time.monotonic_ns()
                while time.monotonic_ns() - start < 10_000_000_000:
                    pump()
                end = start + 10_000_000_000
                verify_output(outputs(), original, frozen['target'], scale)
                if not same_identity(inventory(binary), identity):
                    raise RuntimeError('runtime identity drift')
                current_runtime = mapped_runtime(process.pid)
                if client_runtime is None:
                    client_runtime = current_runtime
                    save(folder / 'client-runtime.json', client_runtime)
                elif not same_identity(current_runtime, client_runtime):
                    raise RuntimeError('client runtime identity drift')
                parsed = protocol(trace)
                surfaces = {r['surfaceId'] for r in parsed['events'] if r['kind'] == 'create'}
                if len(surfaces) != 1:
                    raise RuntimeError('ambiguous fractional-scale surface identity')
                result = checkpoint(parsed, samples, start, end, surfaces.pop(), scale,
                                    initial=index == 0, since=since)
                result.update(index=index, requestedScale=scale, startNs=start, endNs=end, sinceNs=since, peakRSS=peak_rss)
                results.append(result)
                save(folder / f'checkpoint-{index}.json', result)
                print(json.dumps(result), flush=True)
                since = end
            if cell['client'] == 'sdl' and any(r['notification'] == 'missing' and
                    r['status'] == 'not-converged' and r['lifecycle'] == 'stable' for r in results):
                append(journal, dict(event='sdl-missing-notification', id=attempt))
        except BaseException as exc:
            failure = repr(exc)
            raise
        finally:
            try:
                if process is not None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill(); process.wait(timeout=5)
                    # Drain final protocol destruction records without liveness checks.
                    for pipe in (process.stdout, process.stderr):
                        rest = pending.get(pipe.fileno(), b'') + (pipe.read() or b'')
                        for line in rest.splitlines():
                            raw.write(json.dumps(dict(monoNs=time.monotonic_ns(),
                                channel='stdout' if pipe is process.stdout else 'stderr',
                                line=line.decode('utf-8', errors='replace'))) + '\n')
                        pipe.close()
                restore(original)
                save(folder / 'restoration.json', dict(verified=True, outputs=outputs()))
            except BaseException as exc:
                failure = f'{failure}; restoration/teardown: {exc!r}'
                raise
            finally:
                raw.close(); selector.close()
                # Incomplete/interrupted attempts consume remaining time conservatively.
                append(journal, dict(event='finish', id=attempt,
                     seconds=remaining if failure else budget.elapsed, peakRSS=peak_rss, error=failure))
                for s, handler in previous.items():
                    signal.signal(s, handler)


def main():
    global RUNTIME_SNAPSHOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runtime-snapshot', type=Path, help='fresh JSONL from privileged read-only observer')
    sub = parser.add_subparsers(dest='action', required=True)
    freeze_parser = sub.add_parser('freeze')
    freeze_parser.add_argument('directory', type=Path)
    freeze_parser.add_argument('build', type=Path)
    freeze_parser.add_argument('--output', required=True)
    run_parser = sub.add_parser('run')
    run_parser.add_argument('--automatic', action='store_true', help='owner-coordinated automatic scale changes')
    run_parser.add_argument('directory', type=Path)
    run_parser.add_argument('attempt', choices=[c['id'] for c in SCHEDULE])
    args = parser.parse_args()
    RUNTIME_SNAPSHOT = args.runtime_snapshot
    if args.action == 'freeze':
        freeze(args.directory, args.build, args.output)
    else:
        run(args.directory, args.attempt, automatic=args.automatic)


if __name__ == '__main__':
    main()

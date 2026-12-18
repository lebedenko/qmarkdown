#!/usr/bin/env python3
"""Freeze then execute exactly fifty serial renderer attempts, without retries."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import time

from PIL import Image

from common import DEMO, HERE, load, module, save, sha
from contract import GATES, TRANSITIONS, aggregate, checkpoint, fresh_equality, reserve, schedule, validate_inputs
from prepare import MAX_BYTES, allocated
from readiness import build_inputs, qt_dependencies, qt_environment, verify_qt_paths, verify_receipts

diagnosis = module('diagnosis', DEMO / 'fractional-scale-diagnosis/diagnosis.py')
runtime = module('renderer_runtime', DEMO / 'fractional-scale-diagnosis/run.py')
study = module('renderer_historical_study', DEMO / 'scale-study-v2/study.py')


class Fatal(RuntimeError):
    """A cohort-wide safety/identity condition, rather than a renderer defect."""


def append(path, row):
    with path.open('a') as stream:
        stream.write(json.dumps(row) + '\n')
        stream.flush()
        os.fsync(stream.fileno())


def events(directory):
    path = directory / 'journal.jsonl'
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def executable(build, config):
    return build / config['role'] / ('skia-compare' if config['renderer'] == 'skia' else 'qt-compare')


def pixels_equal(left, right):
    with Image.open(left) as a, Image.open(right) as b:
        a, b = a.convert('RGBA'), b.convert('RGBA')
        return a.size == b.size and a.tobytes() == b.tobytes()


def change_scale(original, scale):
    changed = json.loads(json.dumps(original))
    enabled = [r for r in changed if r.get('enabled')]
    if len(enabled) != 1 or enabled[0]['name'] != 'DP-1':
        raise Fatal('unreliable sole-output identity')
    enabled[0]['scale'] = scale
    # Reuse the tested atomic complete-output writer and read-back verifier.
    try:
        runtime.restore(changed)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise Fatal('could not apply and verify the desktop scale') from exc
    return changed


def read_outputs():
    try:
        return runtime.outputs()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise Fatal('could not read live output configuration') from exc


def readiness(build):
    fonts = verify_receipts(build)
    stage, prefixes = build_inputs(build)
    if not all('input-check' in (build / 'source' / name).read_text() for name in ('qt.cpp', 'native.cpp')):
        raise ValueError('event instrumentation absent')
    return fonts, stage, prefixes, qt_dependencies(build, prefixes)


def freeze(build, directory, snapshot):
    if directory.exists():
        raise ValueError('freeze destination must be new; attempts cannot be retried')
    fonts, stage, prefixes, dependencies = readiness(build)
    runtime.RUNTIME_SNAPSHOT = snapshot
    original = read_outputs()
    enabled = [r for r in original if r.get('enabled')]
    if [r['name'] for r in enabled] != ['DP-1']:
        raise Fatal('DP-1 must be the sole enabled output')
    study.output_scale(original, enabled[0]['scale'])
    attempts = schedule()
    binaries = sorted({executable(build, r['config']) for r in attempts})
    inventories = {str(p): runtime.inventory(p) for p in binaries}
    paths = set()
    for root in (HERE, build / 'source', stage, *prefixes.values(), build / 'skia'):
        paths.update(p.resolve() for p in root.rglob('*') if p.is_file() and
                     '__pycache__' not in p.parts and '.git' not in p.parts)
    paths.update(binaries)
    paths.update(build / name for name in ('fixtures.json', 'caret-fixtures.json', 'offline-checks.json',
                                          'caret-checks.json', 'source-provenance.json', 'preparation-result.json'))
    for role in prefixes:
        paths.update(build / subdir / 'CMakeCache.txt' for subdir in (role, 'demo-' + role))
    for checks in dependencies.values():
        for file, linked in checks.items():
            paths.add(Path(file).resolve())
            paths.update(Path(p).resolve() for p in linked)
    paths.update(map(Path, fonts))
    # Freeze possible dynamic libraries before any client. A loaded, unfrozen library stops the cohort.
    for root in (Path('/usr/lib'), build):
        paths.update(p.resolve() for p in root.rglob('*.so*') if p.is_file())
    paths.update(Path(p) for value in inventories.values() for p in value['hashes'])
    identities = {str(p): sha(p) for p in sorted(paths)}
    directory.mkdir(parents=True)
    schedule_path = directory / 'schedule.json'
    save(schedule_path, attempts)
    save(directory / 'frozen.json', dict(build=str(build), original=original, inventories=inventories,
         identities=identities, runtimeSnapshot=str(snapshot) if snapshot else None,
         preparedStage=str(stage), qtPrefixes={role: str(prefix) for role, prefix in prefixes.items()},
         qtDependencies=dependencies, scheduleSha256=sha(schedule_path),
         maxLaunches=50, graphicalSeconds=7200, fixture='document'))
    print('Frozen 50 attempts; no graphical clients launched.', flush=True)


def verify_frozen(frozen):
    for path, expected in frozen['identities'].items():
        if diagnosis.cached_sha(Path(path)) != expected:
            raise Fatal('frozen identity changed: ' + path)
    for binary, identity in frozen['inventories'].items():
        try:
            current = runtime.inventory(Path(binary))
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
            raise Fatal('could not verify running compositor/GPU/library identity') from exc
        if not runtime.same_identity(current, identity):
            raise Fatal('running compositor/GPU/library identity drift')


class Client:
    def __init__(self, build, attempt, folder, frozen, cohort_start):
        self.attempt, self.folder, self.frozen = attempt, folder, frozen
        self.cohort_start = cohort_start
        self.rows, self.errors = [], []
        self.partial = b''
        self.peak = 0
        self.started = time.monotonic()
        self.out = (folder / 'stdout.jsonl').open('xb')
        self.err = (folder / 'wayland.log').open('xb')
        config = attempt['config']
        argv = [str(executable(build, config)), str(build / 'fixtures.json'), 'document',
                config['api'] if config['renderer'] == 'skia' else config['renderer'],
                str(folder), '--scale-live', '--motion-replay']
        env = study.environment(config)
        if config.get('qt'):
            env = qt_environment(env, Path(frozen['qtPrefixes'][config['role']]))
        self.process = subprocess.Popen(argv, env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=self.err, start_new_session=True)
        os.set_blocking(self.process.stdout.fileno(), False)
        save(folder / 'launch.json', dict(pid=self.process.pid, argv=argv))

    def pump(self):
        now = time.monotonic()
        if now - self.cohort_start >= 7200:
            raise Fatal('two-hour graphical budget exhausted')
        self.peak = max(self.peak, study.rss(self.process.pid))
        if self.peak >= 4 * 1024**3:
            raise Fatal('4 GiB observed-RSS limit')
        if now - self.started >= 120:
            raise TimeoutError('120-second process deadline')
        try:
            data = os.read(self.process.stdout.fileno(), 1024**2)
        except BlockingIOError:
            data = b''
        if data:
            self.out.write(data);self.out.flush();self.partial += data
            while b'\n' in self.partial:
                line, self.partial = self.partial.split(b'\n', 1)
                row = json.loads(line)
                if not isinstance(row, dict) or not isinstance(row.get('stage'), str):
                    raise ValueError('malformed client record')
                self.rows.append(row)
        if self.process.poll() is not None:
            raise RuntimeError('client exited before operation completion')

    def wait(self, predicate, seconds=10):
        start = time.monotonic()
        while not predicate():
            self.pump()
            if time.monotonic() - start >= seconds:
                raise TimeoutError('startup deadline' if seconds == 20 else 'operation/shutdown deadline')
            time.sleep(.005)

    def command(self, text, stage, label=None):
        before = len(self.rows)
        self.process.stdin.write((text + '\n').encode());self.process.stdin.flush()
        self.wait(lambda: any(r['stage'] == stage and (label is None or r.get('id') == label)
                              for r in self.rows[before:]))
        return self.rows[before:]

    def converge(self):
        until = time.monotonic() + 10
        while time.monotonic() < until:
            self.pump();time.sleep(.01)

    def loaded_identity(self, evidence_path=None):
        observation = runtime.mapped_runtime(self.process.pid)
        if evidence_path is not None:
            save(evidence_path, observation)
        config = self.attempt['config']
        if config.get('qt'):
            try:
                verify_qt_paths(observation['hashes'], Path(self.frozen['qtPrefixes'][config['role']]),
                                config['qt'], require_platform=True)
            except ValueError as exc:
                raise Fatal(str(exc)) from exc
        code = set()
        for line in observation['maps'].splitlines():
            fields = line.split(maxsplit=5)
            if len(fields) == 6 and fields[5].startswith('/') and diagnosis.is_file_code(fields[1], fields[5]):
                code.add(fields[5])
        for path, digest in observation['hashes'].items():
            expected = self.frozen['identities'].get(str(Path(path).resolve()))
            # Retain incidental data mappings such as glibc locale files in the raw observation.
            if (expected is not None or path in code) and expected != digest:
                raise Fatal('client mapped an unfrozen or changed file: ' + path)
        return observation

    def close(self):
        if self.process.poll() is None:
            try:
                self.process.stdin.write(b'quit\n');self.process.stdin.flush()
                start = time.monotonic()
                while self.process.poll() is None and time.monotonic() - start < 10:
                    self.pump();time.sleep(.005)
            except (RuntimeError, BrokenPipeError):
                pass
        if self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGKILL)
        self.process.wait(timeout=10)
        # Drain the final exit record without treating ordinary exit as a new failure.
        while True:
            data = os.read(self.process.stdout.fileno(), 1024**2)
            if not data:
                break
            self.out.write(data);self.partial += data
        for line in self.partial.splitlines():
            try:
                self.rows.append(json.loads(line))
            except ValueError:
                self.errors.append('malformed/truncated final client record')
        self.process.stdin.close();self.process.stdout.close()
        self.out.close();self.err.close()
        return dict(exit=self.process.returncode, seconds=time.monotonic() - self.started,
                    peakRSS=self.peak, errors=self.errors)


def observe_wire(raw):
    names, bindings = {}, {}
    conflict = False

    def bind(table, key, value):
        nonlocal conflict
        conflict |= table.setdefault(key, value) != value

    for xdg, output in re.findall(
            r'get_xdg_output\(new id zxdg_output_v1[@#](\d+), wl_output[@#](\d+)\)', raw):
        bind(bindings, xdg, output)
    for output, name in re.findall(r'wl_output[@#](\d+)\.name\("([^"]+)"\)', raw):
        bind(names, output, name)
    unbound_names = []
    for xdg, name in re.findall(r'zxdg_output_v1[@#](\d+)\.name\("([^"]+)"\)', raw):
        if xdg in bindings:
            bind(names, bindings[xdg], name)
        else:
            unbound_names.append(xdg)

    enters = re.findall(r'wl_surface[@#](\d+)\.enter\(wl_output[@#](\d+)\)', raw)
    associated = {surface for surface, output in enters if names.get(output) == 'DP-1'}
    if conflict or any(output in names and names[output] != 'DP-1' for _, output in enters):
        association = 'failed'
    elif unbound_names or not enters or any(output not in names for _, output in enters):
        association = 'incomplete'
    else:
        association = 'passed'
    return dict(outputNames=names, xdgOutputBindings=bindings, surfaceEnters=enters,
        outputAssociation=association, associatedSurfaces=sorted(associated), unboundOutputNames=unbound_names,
        fractionalScale120ths=[int(n) for n in re.findall(
            r'wp_fractional_scale_v1[@#]\d+\.preferred_scale\((\d+)\)', raw)],
        viewportDestinations=re.findall(r'wp_viewport[@#]\d+\.set_destination\((\d+), (\d+)\)', raw),
        bufferScales=re.findall(r'wl_surface[@#]\d+\.set_buffer_scale\((\d+)\)', raw))


def observe_surface_lifetime(raw, wire, previous, transition, native):
    surfaces = set(wire['associatedSurfaces'])
    prior = set(previous.get('wireSurfaces', ())) if previous else set()
    creations = re.findall(r'create_surface\(new id wl_surface[@#](\d+)\)', raw)
    destroyed = set(re.findall(r'wl_surface[@#](\d+)\.destroy\(\)', raw))
    observed = {surface for surface, _ in wire['surfaceEnters']} | prior
    association = wire['outputAssociation']
    if (native == 'failed' or association == 'failed' or len(surfaces) > 1 or
            (prior and surfaces and prior != surfaces) or destroyed & observed or
            any(creations.count(surface) > 1 for surface in observed)):
        return 'failed'
    if (native == 'incomplete' or association == 'incomplete' or
            (transition and not prior) or any(surface not in creations for surface in surfaces)):
        return 'incomplete'
    return 'passed'


def compare_capture(path, reference):
    if reference is None:
        return None
    try:
        return pixels_equal(path, reference)
    except FileNotFoundError:
        return None


def observe_checkpoint(client, index, scale, previous, reference, repeats):
    label = f'point-{index}'
    # The preliminary capture establishes the current generation before event injection.
    client.command('checkpoint pre-' + label, 'checkpoint', 'pre-' + label)
    before_input = client.folder / ('checkpoint-pre-' + label + '.png')
    client.command('inputs ' + label, 'input-check', label)
    client.command('checkpoint ' + label, 'checkpoint', label)
    mapping = next(r for r in reversed(client.rows) if r['stage'] == 'scale-contract')
    resource = next(r for r in reversed(client.rows) if r['stage'] == 'resource')
    inputs = next(r for r in reversed(client.rows) if r['stage'] == 'input-check' and r.get('id') == label)
    end = next(r for r in reversed(client.rows) if r['stage'] == 'checkpoint' and r.get('id') == label)
    gates = checkpoint([mapping, inputs, resource, end], label, scale, previous)
    fixture = next(f for f in load(Path(client.frozen['build']) / 'fixtures.json')['fixtures'] if f['id'] == 'document')
    if not validate_inputs(inputs, fixture):
        gates['inputSource'] = 'failed'
    path = client.folder / ('checkpoint-' + label + '.png')
    persistent = client.attempt['kind'] == 'persistent'
    comparisons = [compare_capture(path, before_input)]
    if persistent:
        comparisons.append(compare_capture(path, reference))
    repeated = None
    if persistent and (scale in repeats or scale in TRANSITIONS[:index]):
        repeated = compare_capture(path, repeats.get(scale))
        comparisons.append(repeated)
    repeats.setdefault(scale, path)
    gates['renderingEquality'] = ('failed' if False in comparisons else
                                  'incomplete' if None in comparisons else 'passed')

    try:
        raw = (client.folder / 'wayland.log').read_text(errors='replace')
    except FileNotFoundError:
        raw = ''
    wire = observe_wire(raw)
    association = wire['outputAssociation']
    if association == 'failed':
        gates['rasterDensity'] = 'failed'
    elif gates['rasterDensity'] != 'failed':
        scales = wire['fractionalScale120ths']
        if association == 'incomplete' or not scales:
            gates['rasterDensity'] = 'incomplete'
        elif scales[-1] != round(scale * 120):
            gates['rasterDensity'] = 'failed'
    gates['resourceContinuity'] = observe_surface_lifetime(
        raw, wire, previous, persistent and index > 0, gates['resourceContinuity'])
    state = dict(label=label, scale=scale, gates=gates, mapping=mapping, resource=resource,
                 inputTests=inputs, wire=wire, captureSha256=sha(path) if path.is_file() else None,
                 repeatedPixels=repeated, loadedIdentity=client.loaded_identity())
    save(client.folder / (label + '.json'), state)
    next_previous = dict(generation=mapping['generation'], scale=scale,
                         identity=resource.get('identity'), wireSurfaces=wire['associatedSurfaces'])
    return state, next_previous


def execute(directory):
    frozen = load(directory / 'frozen.json')
    schedule_path = directory / 'schedule.json'
    attempts = load(schedule_path)
    if sha(schedule_path) != frozen['scheduleSha256'] or attempts != schedule():
        raise Fatal('frozen schedule drift')
    runtime.RUNTIME_SNAPSHOT = Path(frozen['runtimeSnapshot']) if frozen['runtimeSnapshot'] else None
    if events(directory):
        raise RuntimeError('cohort has already started; no automatic resume or retries')
    verify_frozen(frozen)
    original, build = frozen['original'], Path(frozen['build'])
    if diagnosis.canonical(read_outputs()) != diagnosis.canonical(original):
        raise Fatal('output configuration changed since freeze')
    start = time.monotonic()
    references = {}
    journal = directory / 'journal.jsonl'
    for attempt in attempts:
        exercise_completed = False
        client = None;states = [];errors = [];facts = dict(exit=None)
        folder = directory / attempt['id'];folder.mkdir()
        try:
            if allocated(build) + allocated(directory) >= MAX_BYTES:
                raise Fatal('20 GiB new artifact budget exhausted')
            if diagnosis.canonical(read_outputs()) != diagnosis.canonical(original):
                raise Fatal('original output configuration drift between attempts')
            verify_frozen(frozen)
            change_scale(original, attempt['scales'][0])
            append(journal, reserve(events(directory), attempt, time.monotonic() - start))
            client = Client(build, attempt, folder, frozen, start)
            client.wait(lambda: any(r['stage'] == 'ready' for r in client.rows), 20)
            ready = next(r for r in client.rows if r['stage'] == 'ready')
            config = attempt['config']
            expected_api = config['api'] if config['renderer'] == 'skia' else dict(opengl=3, vulkan=5)[config['api']]
            if ready.get('platform') != 'wayland' or ready.get('api') != expected_api or (
                    config.get('qt') and ready.get('qt') != config['qt']):
                raise Fatal('wrong client runtime/toolkit/API identity')
            client.loaded_identity(folder / 'ready-runtime.json')
            previous = None;repeats = {}
            for index, scale in enumerate(attempt['scales']):
                changed = change_scale(original, scale)
                append(journal, dict(event='output-verified', id=attempt['id'], checkpoint=index,
                                     scale=scale, configuration=changed))
                client.converge()
                if diagnosis.canonical(read_outputs()) != diagnosis.canonical(changed):
                    raise Fatal('display loss or output drift at checkpoint')
                verify_frozen(frozen)
                key = (config['id'], scale)
                state, previous = observe_checkpoint(client, index, scale, previous,
                    references.get(key), repeats)
                states.append(state)
                if attempt['kind'] == 'fresh':
                    references[key] = folder / ('checkpoint-pre-point-' + str(index) + '.png')
            if attempt['kind'] == 'fresh':
                client.command('exercise', 'exercise-complete')
                exercise_completed = True
                if not any(r.get('exact') is True and r.get('operation') == 'captured-motion-pose' for r in client.rows):
                    errors.append('missing motion replay')
                if any(r.get('exact') is False for r in client.rows):
                    errors.append('interaction rendering equality failure')
        except (Fatal, KeyboardInterrupt) as exc:
            append(journal, dict(event='stop', id=attempt['id'], reason=str(exc)))
            errors.append(str(exc))
            raise
        except Exception as exc:
            errors.append(str(exc))
        finally:
            try:
                if client:
                    try:
                        facts = client.close()
                    except BaseException as exc:
                        errors.append('client cleanup failed: ' + str(exc))
                        if client.process.poll() is None:
                            os.killpg(client.process.pid, signal.SIGKILL)
                            client.process.wait(timeout=10)
                        facts = dict(exit=client.process.returncode)
            finally:
                try:
                    runtime.restore(original)
                    append(journal, dict(event='restored', id=attempt['id'], original=original))
                except BaseException as exc:
                    append(journal, dict(event='stop', id=attempt['id'], reason='restoration failed: ' + str(exc)))
                    raise Fatal('complete original output restoration failed') from exc
                gates = aggregate([s['gates'] for s in states], facts['exit'],
                                  bool(client and any(r.get('stage') == 'exit' for r in client.rows)))
                if len(states) != len(attempt['scales']):
                    for gate in GATES[:-1]:
                        if gates[gate] != 'failed':
                            gates[gate] = 'incomplete'
                if attempt['kind'] == 'fresh':
                    # A late marker drained during close cannot rescue a timed-out command.
                    facts['exerciseCompleted'] = exercise_completed
                    gates['renderingEquality'] = fresh_equality(
                        gates['renderingEquality'], client.rows if client else [], exercise_completed)
                facts_errors = facts.pop('errors', [])
                save(folder / 'result.json', dict(attempt=attempt, gates=gates, errors=errors + facts_errors,
                     checkpointCount=len(states), **facts))
                append(journal, dict(event='finished', id=attempt['id'], gates=gates,
                                     elapsed=time.monotonic() - start))
        print(attempt['id'], attempt['config']['id'], gates, errors, flush=True)
    save(directory / 'complete.json', dict(reservations=50,
         launches=sum((directory / r['id'] / 'launch.json').exists() for r in attempts),
         seconds=time.monotonic() - start))


def main():
    if os.geteuid() == 0:
        raise RuntimeError('renderer clients must run as the ordinary desktop user')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('readiness', 'freeze', 'run'))
    parser.add_argument('directory', type=Path)
    parser.add_argument('--build', type=Path)
    parser.add_argument('--runtime-snapshot', type=Path)
    args = parser.parse_args()
    def interrupted(signum, frame):
        raise KeyboardInterrupt('signal ' + str(signum))
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    if args.action == 'readiness':
        _, stage, prefixes, dependencies = readiness(args.directory.resolve())
        print(json.dumps(dict(preparedStage=str(stage), qtPrefixes={k: str(v) for k, v in prefixes.items()},
                              qtDependencies=dependencies), indent=2))
    elif args.action == 'freeze':
        if args.build is None:
            parser.error('freeze requires --build')
        freeze(args.build.resolve(), args.directory.resolve(), args.runtime_snapshot)
    else:
        with (args.directory / 'lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            execute(args.directory.resolve())


if __name__ == '__main__':
    main()

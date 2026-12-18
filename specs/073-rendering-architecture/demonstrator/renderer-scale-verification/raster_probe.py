"""Block 1 Curve GL probe. Only validate may access the desktop."""
import argparse
import json
import os
from pathlib import Path
import signal
import time

import run
import validate_qt
from common import load, save, sha
from contract import aggregate, configurations
from prepare import allocated, MAX_BYTES
from raster_analysis import analyze
from raster_instrument import instrument


def attempts():
    config, = [c for c in configurations() if c['id'] == '6.8.0-curve-opengl']
    return [dict(id=key, config=config, fixture='document', kind=kind, scales=scales)
            for key, kind, scales in [('01', 'fresh', [1]), ('02', 'persistent', [2, 1.5, 1.25, 1])]]


def schedule(outputs):
    if [o['name'] for o in outputs if o['enabled']] != ['DP-1']:
        raise run.Fatal('require sole enabled DP-1')
    return attempts()


def verify_outputs(expected):
    canonical = run.diagnosis.canonical
    if canonical(run.read_outputs()) != canonical(expected):
        raise run.Fatal('output configuration drift')


def attempt(folder, frozen, spec, start):
    client = None
    states = []
    errors = []
    facts = dict(exit=None)
    original = frozen['original']
    try:
        changed = run.change_scale(original, spec['scales'][0])
        client = run.Client(Path(frozen['build']), spec, folder, frozen, start)
        client.wait(lambda: any(r['stage'] == 'ready' for r in client.rows), 20)
        ready = next(r for r in client.rows if r['stage'] == 'ready')
        if (ready.get('platform'), ready.get('api'), ready.get('qt')) != ('wayland', 3, '6.8.0'):
            raise run.Fatal('wrong client identity')
        client.loaded_identity(folder / 'ready-runtime.json')
        previous = None
        repeats = {}
        for index, scale in enumerate(spec['scales']):
            if index:
                changed = run.change_scale(original, scale)
            client.converge()
            verify_outputs(changed)
            run.verify_frozen(frozen)
            reference = folder.parent / '01/checkpoint-point-0.png' if scale == 1 else None
            state, previous = run.observe_checkpoint(client, index, scale, previous, reference, repeats)
            gates = state['gates']
            if scale != 1:
                # No fresh control was scheduled for this scale.
                path = folder / f'checkpoint-point-{index}.png'
                pre = folder / f'checkpoint-pre-point-{index}.png'
                gates = dict(gates, renderingEquality='passed' if run.pixels_equal(pre, path) else 'failed')
            states.append(gates)
            if state['mapping']['logical'] != [800, 600]:
                raise run.Fatal('wrong viewport')
            verify_outputs(changed)
    except BaseException as exc:
        errors.append(repr(exc))
        raise
    finally:
        try:
            if client:
                facts = client.close()
        except BaseException as exc:
            errors.append(repr(exc))
            if client.process.poll() is None:
                os.killpg(client.process.pid, signal.SIGKILL)
                client.process.wait(timeout=10)
            raise
        finally:
            exited = bool(client and any(r['stage'] == 'exit' for r in client.rows))
            gates = aggregate(states, facts['exit'], exited)
            save(folder / 'result.json', dict(attempt=spec, gates=gates, checkpointCount=len(states),
                 errors=errors + facts.pop('errors', []), **facts))


def validate(build, directory, snapshot):
    if os.geteuid() == 0 or 'raster-capture' not in (build / 'source/qt.cpp').read_text():
        raise run.Fatal('require ordinary user and dedicated probe build')
    reservation = build / 'raster-reservation.json'
    if reservation.exists():
        raise FileExistsError('probe already reserved, retries forbidden')
    directory.mkdir(parents=True)
    journal = directory / 'journal.jsonl'
    frozen = validate_qt.freeze(build, directory, snapshot, planner=schedule)
    original = frozen['original']
    if frozen['attempts'] != schedule(original):
        raise run.Fatal('schedule drift')
    # Exclusive across destinations, including an interrupted run.
    save(reservation, dict(directory=str(directory)))
    start = time.monotonic()
    for spec in frozen['attempts']:
        if load(directory / 'frozen.json') != frozen:
            raise run.Fatal('freeze drift')
        run.verify_frozen(frozen)
        verify_outputs(original)
        if allocated(build) + allocated(directory) >= MAX_BYTES or time.monotonic() - start >= 7200:
            raise run.Fatal('validation budget exhausted')
        folder = directory / spec['id']
        folder.mkdir()
        run.append(journal, dict(event='reserve', id=spec['id']))
        try:
            attempt(folder, frozen, spec, start)
        finally:
            # Defer catchable interruptions through both restoration reads.
            previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM, signal.SIGHUP})
            try:
                run.runtime.restore(original)
                verify_outputs(original)
            except BaseException as exc:
                run.append(journal, dict(event='restoration-failed', id=spec['id'], error=repr(exc)))
                raise
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            run.append(journal, dict(event='restored', id=spec['id'], outputs=original))
    save(directory / 'hashes.json', {str(p.relative_to(directory)): sha(p)
                                     for p in directory.rglob('*') if p.is_file()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'analyze', 'validate'))
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--runtime-snapshot', type=Path)
    parser.add_argument('--authorized-wayland', action='store_true')
    args = parser.parse_args()
    source, destination = args.source.resolve(), args.destination.resolve()
    if destination.is_relative_to(source):
        parser.error('use a new destination outside the source')
    if args.action == 'prepare':
        validate_qt.prepare(source, destination, instrument_qt=instrument)
    elif args.action == 'analyze':
        result = analyze(source, destination, attempts())
        print(json.dumps(result))
        if result['status'] != 'complete':
            raise SystemExit(1)
    else:
        if not args.authorized_wayland:
            parser.error('validate requires separate authorization and --authorized-wayland')

        def interrupt(signum, frame):
            raise KeyboardInterrupt('signal ' + str(signum))

        for sig in (signal.SIGTERM, signal.SIGHUP):
            signal.signal(sig, interrupt)
        validate(source, destination, args.runtime_snapshot)


if __name__ == '__main__':
    main()

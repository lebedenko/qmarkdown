"""Two fresh Qt scheduling controls. Preparation never queries the desktop."""
import argparse
import json
import os
from pathlib import Path
import signal
import time

import run
from common import HERE, load, save, sha
from contract import aggregate, configurations, fresh_equality
from prepare import MAX_BYTES, Preparation, allocated
from readiness import build_inputs, qt_dependencies, verify_receipts
from report import command_completed, read_result, trace_rows


def identities(build):
    if 'phase=1;exercise=true;window.update();' not in (build / 'source/qt.cpp').read_text():
        raise ValueError('missing exercise frame request')
    stage, prefixes = build_inputs(build)
    fonts = verify_receipts(build, qt_only=True)
    dependencies = qt_dependencies(build, prefixes)
    paths = [build / role / 'qt-compare' for role in prefixes]
    paths += [build / name for name in ('fixtures.json', 'caret-fixtures.json', 'offline-checks.json',
                                        'caret-checks.json', 'preparation-result.json')]
    paths += [p for p in (build / 'source').rglob('*') if p.is_file()]
    return dict(stage=str(stage), prefixes={k: str(v) for k, v in prefixes.items()},
                fonts=fonts, dependencies=dependencies, hashes={str(p): sha(p) for p in paths})


def prepare(retained, build, *, instrument_qt=None):
    stage, prefixes = build_inputs(retained)
    fonts = verify_receipts(retained)
    build.mkdir(parents=True)
    job = Preparation(build)
    complete = False
    try:
        job.build_adapters(stage, prefixes['minimum'], prefixes['development'],
                           retained / 'skia', qt_only=True, instrument_qt=instrument_qt)
        complete = True
    finally:
        save(build / 'preparation-result.json', dict(complete=complete, commands=job.commands,
             seconds=time.monotonic() - job.started))
    if build_inputs(build) != (stage, prefixes) or verify_receipts(build, qt_only=True) != fonts:
        raise ValueError('retained inputs changed')
    save(build / 'validation.json', identities(build))


def schedule(outputs):
    enabled = [o for o in outputs if o.get('enabled')]
    if [o['name'] for o in enabled] != ['DP-1']:
        raise run.Fatal('DP-1 must be the sole enabled output')
    scale = enabled[0]['scale']
    configs = [c for c in configurations() if c['renderer'] == 'distance' and c['api'] == 'opengl']
    if [c['qt'] for c in configs] != ['6.8.0', '6.12.0']:
        raise run.Fatal('unexpected validation configurations')
    return [dict(id=f'{i:02}', fixture='document', kind='fresh', config=c, scales=[scale])
            for i, c in enumerate(configs, 1)]


def unchanged(original):
    if run.read_outputs() != original:
        raise run.Fatal('output configuration changed')


def freeze(build, directory, snapshot, *, planner=schedule):
    inputs = identities(build)
    if inputs != load(build / 'validation.json'):
        raise run.Fatal('offline identity drift')
    run.runtime.RUNTIME_SNAPSHOT = snapshot
    original = run.read_outputs()
    attempts = planner(original)
    inventories = {str(binary): run.runtime.inventory(binary)
                   for binary in (run.executable(build, a['config']) for a in attempts)}
    paths = set(map(Path, [*inputs['hashes'], *inputs['fonts']]))
    for root in (HERE, Path(inputs['stage']), *map(Path, inputs['prefixes'].values())):
        paths.update(p.resolve() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    for root in (Path('/usr/lib'), build):
        paths.update(p.resolve() for p in root.rglob('*.so*') if p.is_file())
    for inventory in inventories.values():
        paths.update(map(Path, inventory['hashes']))
    hashes = {str(p): sha(p) for p in sorted(paths)}
    frozen = dict(build=str(build), original=original, attempts=attempts, inventories=inventories,
                  qtPrefixes=inputs['prefixes'], identities=hashes, qtDependencies=inputs['dependencies'])
    save(directory / 'frozen.json', frozen)
    return frozen


def summary(folder):
    path = folder / 'result.json'
    rows = trace_rows(path)
    result = read_result(path, rows)
    exercise = rows[:result.get('rowsBeforeCleanup')]
    frames = [r.get('frame') for r in exercise if r.get('stage') == 'motion-frame']
    comparisons = [r for r in rows if r.get('stage') == 'replay']
    replay = 'incomplete'
    if any(r.get('exact') is False for r in comparisons):
        replay = 'failed'
    elif ([r.get('operation') for r in comparisons] == ['captured-motion-pose', None, 'resize-zoom-reset']
          and all(r.get('exact') is True for r in comparisons)):
        replay = 'passed'
    completed = command_completed(result)
    marker = any(r.get('stage') == 'exercise-complete' for r in rows)
    return dict(qt=result['attempt']['config']['qt'], frames=frames,
                ordered60=frames == list(range(60)), started=bool(frames) or any(
                    r.get('stage') == 'capture' and r.get('name') == 'stationary' for r in exercise),
                completion='passed' if completed and marker else 'incomplete',
                replay=replay, selection=any(r.get('stage') == 'selected-source' and r.get('source') for r in rows),
                gates=result['gates'], errors=result['errors'])


def attempt(folder, frozen, spec, start):
    client = None
    completed = False
    duration = None
    checkpoints = []
    facts = dict(exit=None)
    errors = []
    original = frozen['original']
    try:
        client = run.Client(Path(frozen['build']), spec, folder, frozen, start)
        client.wait(lambda: any(r['stage'] == 'ready' for r in client.rows), 20)
        ready = next(r for r in client.rows if r['stage'] == 'ready')
        if (ready.get('platform'), ready.get('api'), ready.get('qt')) != ('wayland', 3, spec['config']['qt']):
            raise run.Fatal('wrong Qt, platform or graphics API')
        client.loaded_identity(folder / 'ready-runtime.json')
        client.converge()
        unchanged(original)
        state, _ = run.observe_checkpoint(client, 0, spec['scales'][0], None, None, {})
        checkpoints.append(state['gates'])
        if state['mapping']['logical'] != [800, 600]:
            raise run.Fatal('wrong logical viewport')
        unchanged(original)
        sent = time.monotonic()
        try:
            client.command('exercise', 'exercise-complete')
            completed = True
        finally:
            duration = time.monotonic() - sent
    except (run.Fatal, KeyboardInterrupt) as exc:
        errors.append(str(exc))
        raise
    except Exception as exc:
        errors.append(str(exc))
    finally:
        before_cleanup = len(client.rows) if client else 0
        try:
            if client:
                facts = client.close()
        except BaseException as exc:
            errors.append('cleanup failed: ' + str(exc))
            if client.process.poll() is None:
                os.killpg(client.process.pid, signal.SIGKILL)
                client.process.wait(timeout=10)
            raise
        finally:
            rows = client.rows if client else []
            gates = aggregate(checkpoints, facts['exit'], any(r.get('stage') == 'exit' for r in rows))
            gates['renderingEquality'] = fresh_equality(gates['renderingEquality'], rows, completed)
            save(folder / 'result.json', dict(attempt=spec, exerciseCompleted=completed, exerciseSeconds=duration,
                 rowsBeforeCleanup=before_cleanup, gates=gates,
                 errors=errors + facts.pop('errors', []), checkpointCount=len(checkpoints), **facts))


def validate(build, directory, snapshot):
    if os.geteuid() == 0:
        raise RuntimeError('run as the ordinary desktop user')
    directory.mkdir(parents=True)
    frozen = freeze(build, directory, snapshot)
    journal = directory / 'journal.jsonl'
    start = time.monotonic()
    for spec in frozen['attempts']:
        run.verify_frozen(frozen)
        unchanged(frozen['original'])
        if allocated(build) + allocated(directory) >= MAX_BYTES or time.monotonic() - start >= 7200:
            raise run.Fatal('validation budget exhausted')
        folder = directory / spec['id']
        folder.mkdir()
        run.append(journal, dict(event='reserve', id=spec['id']))
        try:
            attempt(folder, frozen, spec, start)
        finally:
            if (folder / 'result.json').exists():
                result = summary(folder)
                save(folder / 'summary.json', result)
                print(json.dumps(result), flush=True)
            unchanged(frozen['original'])
        run.append(journal, dict(event='verified', id=spec['id'], outputs=frozen['original']))
    save(directory / 'hashes.json', {str(p.relative_to(directory)): sha(p)
                                     for p in directory.rglob('*') if p.is_file()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'controls', 'validate'))
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path, nargs='?')
    parser.add_argument('--runtime-snapshot', type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    if args.action == 'controls':
        for name in ('10', '14', '11'):
            result = summary(source / name)
            print(name, json.dumps(result))
            timeout = any('deadline' in e for e in result['errors'])
            if name == '11':
                valid = (result['ordered60'] and result['completion'] == 'passed' and not timeout
                         and result['replay'] == 'passed' and result['gates']['shutdown'] == 'failed'
                         and result['gates']['renderingEquality'] == 'passed')
            else:
                valid = (timeout and not result['started'] and result['completion'] == 'incomplete'
                         and result['gates']['renderingEquality'] == 'incomplete'
                         and result['gates']['shutdown'] == 'passed')
            if not valid:
                raise ValueError('historical control drift: ' + name)
        return
    if not args.destination:
        parser.error('new destination required')
    destination = args.destination.resolve()
    if args.action == 'prepare':
        prepare(source, destination)
    else:
        def interrupt(signum, frame):
            raise KeyboardInterrupt('signal ' + str(signum))
        signal.signal(signal.SIGTERM, interrupt)
        validate(source, destination, args.runtime_snapshot)


if __name__ == '__main__':
    main()

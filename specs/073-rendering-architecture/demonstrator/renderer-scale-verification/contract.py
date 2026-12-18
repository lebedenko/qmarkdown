"""Fail-closed schedule, event and evidence contracts; never launches clients."""
import math

SCALES = (1, 1.25, 1.5, 2)
TRANSITIONS = (2, 1.5, 1.25, 1, 1.25, 1.5, 2)
GATES = ('physicalSizing', 'rasterDensity', 'renderingEquality', 'inputSource',
         'resourceContinuity', 'shutdown')


def fresh_equality(checkpoint_verdict, rows, command_completed):
    if checkpoint_verdict == 'failed' or any(r.get('exact') is False for r in rows):
        return 'failed'
    if not command_completed or not any(r.get('stage') == 'exercise-complete' for r in rows):
        return 'incomplete'
    if not any(r.get('stage') == 'replay' and r.get('operation') == 'captured-motion-pose'
               and r.get('exact') is True for r in rows):
        return 'failed'
    return checkpoint_verdict


def input_matches(row):
    if not isinstance(row, dict) or 'actual' not in row or 'expected' not in row:
        raise ValueError('malformed input observation')
    if 'allowed' in row and (not isinstance(row['allowed'], list) or
                             any(type(v) is not int for v in row['allowed'])):
        raise ValueError('malformed layout-edge alternatives')
    return row.get('actual') == row.get('expected') or (
        row.get('kind') == 'hit' and row.get('actual') in row.get('allowed', []))


def configurations():
    rows = [dict(id=f'{version}-{renderer}-{api}', role=role, qt=version,
                 renderer=renderer, api=api)
            for role, version in (('minimum', '6.8.0'), ('development', '6.12.0'))
            for renderer in ('distance', 'curve') for api in ('opengl', 'vulkan')]
    return rows + [dict(id='skia-' + api, role='skia-adapter', renderer='skia', api=api)
                   for api in ('opengl', 'vulkan')]


def schedule():
    rows = [dict(kind='fresh', config=c, scales=[s]) for s in SCALES for c in configurations()]
    rows += [dict(kind='persistent', config=c, scales=list(TRANSITIONS)) for c in configurations()]
    return [dict(id=f'{i:02}', fixture='document', **r) for i, r in enumerate(rows)]


def reserve(events, attempt, elapsed):
    """Reservation precedes Popen; an interrupted reservation is never retried."""
    if not math.isfinite(elapsed) or elapsed < 0 or elapsed >= 7200:
        raise RuntimeError('two-hour graphical budget exhausted or invalid')
    starts = [r for r in events if r.get('event') == 'reserve']
    if len(starts) >= 50:
        raise RuntimeError('50-launch budget exhausted')
    if any(r.get('event') == 'stop' for r in events):
        raise RuntimeError('cohort already stopped')
    if attempt != schedule()[len(starts)] or any(r.get('id') == attempt['id'] for r in starts):
        raise ValueError('attempt is duplicate, reordered or unscheduled')
    if starts and not any(r.get('event') == 'restored' and r.get('id') == starts[-1]['id'] for r in events):
        raise RuntimeError('previous attempt lacks verified restoration')
    return dict(event='reserve', id=attempt['id'], elapsed=elapsed)


def limits(age, operation_age, rss, startup=False):
    if not all(math.isfinite(x) and x >= 0 for x in (age, operation_age, rss)):
        raise ValueError('malformed resource observations')
    if rss >= 4 * 1024**3:
        raise RuntimeError('4 GiB observed-RSS budget exhausted')
    if age >= 120:
        raise TimeoutError('120-second process deadline')
    if operation_age >= (20 if startup else 10):
        raise TimeoutError('startup deadline' if startup else 'operation/shutdown deadline')


def checkpoint(rows, label, scale, previous=None):
    """Validate each gate independently, retaining valid pre-exit observations."""
    result = {gate: 'incomplete' for gate in GATES}
    required = ('scale-contract', 'resource', 'input-check', 'checkpoint')
    stages = [r.get('stage') for r in rows]
    if any(s not in stages for s in required):
        return result
    indexes = [max(i for i, s in enumerate(stages) if s == stage) for stage in required]
    if max(indexes[:-1]) >= indexes[-1]:
        raise ValueError('reordered checkpoint evidence')
    mapping, resource, inputs, end = [rows[i] for i in indexes]
    generation = mapping.get('generation')
    if type(generation) is not int or generation < 1:
        raise ValueError('invalid mapping generation')
    if end.get('id') != label or any(r.get('generation') != generation for r in (resource, inputs, end)):
        raise ValueError('stale or wrong checkpoint evidence')
    if previous and generation < previous['generation']:
        raise ValueError('mapping generation regressed')
    if previous and 'scale' in previous and scale != previous['scale'] and generation <= previous['generation']:
        raise ValueError('mapping generation stale after scale transition')
    result['physicalSizing'] = 'passed' if mapping.get('window') == [800, 600] and mapping.get('logical') == [800, 600] else 'failed'
    expected = [round(800 * scale), round(600 * scale)]
    result['rasterDensity'] = 'passed' if (mapping.get('buffer') == expected and
        resource.get('buffer') == expected and end.get('buffer') == expected and
        mapping.get('density') == scale and mapping.get('zoom') == 1 and mapping.get('scroll') == 0) else 'failed'
    identity = resource.get('identity')
    prior = previous.get('identity') if previous else None
    keys = ('window', 'surface', 'context', 'device')
    missing = (None, '', 0, '0')
    current = {k: identity[k] for k in keys if isinstance(identity, dict) and identity.get(k) not in missing}
    earlier = {k: prior[k] for k in keys if isinstance(prior, dict) and prior.get(k) not in missing}
    if any(current[k] != earlier[k] for k in current.keys() & earlier.keys()):
        result['resourceContinuity'] = 'failed'
    elif len(current) == len(keys) and (previous is None or len(earlier) == len(keys)):
        result['resourceContinuity'] = 'passed'
    tests = inputs.get('tests')
    if not isinstance(tests, list) or not tests:
        raise ValueError('missing input observations')
    result['inputSource'] = 'passed' if all(input_matches(r) for r in tests) else 'failed'
    return result


def validate_inputs(record, fixture):
    tests = record.get('tests')
    if not isinstance(tests, list):
        raise ValueError('malformed input tests')
    required = {i: b['text'] for i, b in enumerate(fixture['blocks']) if b.get('text') and b.get('kind') != 'rule'}
    for block, text in required.items():
        rows = [r for r in tests if r.get('block') == block]
        for kind in ('source-forward', 'source-reverse'):
            sources = [r for r in rows if r.get('kind') == kind]
            if len(sources) != 1 or sources[0].get('expected') != text:
                raise ValueError('missing or wrong authoritative source expectation')
        hits = [r for r in rows if r.get('kind') == 'hit']
        end = len(text.encode('utf-16-le')) // 2
        if not {0, end} <= {r.get('expected') for r in hits}:
            raise ValueError('missing source-boundary hit expectations')
    if any(r.get('block') not in required for r in tests):
        raise ValueError('unexpected input block')
    return bool(required) and all(input_matches(r) for r in tests)


def aggregate(checkpoints, exit_code, exit_record):
    result = {}
    for gate in GATES[:-1]:
        values = [r.get(gate, 'incomplete') for r in checkpoints]
        result[gate] = 'failed' if 'failed' in values else 'passed' if values and all(v == 'passed' for v in values) else 'incomplete'
    result['shutdown'] = 'passed' if exit_code == 0 and exit_record else 'failed'
    return result

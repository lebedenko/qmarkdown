#!/usr/bin/env python3
"""Offline trace correlation and bounded live investigation primitives."""
import hashlib
import json
import math
from pathlib import Path
import re

SEQUENCES = ((2, 1.5, 1.25, 1, 1.25, 1.5, 2), (1.25, 1.5, 1.25))
SCHEDULE = [dict(id=f'{client}-{sequence}-{repeat}', client=client,
                 scales=list(scales))
            for client in ('sdl', 'direct')
            for sequence, scales in enumerate(SEQUENCES) for repeat in range(3)]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


_HASH_CACHE = {}


def cached_sha(path):
    path = Path(path)
    info = path.stat()
    identity = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
    key = str(path)
    if key not in _HASH_CACHE or _HASH_CACHE[key][0] != identity:
        _HASH_CACHE[key] = (identity, sha(path))
    return _HASH_CACHE[key][1]


def save(path, value):
    import os
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())


def canonical(outputs):
    """Compare all configuration fields, excluding advertised mode ordering."""
    result = []
    for output in outputs:
        row = {key: output.get(key) for key in (
            'name', 'make', 'model', 'serial', 'enabled', 'position',
            'transform', 'scale', 'adaptive_sync')}
        row['mode'] = [m for m in output.get('modes', []) if m.get('current')]
        result.append(row)
    return sorted(result, key=lambda row: row['name'])


def verify_output(outputs, original, name, scale):
    expected = canonical(original)
    matching = [o for o in expected if o['name'] == name and o['enabled']]
    # Multiple enabled outputs introduce surface-placement ambiguity.
    if len(matching) != 1 or sum(bool(o['enabled']) for o in expected) != 1:
        raise ValueError('require exactly one enabled target output')
    matching[0]['scale'] = scale
    if canonical(outputs) != expected:
        raise ValueError('wrong output configuration or identity')


def reserve(events, attempt):
    starts = [row for row in events if row['event'] == 'start']
    ids = [row['id'] for row in starts]
    if len(ids) != len(set(ids)) or attempt in ids or len(ids) >= 12:
        raise ValueError('duplicate attempt or launch ceiling')
    index = len(starts)
    if attempt != SCHEDULE[index]['id']:
        raise ValueError('schedule drift')
    if index >= 6 and not any(row['event'] == 'sdl-missing-notification' for row in events):
        raise ValueError('direct control requires recorded SDL reproduction')
    finishes = {row['id']: row['seconds'] for row in events if row['event'] == 'finish'}
    # Lost/interrupted journal entries reserve the entire remaining budget.
    used = sum(finishes.get(identifier, 1800) for identifier in ids)
    if used >= 1800:
        raise ValueError('automated budget exhausted')
    return 1800 - used


def limits(elapsed, rss, remaining, alive=True, identity=True):
    if not alive:
        raise RuntimeError('display/client loss')
    if not identity:
        raise RuntimeError('runtime identity drift')
    if rss > 4 * 1024**3:
        raise RuntimeError('RSS limit')
    if elapsed >= remaining:
        raise RuntimeError('automated budget exhausted')


OBJECT = r'(?:@|#)(\d+)'
CREATE = re.compile(r'get_fractional_scale\(new id wp_fractional_scale_v1' + OBJECT
                    + r', wl_surface' + OBJECT + r'\)')
PREFERENCE = re.compile(r'wp_fractional_scale_v1' + OBJECT + r'\.preferred_scale\((\d+)\)')
DESTROY = re.compile(r'wp_fractional_scale_v1' + OBJECT + r'\.destroy\(\)')
STAMP = re.compile(r'\[\s*(\d+(?:\.\d+)?)\]')


def protocol(lines):
    """lines are {monoNs, line}; generations prevent object-ID reuse aliasing.

    monoNs is the supervisor receipt clock. The protocol timestamp is retained
    separately; it is never equated with the toolkit's monotonic clock.
    """
    active, generations, rows, errors = {}, {}, [], []
    previous = -1
    for record in lines:
        stamp, line = record['monoNs'], record['line']
        if stamp < previous:
            errors.append('reordered receipt clock')
        previous = stamp
        match = CREATE.search(line)
        if match:
            identifier, surface = map(int, match.groups())
            if identifier in active:
                errors.append('create for live object')
            generation = generations.get(identifier, 0) + 1
            generations[identifier] = generation
            active[identifier] = (generation, surface)
            kind, value = 'create', None
        else:
            match = PREFERENCE.search(line) or DESTROY.search(line)
            if not match:
                if 'wp_fractional_scale_v1' in line and ('preferred_scale' in line or 'get_fractional_scale' in line):
                    errors.append('malformed fractional event')
                continue
            identifier = int(match[1])
            if identifier not in active:
                errors.append('event without live object')
                continue
            generation, surface = active[identifier]
            kind = 'preference' if 'preferred_scale' in line else 'destroy'
            value = int(match[2]) if kind == 'preference' else None
            if kind == 'preference' and not value:
                errors.append('zero preference')
            if kind == 'destroy':
                del active[identifier]
        raw_stamp = STAMP.search(line)
        rows.append(dict(monoNs=stamp, protocolMs=float(raw_stamp[1]) if raw_stamp else None,
                         objectId=identifier, generation=generation, surfaceId=surface,
                         kind=kind, scale120=value))
    return dict(events=rows, errors=errors)


def checkpoint(trace, samples, start, end, surface, scale, initial=False, since=None):
    """Report independent observations; incomplete evidence stays inconclusive."""
    if end < start or end - start > 10_000_000_000:
        raise ValueError('checkpoint outside ten-second deadline')
    if trace['errors']:
        return dict(status='inconclusive', errors=trace['errors'])
    relevant = [r for r in trace['events'] if r['surfaceId'] == surface and r['monoNs'] <= end]
    live = [r for r in relevant if r['kind'] == 'create']
    lifecycle = 'stable' if len(live) == 1 and not any(r['kind'] == 'destroy' for r in relevant) else 'changed-or-unknown'
    preferences = [r for r in relevant if r['kind'] == 'preference']
    latest = preferences[-1] if preferences else None
    in_window = [r for r in preferences if (start if since is None else since) <= r['monoNs'] <= end]
    notification = ('received' if in_window else 'initial-preference' if initial and latest else 'missing')
    current = [r for r in samples if start <= r['monoNs'] <= end and r.get('kind') in ('sample', 'buffer')]
    sample = current[-1] if current else None
    density = sample.get('density') if sample else None
    dimensions = None
    if sample and density is not None:
        dimensions = sample['buffer'] == [math.ceil(n * density) for n in sample['logical']]
    preferred = latest['scale120'] / 120 if latest else None
    converged = (density is not None and preferred is not None
                 and abs(density - preferred) < 1e-6 and abs(preferred - scale) < 1e-6
                 and dimensions is True)
    status = 'converged' if converged and lifecycle == 'stable' else 'not-converged'
    if not sample or not live:
        status = 'inconclusive'
    return dict(status=status, notification=notification, preferred=preferred,
                density=density, dimensions=dimensions, lifecycle=lifecycle,
                logical=sample.get('logical') if sample else None,
                buffer=sample.get('buffer') if sample else None)


def is_file_code(permissions, name):
    """Exclude anonymous/JIT memfds and loader cache data from library identity."""
    clean = name.removesuffix(' (deleted)')
    return not clean.startswith('/memfd:') and ('x' in permissions or
        re.search(r'\.so(?:\.\d+)*$', clean) is not None)

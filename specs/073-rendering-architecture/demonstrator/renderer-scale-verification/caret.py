"""Strict event expectations for the four offscreen caret fixtures."""

from common import HERE, load


def manifest(matrix):
    fixtures = [
        fixture for path in sorted((HERE / 'caret-fixtures').glob('*.json'))
        for fixture in load(path)
    ]
    if sorted(f['id'] for f in fixtures) != ['ltr-object', 'rtl-object', 'separated-fl', 'terminal-fl']:
        raise ValueError('caret diagnostic fixture matrix drift')
    return dict(matrix, fixtures=fixtures)


def evaluate(fixtures, records):
    results = []
    for fixture in fixtures:
        name = fixture['id']
        block, = fixture['blocks']
        source = block['text']
        end = len(source.encode('utf-16-le')) // 2
        rows = [r for r in records if r.get('stage') == 'offline-input-check' and r['fixture'] == name]
        layouts = [r for r in records if r.get('stage') == 'study-check' and r['checkpoint'] == name]
        checks = {}
        if len(rows) == len(layouts) == 1:
            tests = rows[0]['tests']
            cells = [c for c in layouts[0]['geometry'][0]['cells'] if c['width'] >= .02]
            hits = [t for t in tests if t['kind'] == 'hit' and t['block'] == 0]
            # The checker dispatches left then right for each cell in geometry order.
            edges = [(c, right, c['end' if right != c['rtl'] else 'start'])
                     for c in cells for right in (False, True)]
            checks['edgeCoverage'] = (len(hits) == len(edges) and
                                      all(t['expected'] == edge[2] for t, edge in zip(hits, edges)))
            checks['genericInputs'] = rows[0]['passed']
            checks['terminal'] = bool(hits) and any(
                expected == end and t['actual'] == end for t, (_, _, expected) in zip(hits, edges))
            for direction in ('source-forward', 'source-reverse'):
                checks[direction] = [t['actual'] for t in tests if t['kind'] == direction] == [source]
            for obj in block['objects']:
                boundaries = (obj['start'], obj['start'] + obj['length'])
                object_hits = [(cell, expected, t['actual'])
                               for t, (cell, _, expected) in zip(hits, edges)
                               if (cell['start'], cell['end']) == boundaries]
                checks['objectBoundaries'] = (len(object_hits) == 2 and all(
                    cell['width'] == obj['width'] and actual == expected
                    for cell, expected, actual in object_hits))
            if name == 'rtl-object':
                checks['adjacentRtlEdge'] = any(
                    cell['rtl'] and right and (cell['start'], cell['end']) == (1, 2)
                    and expected == t['actual'] == 1
                    for t, (cell, right, expected) in zip(hits, edges))
        results.append(dict(fixture=name, checks=checks, passed=bool(checks) and all(checks.values())))
    return results

"""Offline, exact comparisons of premultiplied bytes and decoded readbacks."""
import hashlib
import json
import math

from PIL import Image

from common import load, save, sha
from pixels import compare


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def raster(folder, resource):
    path = folder / resource['file']
    width, height = resource['size']
    require(resource['format'] == 'RGBA8888_Premultiplied' and width > 0 and height > 0
            and path.stat().st_size == width * height * 4 and sha(path) == resource['sha256'],
            'invalid raster payload')
    # Treat premultiplied bytes as four independent channels. Never unpremultiply.
    return Image.frombytes('RGBA', (width, height), path.read_bytes())


def check_geometry(r):
    x, y, width, height = r['geometry']
    dpr, zoom = r['dpr'], r['zoom']
    require(width > 0 and height > 0 and dpr > 0 and zoom > 0, 'invalid dimensions')
    phase = [v * dpr - o for v, o in zip((x, y), r['origin'], strict=True)]
    require(r['phase'] == phase and r['fraction'] == [p - math.floor(p) for p in phase]
            and r['target'] == [v / (dpr * zoom) for v in [-phase[0], -phase[1], *r['size']]],
            'inconsistent placement')


def associate(folder, rows, scales):
    expected = [(f'{prefix}point-{i}', s) for i, s in enumerate(scales) for prefix in ('pre-', '')]
    captures = {}
    paint = None
    generation = count = captured = last_mapping = 0
    stages = ('capture', 'raster-capture', 'resource', 'resource-counters', 'capture-mapping', 'checkpoint')
    layouts = {}
    step = 0
    for row in rows:
        stage = row['stage']
        if stage == 'study-check' and row['checkpoint'] != 'ready':
            label = row['checkpoint']
            require(label not in layouts, 'duplicate geometry')
            layout = json.dumps(row['geometry'][1], sort_keys=True).encode()
            layouts[label] = hashlib.sha256(layout).hexdigest()
        elif stage == 'raster-paint':
            paint = row['resource']
            count += 1
            require(step <= 1 and paint['block'] == 1 and paint['generation'] > generation
                    and paint['paints'] == paint['uploads'] == count
                    and paint['file'] == f'block-1-{count}.rgba' and len(paint['paintSelection']) == 2,
                    'stale or ambiguous paint')
            check_geometry(paint)
            raster(folder, paint)
            generation = paint['generation']
        elif stage in stages:
            require(len(captures) < len(expected) and stage == stages[step], 'conflicting capture records')
            label, scale = expected[len(captures)]
            name = 'checkpoint-' + label
            size = [int(scale * v) for v in (800, 600)]
            if stage in ('capture', 'raster-capture', 'capture-mapping'):
                require(row['name'] == name, 'unexpected capture')
            if stage == 'raster-capture':
                current = row['resource']
                check_geometry(current)
                require(paint and current == paint and current['dpr'] == scale and current['zoom'] == 1
                        and row['retained'] is (captured == count) and len(row['selection']) == 2
                        and row['sceneGeneration'] >= generation, 'wrong texture association')
                generation = row['sceneGeneration']
                captured = count
                receipt = dict(row, layoutSha256=layouts[label])
            elif stage == 'resource':
                require(row['resourceGeneration'] == generation and row['buffer'] == size, 'scene drift')
                mapping = row['generation']
                require(mapping > last_mapping if label.startswith('pre-') else mapping == last_mapping,
                        'stale mapping generation')
                last_mapping = mapping
            elif stage == 'resource-counters':
                require(row['regions'][1] == 'phase-raster-fallback'
                        and row['rasterPaints'] == row['uploads'] >= count, 'wrong block path')
            elif stage == 'capture-mapping':
                require(row['generation'] == mapping and row['window'] == [800, 600]
                        and row['buffer'] == size and row['dpr'] == scale and row['zoom'] == 1
                        and row['output'] == 'DP-1', 'wrong mapping')
            elif stage == 'checkpoint':
                require(row['id'] == label and row['generation'] == mapping and row['buffer'] == size,
                        'wrong checkpoint')
                with Image.open(folder / (name + '.png')) as image:
                    require(list(image.size) == size, 'wrong readback size')
                    image.load()
                captures[label] = receipt
            step = (step + 1) % len(stages)
    require(not step and len(captures) == len(expected), 'missing capture')
    return captures


def diagnosis(intermediate, final):
    return {
        (False, False): 'investigate raster painting, glyph rasterization and phase',
        (True, False): 'investigate texture placement, sampling and composition',
        (False, True): 'intermediate differences masked by composition',
        (True, True): 'failure did not reproduce',
    }[intermediate, final]


def pair(root, output, captures, prefix):
    records = [c[prefix + f'point-{i}'] for c, i in zip(captures, (0, 3))]
    resources = [r['resource'] for r in records]
    layers = []
    frames = []
    for key, record in zip(('01', '02'), records):
        path = output / (prefix + key + '.png')
        raster(root / key, record['resource']).save(path)
        layers.append(path)
        frames.append(root / key / (record['name'] + '.png'))
    fields = ('geometry', 'phase', 'fraction', 'origin', 'target', 'paintSelection', 'size', 'dpr', 'zoom')
    values = {k: [r[k] for r in resources] for k in fields}
    for field in ('selection', 'layoutSha256'):
        values[field] = [r[field] for r in records]
    differences = {k: v for k, v in values.items() if v[0] != v[1]}
    # Union of both logical block bands, in full-frame coordinates at 100%.
    top = min(round(r['geometry'][1]) for r in resources)
    bottom = max(round(r['geometry'][1] + r['geometry'][3]) for r in resources)
    require(0 <= top < bottom <= 600, 'invalid block band')
    frame = compare(*frames, [(top, bottom, 'raster')], output / (prefix + 'frame.png'))
    blocks = []
    for key, path in zip(('01', '02'), frames):
        cropped = output / (prefix + key + '-block.png')
        with Image.open(path) as image:
            image.crop((0, top, image.width, bottom)).save(cropped)
        blocks.append(cropped)
    block = compare(*blocks, [], output / (prefix + 'block.png'))
    result = dict(block=block, resources=records, inputs=values, differences=differences, frame=frame, band=[top, bottom],
                  blockExact=not frame['blocks'], diagnosis='incomplete diagnosis')
    if 'size' not in differences:
        layer = compare(*layers, [], output / (prefix + 'raster.png'))
        result.update(raster=layer, diagnosis=diagnosis(layer['exact'], result['blockExact']))
    return result


def analyze(root, output, attempts):
    output.mkdir(parents=True)
    result = dict(status='incomplete diagnosis')
    try:
        require(load(root / 'frozen.json')['attempts'] == attempts, 'wrong schedule')
        hashes = load(root / 'hashes.json')
        actual = {str(p.relative_to(root)): sha(p) for p in root.rglob('*')
                  if p.is_file() and p != root / 'hashes.json'}
        require(hashes == actual, 'incomplete or changed evidence')
        captures = []
        for spec in attempts:
            folder = root / spec['id']
            receipt = load(folder / 'result.json')
            require(receipt['attempt'] == spec and receipt['checkpointCount'] == len(spec['scales']),
                    'wrong or incomplete attempt')
            result[spec['id']] = receipt['gates']
            for gate in ('physicalSizing', 'rasterDensity', 'inputSource', 'resourceContinuity'):
                require(receipt['gates'][gate] == 'passed', 'unverified ' + gate)
            with (folder / 'stdout.jsonl').open() as stream:
                captures.append(associate(folder, map(json.loads, stream), spec['scales']))
        for key, prefix in [('pre', 'pre-'), ('post', '')]:
            result[key] = pair(root, output, captures, prefix)
        if all('raster' in result[k] for k in ('pre', 'post')):
            result['status'] = 'complete'
    except (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError) as exc:
        result['error'] = str(exc)
    save(output / 'analysis.json', result)
    return result

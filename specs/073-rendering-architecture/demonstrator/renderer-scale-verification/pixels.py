"""Offline diagnosis of the frozen document cohort. Never import a client."""
import argparse
import hashlib
import json
from collections import Counter
from functools import reduce
from pathlib import Path

from PIL import Image, ImageChops

from contract import schedule


def compare(left, right, bands, output):
    with Image.open(left) as a, Image.open(right) as b:
        if a.size != b.size:
            raise ValueError(f'capture size mismatch: {left}, {right}')
        before, after = a.convert('RGBA'), b.convert('RGBA')
        channels = ImageChops.difference(before, after).split()
    mask = reduce(ImageChops.lighter, channels).point(lambda v: 255 if v else 0)
    count = mask.histogram()[255]
    blocks = []
    for index, (top, bottom, path) in enumerate(bands):
        region = mask.crop((0, top, mask.width, bottom))
        box = region.getbbox()
        if box:
            x, y, end, base = box
            blocks.append(dict(index=index, path=path, pixels=region.histogram()[255],
                               box=[x, y + top, end, base + top]))
    common = None
    if count:
        mask.save(output)
        changes = Counter()
        for offset, changed in enumerate(mask.tobytes()):
            if changed:
                y, x = divmod(offset, mask.width)
                changes[before.getpixel((x, y)), after.getpixel((x, y))] += 1
        common = changes.most_common(1)[0]
    return dict(common=common, exact=count == 0, pixels=count, box=mask.getbbox(), blocks=blocks,
                outside=count - sum(b['pixels'] for b in blocks),
                changed=[mask.width * mask.height - c.histogram()[0] for c in channels],
                peak=[c.getextrema()[1] for c in channels])


def bands_for(geometry, paths, scale):
    # qt.cpp prepare(): rule omitted from Qt study geometry, present in Skia.
    blocks = iter(geometry)
    y = 24
    for path in paths:
        if path == 'rule':
            if len(geometry) == len(paths):
                next(blocks)
            height = 12
        else:
            block = next(blocks)
            height = block['height'] if 'height' in block else block['lines'][-1]['bottom']
        yield round(y * scale), round((y + height) * scale), path
        y += height + 18


def traces(file, skia):
    observations = {}
    counters = {}
    for line in file.splitlines():
        event = json.loads(line)
        stage = event['stage']
        if stage == 'study-check':
            geometry = event['geometry']
        elif stage == 'resource':
            resource = event
        elif stage == 'resource-counters':
            counters = event
        elif stage == 'checkpoint':
            paths = ['skia'] * 9 if skia else counters['regions']
            if skia:
                paths[2] = 'rule'
            observations[event['id']] = dict(
                geometry=hashlib.sha256(json.dumps(geometry, sort_keys=True).encode()).hexdigest(),
                generation=resource['generation'], resource=resource['resourceGeneration'],
                uploads=counters.get('uploads'), paints=counters.get('rasterPaints'),
                bands=list(bands_for(geometry, paths, event['buffer'][0] / 800)))
    return observations


def diagnose(root, output):
    inventory = (root / 'artifact-manifest.json').read_bytes()
    if hashlib.sha256(inventory).hexdigest() != 'da219e725a05dbabbef5f1f509fd17968de8985c83238ccb3854da519cf430a4':
        raise ValueError('expected the December Wayland rerun inventory')
    manifest = json.loads(inventory)

    def verified(name):
        path = root / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != manifest[name]['sha256']:
            raise ValueError(f'changed evidence: {name}')
        return path

    if json.loads(verified('schedule.json').read_bytes()) != schedule():
        raise ValueError('unexpected schedule')
    frozen = json.loads(verified('frozen.json').read_bytes())['identities']
    fresh = {}
    rows = []
    missing = []
    captures = {}
    for attempt in schedule():
        folder = attempt['id']
        config = attempt['config']['id']
        hashes = json.loads(verified(folder + '/ready-runtime.json').read_bytes())['hashes']
        fonts = {k: v for k, v in hashes.items() if '/fonts/' in k}
        if any(frozen[k] != v for k, v in fonts.items()):
            raise ValueError(f'font mismatch: {folder}')
        events = traces(verified(folder + '/stdout.jsonl').read_text(), config.startswith('skia'))
        first = {}
        for i, scale in enumerate(attempt['scales']):
            label = f'point-{i}'
            name = f'{folder}/{label}.json'
            if name not in manifest:
                missing.append(name)
                continue
            point = json.loads(verified(name).read_bytes())
            if point['scale'] != scale or point['label'] != label:
                raise ValueError(name)
            pre, post = [f'{folder}/checkpoint-{key}.png' for key in ('pre-' + label, label)]
            for key, filename in [('pre-' + label, pre), (label, post)]:
                verified(filename)
                obs = events[key]
                if obs['generation'] != point['mapping']['generation']:
                    raise ValueError(filename)
                captures[filename] = dict(obs, fonts=fonts)
            if events[label]['resource'] != point['resource']['resourceGeneration']:
                raise ValueError(f'resource mismatch: {name}')
            pairs = [('input', pre, post)]
            if attempt['kind'] == 'fresh':
                fresh[config, scale] = pre, post
            else:
                before, after = fresh[config, scale]
                pairs.extend([('fresh-pre', before, pre), ('fresh-post', after, post)])
                if scale in first:
                    pairs.append(('repeat', first[scale], post))
                first.setdefault(scale, post)
            for kind, left, right in pairs:
                target = f'{folder}-{i}-{kind}.png'
                stats = compare(root / left, root / right, captures[right]['bands'], output / target)
                rows.append(dict(config=config, scale=scale, kind=kind, left=left, right=right,
                                 mask=None if stats['exact'] else target, **stats))
    return dict(missing=missing, captures=captures, comparisons=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(args.run.resolve()):
        parser.error('choose an output outside the evidence directory')
    args.output.mkdir(parents=True)
    report = diagnose(args.run, args.output)
    (args.output / 'pixels.json').write_text(json.dumps(report, indent=2) + '\n')
    print(len(report['comparisons']), 'comparisons,', len(report['missing']), 'missing checkpoints')

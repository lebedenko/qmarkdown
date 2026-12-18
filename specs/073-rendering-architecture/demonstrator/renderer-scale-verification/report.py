#!/usr/bin/env python3
"""Summarize independent gates; keep captures and contact sheets in ignored storage."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from common import load, save, sha
from contract import GATES, configurations, fresh_equality, schedule
from prepare import allocated


def trace_rows(path):
    trace = path.with_name('stdout.jsonl')
    rows = []
    if trace.exists():
        with trace.open('rb') as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    return rows


def command_completed(result):
    # Older attempts recorded operation deadlines only in the error list.
    return result.get('exerciseCompleted', not any(
        'deadline' in error for error in result['errors']))


def read_result(path, rows=None):
    result = load(path)
    if result['attempt']['kind'] == 'fresh':
        if rows is None:
            rows = trace_rows(path)
        completed = command_completed(result)
        gates = result['gates']
        gates['renderingEquality'] = fresh_equality(gates['renderingEquality'], rows, completed)
    return result


def report(directory):
    records = []
    for attempt in schedule():
        path = directory / attempt['id'] / 'result.json'
        if path.exists():
            records.append(read_result(path))
    lines = ['# Renderer scale verification', '',
             'Only the bounded current-runtime document-fixture cohort is covered.', '',
             '| Configuration | ' + ' | '.join(GATES) + ' |',
             '| --- | ' + ' | '.join('---' for _ in GATES) + ' |']
    summary = []
    for config in configurations():
        rows = [r for r in records if r['attempt']['config']['id'] == config['id']]
        gates = {}
        for gate in GATES:
            values = [r['gates'][gate] for r in rows]
            gates[gate] = ('failed' if 'failed' in values else 'passed' if len(rows) == 5 and
                           all(v == 'passed' for v in values) else 'incomplete')
        lines.append('| ' + config['id'] + ' | ' + ' | '.join(gates.values()) + ' |')
        summary.append(dict(configuration=config['id'], attempts=len(rows), gates=gates))
        captures = []
        for row in rows:
            folder = directory / row['attempt']['id']
            for point in sorted(folder.glob('point-*.json')):
                state = load(point)
                path = folder / ('checkpoint-' + state['label'] + '.png')
                if path.exists():
                    captures.append((f"{row['attempt']['kind']} {state['scale'] * 100:g}%", path))
        if captures:
            sheet = Image.new('RGB', (4*320, ((len(captures)+3)//4)*260), '#dedede')
            draw = ImageDraw.Draw(sheet)
            for i, (label, path) in enumerate(captures):
                with Image.open(path) as image:
                    thumb = ImageOps.contain(image.convert('RGB'), (316, 236))
                    x, y = (i%4)*320, (i//4)*260
                    sheet.paste(thumb, (x, y+22));draw.text((x+3, y+3), label, fill='black')
            sheet.save(directory / (config['id'] + '-contact.png'))
    lines += ['', f'{len(records)}/50 scheduled attempts have result records.', '',
              'A lifecycle failure does not invalidate valid pre-exit observations. Missing',
              'evidence remains incomplete. Owner visual acceptance, full-fixture graphical',
              'qualification, performance, historical attribution and backend selection remain',
              'separate.', '', '## Reproduction', '',
              'Each attempt retains `launch.json`, its exact arguments, wire/toolkit records,',
              'verified output configurations and per-checkpoint evidence. Use the sibling',
              '`run.py` only for a newly approved cohort; it refuses attempts to resume or retry.', '']
    for row in records:
        if row['errors'] or 'failed' in row['gates'].values():
            lines.append(f"- Attempt {row['attempt']['id']}: {row['errors']}; gates {row['gates']}.")
    lines += ['', 'Next step: review failed/incomplete gates and propose a separate bounded',
              'follow-up before changing rendering behavior or repeating attempts.']
    (directory / 'report.md').write_text('\n'.join(lines) + '\n')
    manifest = {str(p.relative_to(directory)): dict(sha256=sha(p), bytes=p.stat().st_size)
                for p in sorted(directory.rglob('*')) if p.is_file() and p.name != 'artifact-manifest.json'}
    save(directory / 'artifact-manifest.json', manifest)
    save(directory / 'summary.json', dict(configurations=summary, attempts=len(records),
         allocatedBytes=allocated(directory), manifestSha256=sha(directory / 'artifact-manifest.json')))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    report(parser.parse_args().directory.resolve())

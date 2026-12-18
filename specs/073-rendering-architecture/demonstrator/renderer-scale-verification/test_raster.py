import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import raster_analysis as analysis
import raster_probe as probe
from common import ROOT, save, sha
from raster_instrument import PACK_ROWS


class ProbeTests(unittest.TestCase):
    outputs = [dict(name='DP-1', enabled=True, scale=1.25), dict(name='DP-2', enabled=False)]

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def records(self, repaint=False):
        rows = []
        for i, prefix in enumerate(('pre-', '')):
            label = prefix + 'point-0'
            name = 'checkpoint-' + label
            if not i or repaint:
                path = self.root / f'block-1-{i+1}.rgba'
                path.write_bytes(bytes([1, 2, 3, 4]))
                resource = dict(file=path.name, block=1, paints=i+1, uploads=i+1, generation=i+1,
                                format='RGBA8888_Premultiplied', sha256=sha(path), size=[1, 1],
                                paintSelection=[0, 0], geometry=[1, 2, 1, 1], origin=[1, 2],
                                phase=[0, 0], fraction=[0, 0], target=[0, 0, 1, 1], dpr=1, zoom=1)
                rows.append(dict(stage='raster-paint', resource=resource.copy()))
            size = [800, 600]
            Image.new('RGBA', size).save(self.root / (name + '.png'))
            rows.extend([dict(stage='study-check', checkpoint=label, geometry=[{}, {}]),
                         dict(stage='capture', name=name),
                         dict(stage='raster-capture', name=name, resource=resource.copy(),
                              selection=[0, 0], sceneGeneration=resource['generation'], retained=bool(i and not repaint)),
                         dict(stage='resource', resourceGeneration=resource['generation'], generation=1, buffer=size),
                         dict(stage='resource-counters', regions=['native', 'phase-raster-fallback'],
                              rasterPaints=2, uploads=2),
                         dict(stage='capture-mapping', name=name, generation=1, window=size, buffer=size,
                              dpr=1, zoom=1, output='DP-1'),
                         dict(stage='checkpoint', id=label, generation=1, buffer=size)])
        return rows

    def test_padded_scanlines(self):
        prefix = ROOT / 'build-ci/073-renderer-scale/Qt/6.8.0/gcc_64'
        if not prefix.is_dir():
            self.skipTest('retained minimum SDK unavailable')
        source = self.root / 'padding.cpp'
        source.write_text("""
        #include <QtGui/QImage>
        int main() {
            uchar data[] = {1,2,3,4,99,99,99,99,5,6,7,8,99,99,99,99};
            QImage image(data,1,2,8,QImage::Format_RGBA8888_Premultiplied);
        """ + PACK_ROWS + """
            return bytes.toHex() != "0102030405060708";
        }
        """)
        exe = self.root / 'padding'
        subprocess.run(['c++', '-std=c++17', '-fPIC', source, '-o', exe, '-isystem', prefix / 'include',
                        '-L', prefix / 'lib', '-lQt6Gui', '-lQt6Core'], check=True)
        subprocess.run([exe], env=dict(os.environ, LD_LIBRARY_PATH=str(prefix / 'lib')), check=True)

    def test_association(self):
        for repaint in (True, False):
            rows = self.records(repaint)
            self.assertEqual(analysis.associate(self.root, rows, [1])['point-0']['retained'], not repaint)
            for invalid in (rows[:-1], rows[1:], rows + [rows[-1]], rows[:3] + rows[2:]):
                with self.assertRaises(ValueError):
                    analysis.associate(self.root, invalid, [1])
        for field, value in [('block', 2), ('uploads', 0), ('generation', 1), ('sha256', 'bad')]:
            rows = self.records(True)
            rows[8]['resource'][field] = value
            with self.assertRaises(ValueError):
                analysis.associate(self.root, rows, [1])
        rows = self.records(True)
        rows[11]['resource'] = rows[0]['resource']
        with self.assertRaises(ValueError):
            analysis.associate(self.root, rows, [1])

    def test_pair(self):
        captures = []
        for key, point in [('01', 'point-0'), ('02', 'point-3')]:
            folder = self.root / key
            folder.mkdir()
            path = folder / 'block-1-1.rgba'
            path.write_bytes(bytes([0, 0, 0, 0] if key == '01' else [1, 0, 0, 2]))
            image = Image.new('RGBA', (800, 600))
            if key == '02':
                image.putpixel((4, 2), (0, 1, 0, 0))
                image.putpixel((4, 20), (0, 0, 1, 0))
            image.save(folder / 'frame.png')
            resource = self.records()[0]['resource']
            resource['sha256'] = sha(path)
            captures.append({point: dict(resource=resource, name='frame', layoutSha256='same', selection=[0, 0])})
        result = analysis.pair(self.root, self.root, captures, '')
        self.assertEqual(result['raster']['peak'], [1, 0, 0, 2])
        self.assertEqual(result['frame']['outside'], 1)
        self.assertFalse(result['blockExact'])
        self.assertEqual(len({analysis.diagnosis(a, b) for a in (True, False) for b in (True, False)}), 4)
        self.assertEqual(analysis.analyze(self.root, self.root / 'missing', [])['status'], 'incomplete diagnosis')

    def test_offline_report(self):
        specs = probe.attempts()
        save(self.root / 'frozen.json', dict(attempts=specs))
        template = self.records()
        for spec in specs:
            folder = self.root / spec['id']
            folder.mkdir()
            gates = dict.fromkeys(probe.run.GATES, 'passed')
            save(folder / 'result.json', dict(attempt=spec, checkpointCount=len(spec['scales']), gates=gates))
            with (folder / 'stdout.jsonl').open('w') as stream:
                for index, scale in enumerate(spec['scales']):
                    count = index + 1
                    path = folder / f'block-1-{count}.rgba'
                    path.write_bytes(bytes(4))
                    size = [int(800 * scale), int(600 * scale)]
                    for event in template:
                        row = json.loads(json.dumps(event).replace('point-0', f'point-{index}'))
                        if 'resource' in row:
                            row['resource'].update(paints=count, uploads=count, generation=count, file=path.name,
                                                   sha256=sha(path), geometry=[0, 0, 1, 1], origin=[0, 0],
                                                   dpr=scale, target=[0, 0, 1/scale, 1/scale])
                        for field in ('generation', 'sceneGeneration', 'resourceGeneration', 'rasterPaints', 'uploads'):
                            if field in row:
                                row[field] = count
                        if 'buffer' in row:
                            row['buffer'] = size
                        if 'dpr' in row:
                            row['dpr'] = scale
                        if row['stage'] == 'capture':
                            Image.new('RGBA', size).save(folder / (row['name'] + '.png'))
                        print(json.dumps(row), file=stream)
        save(self.root / 'hashes.json', {str(p.relative_to(self.root)): sha(p)
                                        for p in self.root.rglob('*') if p.is_file()})
        with tempfile.TemporaryDirectory() as parent:
            report = Path(parent) / 'report'
            result = analysis.analyze(self.root, report, specs)
            self.assertEqual(result['status'], 'complete', result)
            for key in ('pre', 'post'):
                self.assertEqual(result[key]['diagnosis'], 'failure did not reproduce')
                self.assertTrue(result[key]['frame']['exact'])

    def test_supervisor(self):
        specs = probe.schedule(self.outputs)
        self.assertEqual([s['scales'] for s in specs], [[1], [2, 1.5, 1.25, 1]])
        self.assertEqual([s['kind'] for s in specs], ['fresh', 'persistent'])
        self.assertTrue(all(s['config']['id'] == '6.8.0-curve-opengl' for s in specs))
        with self.assertRaises(probe.run.Fatal):
            probe.schedule(self.outputs + [dict(name='other', enabled=True)])
        for case in ('complete', 'interrupt', 'restore', 'drift'):
            build = self.root / case
            (build / 'source').mkdir(parents=True)
            (build / 'source/qt.cpp').write_text('raster-capture')
            directory = self.root / (case + '-evidence')
            frozen = dict(original=self.outputs, attempts=specs)

            def freeze(*args, **kwargs):
                save(args[1] / 'frozen.json', frozen)
                return frozen

            def launch(folder, *args):
                self.assertEqual(probe.run.events(directory)[-1], dict(event='reserve', id=folder.name))
                if case == 'interrupt':
                    raise KeyboardInterrupt

            reads = [self.outputs, []] if case == 'drift' else [self.outputs] * 4
            with (patch.object(os, 'geteuid', return_value=1000),
                  patch.object(probe.validate_qt, 'freeze', side_effect=freeze),
                  patch.object(probe.run, 'verify_frozen'),
                  patch.object(probe.run, 'read_outputs', side_effect=reads),
                  patch.object(probe.run.runtime, 'restore', side_effect=RuntimeError if case == 'restore' else None) as restore,
                  patch.object(probe, 'attempt', side_effect=launch) as attempt):
                if case == 'complete':
                    probe.validate(build, directory, None)
                else:
                    with self.assertRaises(KeyboardInterrupt if case == 'interrupt' else RuntimeError):
                        probe.validate(build, directory, None)
                with self.assertRaises(FileExistsError):
                    probe.validate(build, build / 'retry', None)
                self.assertEqual(attempt.call_count, 2 if case == 'complete' else 1)
                self.assertEqual(restore.call_count, attempt.call_count)
                restore.assert_called_with(self.outputs)


if __name__ == '__main__':
    unittest.main()

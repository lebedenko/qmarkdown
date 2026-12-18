import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import caret
import contract as c
from common import DEMO, HERE, module
from instrument import generate
from prepare import MAX_BYTES, MAX_SECONDS, Preparation


class ExerciseTests(unittest.TestCase):
    motion = dict(stage='replay', operation='captured-motion-pose', exact=True)
    done = dict(stage='exercise-complete')

    def test_fresh_equality_requires_completion(self):
        rows = [self.motion, self.done]
        self.assertEqual(c.fresh_equality('passed', rows, True), 'passed')
        self.assertEqual(c.fresh_equality('incomplete', rows, True), 'incomplete')
        self.assertEqual(c.fresh_equality('passed', [self.motion], True), 'incomplete')
        self.assertEqual(c.fresh_equality('passed', rows, False), 'incomplete')
        self.assertEqual(c.fresh_equality('passed', [self.done], True), 'failed')

    def test_failures_survive_timeout(self):
        self.assertEqual(c.fresh_equality('failed', [], False), 'failed')
        mismatch = dict(stage='replay', exact=False)
        self.assertEqual(c.fresh_equality('passed', [mismatch], False), 'failed')
        self.assertEqual(c.fresh_equality('passed', [self.motion, mismatch, self.done], True), 'failed')

    def test_retained_deadline_and_independent_shutdown(self):
        import json
        from common import load, save
        reporter = module('verification_report_test', HERE / 'report.py')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'result.json'
            gates = dict(renderingEquality='passed', shutdown='failed')
            save(path, dict(attempt=dict(kind='fresh'), gates=gates, errors=['operation/shutdown deadline']))
            path.with_name('stdout.jsonl').write_text(''.join(
                json.dumps(row) + '\n' for row in [self.motion, self.done]))
            self.assertEqual(reporter.read_result(path)['gates'],
                             dict(renderingEquality='incomplete', shutdown='failed'))
            self.assertEqual(load(path)['gates'], gates)


class CaretTests(unittest.TestCase):
    def observations(self, name):
        fixture = next(f for f in caret.manifest({})['fixtures'] if f['id'] == name)
        block, = fixture['blocks']
        cells = [dict(start=i, end=i + 1, width=48 if i == 2 and block['objects'] else 10,
                      rtl=name == 'rtl-object' and i < 2) for i in range(len(block['text']))]
        tests = [dict(kind='hit', block=0, expected=offset, actual=offset, allowed=[offset])
                 for c in cells for offset in ([c['end'], c['start']] if c['rtl'] else [c['start'], c['end']])]
        tests += [dict(kind=kind, actual=block['text']) for kind in ('source-forward', 'source-reverse')]
        records = [dict(stage='study-check', checkpoint=name, geometry=[dict(cells=cells)]),
                   dict(stage='offline-input-check', fixture=name, passed=True, tests=tests)]
        return fixture, records, tests

    def test_coincident_allowance_cannot_mask_terminal_hit_or_partial_drag(self):
        fixture, records, tests = self.observations('terminal-fl')
        self.assertTrue(caret.evaluate([fixture], records)[0]['passed'])
        tests[3].update(actual=1, allowed=[1, 2])
        tests[-1]['actual'] = 'f'
        result, = caret.evaluate([fixture], records)
        self.assertFalse(result['passed'])
        self.assertFalse(result['checks']['terminal'])
        self.assertFalse(result['checks']['source-reverse'])

    def test_object_boundaries_and_adjacent_text_each_require_dispatched_hits(self):
        fixture, records, tests = self.observations('rtl-object')
        self.assertTrue(caret.evaluate([fixture], records)[0]['passed'])
        tests[3]['actual'] = 2
        tests[4]['actual'] = 3
        result, = caret.evaluate([fixture], records)
        self.assertFalse(result['passed'])
        self.assertFalse(result['checks']['objectBoundaries'])
        self.assertFalse(result['checks']['adjacentRtlEdge'])

    def test_absent_event_receipt_fails(self):
        fixture, records, _ = self.observations('ltr-object')
        self.assertFalse(caret.evaluate([fixture], records[:1])[0]['passed'])


class ContractTests(unittest.TestCase):
    def receipt(self):
        identity = dict(window=1, surface=2, context=3, device=4)
        return [dict(stage='scale-contract', generation=1, window=[800, 600], logical=[800, 600],
                     buffer=[1000, 750], density=1.25, zoom=1, scroll=0),
                dict(stage='resource', generation=1, buffer=[1000, 750], identity=identity),
                dict(stage='input-check', generation=1, tests=[dict(actual='source', expected='source')]),
                dict(stage='checkpoint', generation=1, id='test', buffer=[1000, 750])]

    def test_exact_schedule(self):
        rows = c.schedule()
        self.assertEqual(len(rows), 50)
        self.assertEqual(sum(r['kind'] == 'fresh' for r in rows), 40)
        self.assertEqual(sum(len(r['scales']) for r in rows), 110)
        self.assertTrue(all(r['fixture'] == 'document' for r in rows))
        self.assertEqual(rows[0]['config']['id'], '6.8.0-distance-opengl')
        self.assertEqual(rows[-1]['config']['id'], 'skia-vulkan')
        self.assertEqual(rows[-1]['scales'], list(c.TRANSITIONS))

    def test_reservation_cannot_retry_or_reorder(self):
        first = c.schedule()[0]
        event = c.reserve([], first, 0)
        for events, attempt in (([event], first), ([], c.schedule()[1])):
            with self.assertRaises(ValueError):
                c.reserve(events, attempt, 0)

    def test_interruption_requires_restoration(self):
        event = c.reserve([], c.schedule()[0], 0)
        with self.assertRaises(RuntimeError):
            c.reserve([event], c.schedule()[1], 1)
        restored = dict(event='restored', id='00')
        self.assertEqual(c.reserve([event, restored], c.schedule()[1], 1)['id'], '01')

    def test_terminal_and_total_limits(self):
        for events, elapsed in (([], 7200), ([], float('nan')), ([dict(event='stop')], 0)):
            with self.assertRaises(RuntimeError):
                c.reserve(events, c.schedule()[0], elapsed)

    def test_resource_limits(self):
        for age, op, rss, startup in ((120, 0, 0, False), (0, 10, 0, False),
                                      (0, 20, 0, True), (0, 0, 4*1024**3, False)):
            with self.assertRaises((RuntimeError, TimeoutError)):
                c.limits(age, op, rss, startup)
        c.limits(119, 19, 1, True)

    def test_missing_evidence_is_incomplete(self):
        rows = self.receipt()
        for i in range(len(rows)):
            result = c.checkpoint(rows[:i] + rows[i+1:], 'test', 1.25)
            self.assertTrue(all(v == 'incomplete' for v in result.values()))

    def test_independent_gates(self):
        result = c.checkpoint(self.receipt(), 'test', 1.25)
        self.assertEqual(result['physicalSizing'], 'passed')
        self.assertEqual(result['rasterDensity'], 'passed')
        self.assertEqual(result['shutdown'], 'incomplete')
        self.assertEqual(result['renderingEquality'], 'incomplete')

    def test_stale_generation(self):
        for index in (1, 2, 3):
            rows = self.receipt();rows[index]['generation'] = 0
            with self.assertRaises(ValueError):
                c.checkpoint(rows, 'test', 1.25)

    def test_wrong_buffer_and_physical_size(self):
        rows = self.receipt();rows[1]['buffer'] = [1600, 1200]
        self.assertEqual(c.checkpoint(rows, 'test', 1.25)['rasterDensity'], 'failed')
        rows[0]['logical'] = [400, 300]
        self.assertEqual(c.checkpoint(rows, 'test', 1.25)['physicalSizing'], 'failed')

    def test_context_replacement(self):
        previous = dict(generation=1, identity=dict(window=1, surface=2, context=99, device=4))
        self.assertEqual(c.checkpoint(self.receipt(), 'test', 1.25, previous)['resourceContinuity'], 'failed')

    def test_wrong_input_expectation(self):
        rows = self.receipt();rows[2]['tests'][0]['actual'] = 'wrong'
        self.assertEqual(c.checkpoint(rows, 'test', 1.25)['inputSource'], 'failed')

    def test_reordered_evidence_is_rejected(self):
        rows = self.receipt();rows.reverse()
        with self.assertRaises(ValueError):
            c.checkpoint(rows, 'test', 1.25)

    def test_missing_native_identity_is_incomplete(self):
        for key in ('context', 'device'):
            rows = self.receipt();del rows[1]['identity'][key]
            gates = c.checkpoint(rows, 'test', 1.25)
            self.assertEqual(gates['resourceContinuity'], 'incomplete')
            self.assertEqual(gates['inputSource'], 'passed')

    def test_shutdown_does_not_discard_preexit_pass(self):
        result = c.aggregate([c.checkpoint(self.receipt(), 'test', 1.25)], -9, False)
        self.assertEqual(result['shutdown'], 'failed')
        self.assertEqual(result['rasterDensity'], 'passed')

    def test_preparation_limits(self):
        with tempfile.TemporaryDirectory() as temp:
            preparation = Preparation(Path(temp))
            preparation.previous_seconds = MAX_SECONDS
            with self.assertRaises(RuntimeError):
                preparation.check()
            preparation.previous_seconds = 0
            with patch('prepare.allocated', return_value=MAX_BYTES):
                with self.assertRaises(RuntimeError):
                    preparation.check()

    def test_generated_instrumentation_and_pins(self):
        generator = module('verification_contract_generator_test', DEMO / 'scale-contract/prepare.py')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            generator.generate(root / 'source')
            header = root / 'skia/tools/window/VulkanWindowContext.h'
            header.parent.mkdir(parents=True)
            header.write_text('    bool isValid() override { return true; }\n')
            generate(root / 'source', root / 'skia')
            self.assertIn('if(command=="exercise") { phase=1;exercise=true;window.update(); }',
                          (root / 'source/qt.cpp').read_text())
            self.assertIn('QCoreApplication::sendEvent', (root / 'source/qt.cpp').read_text())
            self.assertIn('SDL_PushEvent', (root / 'source/native.cpp').read_text())
            self.assertIn('missing layout endpoint', (root / 'source/native.cpp').read_text())
            with self.assertRaises(ValueError):
                generate(root / 'source', root / 'skia')

    def test_authoritative_input_coverage(self):
        fixture = dict(blocks=[dict(text='A😀')])
        rows = [dict(kind='hit', block=0, actual=n, expected=n) for n in (0, 3)]
        rows += [dict(kind=kind, block=0, actual='A😀', expected='A😀')
                 for kind in ('source-forward', 'source-reverse')]
        self.assertTrue(c.validate_inputs(dict(tests=rows), fixture))
        with self.assertRaises(ValueError):
            c.validate_inputs(dict(tests=rows[:-1]), fixture)
        rows[-1]['expected'] = 'forged'
        with self.assertRaises(ValueError):
            c.validate_inputs(dict(tests=rows), fixture)

    def test_decoded_pixel_equality(self):
        from PIL import Image
        runner = module('verification_runner_pixel_test', HERE / 'run.py')
        with tempfile.TemporaryDirectory() as temp:
            left, right = Path(temp) / 'a.png', Path(temp) / 'b.png'
            Image.new('RGB', (3, 3), 'white').save(left, compress_level=0)
            Image.new('RGBA', (3, 3), 'white').save(right, compress_level=9)
            self.assertTrue(runner.pixels_equal(left, right))
            Image.new('RGB', (3, 3), 'black').save(right)
            self.assertFalse(runner.pixels_equal(left, right))

    def test_checkpoint_capture_evidence(self):
        absent = None
        for kind, post, pre, fresh, repeat, expected in (
                ('fresh', 'white', 'white', absent, absent, 'passed'),
                ('fresh', 'white', 'white', 'black', 'black', 'passed'),
                ('fresh', 'white', absent, absent, absent, 'incomplete'),
                ('fresh', absent, 'white', absent, absent, 'incomplete'),
                ('persistent', 'white', 'white', absent, absent, 'incomplete'),
                ('persistent', 'white', 'white', 'missing', absent, 'incomplete'),
                ('persistent', 'white', 'white', 'white', 'missing', 'incomplete'),
                ('persistent', 'white', 'white', 'white', 'white', 'passed'),
                ('persistent', 'white', absent, 'black', absent, 'failed'),
                ('persistent', 'white', 'black', 'white', absent, 'failed'),
                ('persistent', 'white', 'white', absent, 'black', 'failed')):
            with self.subTest(kind=kind, post=post, pre=pre, fresh=fresh, repeat=repeat):
                gates, _ = self.observe(kind=kind, post=post, pre=pre, fresh=fresh, repeat=repeat)
                self.assertEqual(gates['renderingEquality'], expected)
                self.assertEqual(gates['resourceContinuity'], 'passed')
                self.assertEqual(gates['inputSource'], 'passed')

    wire = ('wl_output@8.name("DP-1")\nwl_surface@12.enter(wl_output@8)\n'
            'wp_fractional_scale_v1@15.preferred_scale(150)\n')
    creation = 'wl_compositor@3.create_surface(new id wl_surface@12)\n'

    def observe(self, kind='fresh', post='white', pre='white', fresh=None, repeat=None,
                wire=None, prior=None, native_changed=False, index=0):
        from PIL import Image
        from common import save
        runner = module('verification_runner_checkpoint_test', HERE / 'run.py')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            def capture(name, color):
                path = root / name
                if color not in (None, 'missing'):
                    Image.new('RGB', (3, 3), color).save(path)
                return path

            label = f'point-{index}'
            capture(f'checkpoint-pre-{label}.png', pre)
            capture(f'checkpoint-{label}.png', post)
            reference = capture('fresh.png', fresh) if fresh is not None else None
            repeats = {1.25: capture('repeat.png', repeat)} if repeat is not None else {}
            save(root / 'fixtures.json', dict(fixtures=[dict(id='document', blocks=[dict(text='x')])]))
            (root / 'wayland.log').write_text(self.creation + self.wire if wire is None else wire)
            rows = self.receipt()
            rows[-1]['id'] = rows[-2]['id'] = label
            rows[-2]['tests'] = [dict(kind='hit', block=0, actual=i, expected=i) for i in (0, 1)]
            rows[-2]['tests'] += [dict(kind='source-' + direction, block=0, actual='x', expected='x')
                                  for direction in ('forward', 'reverse')]
            identity = rows[1]['identity'].copy()
            if native_changed:
                rows[1]['identity']['device'] = 5
            previous = (dict(generation=1, scale=1.25, identity=identity, wireSurfaces=prior)
                        if prior is not None else None)
            client = SimpleNamespace(folder=root, frozen=dict(build=str(root)), rows=rows,
                                     attempt=dict(kind=kind), command=lambda *_: None,
                                     loaded_identity=lambda: {})
            state, next_previous = runner.observe_checkpoint(client, index, 1.25, previous, reference, repeats)
            return state['gates'], next_previous

    def test_checkpoint_surface_evidence(self):
        complete = self.creation + self.wire
        xdg = complete.replace('wl_output@8.name("DP-1")',
            'get_xdg_output(new id zxdg_output_v1@9, wl_output@8)\nzxdg_output_v1@9.name("DP-1")')
        for wire, prior, changed, density, continuity in (
                ('', None, False, 'incomplete', 'incomplete'),
                ('wp_fractional_scale_v1@15.preferred_scale(150)', None, False, 'incomplete', 'incomplete'),
                (complete.replace('DP-1', 'DP-2'), None, False, 'failed', 'failed'),
                (complete + 'wl_output@8.name("DP-2")', None, False, 'failed', 'failed'),
                (complete.replace('wl_output@8.name("DP-1")', ''), None, False, 'incomplete', 'incomplete'),
                (self.wire, None, False, 'passed', 'incomplete'),
                (xdg, None, False, 'passed', 'passed'),
                (xdg + 'wl_output@8.name("DP-2")', None, False, 'failed', 'failed'),
                (complete.split('wp_fractional_scale')[0], None, False, 'incomplete', 'passed'),
                (complete.replace('preferred_scale(150)', 'preferred_scale(120)'), None, False, 'failed', 'passed'),
                (complete, [], False, 'passed', 'incomplete'),
                ('', ['12'], False, 'incomplete', 'incomplete'),
                (complete, ['12'], False, 'passed', 'passed'),
                (complete, ['10'], False, 'passed', 'failed'),
                (complete + self.creation, ['12'], False, 'passed', 'failed'),
                (complete + 'wl_surface@12.destroy()', ['12'], False, 'passed', 'failed'),
                ('', [], True, 'incomplete', 'failed')):
            with self.subTest(wire=wire, prior=prior, changed=changed):
                transition = prior is not None
                gates, _ = self.observe(wire=wire, prior=prior, native_changed=changed,
                    index=int(transition), kind='persistent' if transition else 'fresh', fresh='white')
                self.assertEqual(gates['physicalSizing'], 'passed')
                self.assertEqual(gates['renderingEquality'], 'passed')
                self.assertEqual(gates['inputSource'], 'passed')
                self.assertEqual(gates['rasterDensity'], density)
                self.assertEqual(gates['resourceContinuity'], continuity)

    def test_checkpoint_requires_prior_observation_and_repeat_capture(self):
        gates, _ = self.observe(kind='persistent', fresh='white', index=1)
        self.assertEqual(gates['resourceContinuity'], 'incomplete')
        self.assertEqual(gates['renderingEquality'], 'passed')
        gates, _ = self.observe(kind='persistent', fresh='white', index=4, prior=['12'])
        self.assertEqual(gates['resourceContinuity'], 'passed')
        self.assertEqual(gates['renderingEquality'], 'incomplete')

    def test_complete_restoration_and_wrong_output(self):
        runner = module('verification_runner_restore_test', HERE / 'run.py')
        original = [dict(name='DP-1', enabled=True, scale=1.25, transform='normal',
                         adaptive_sync=False, position=dict(x=0, y=0),
                         modes=[dict(current=True, width=3840, height=2160, refresh=59.997002)])]
        with patch.object(runner.runtime.subprocess, 'run') as command, patch.object(
                runner.runtime, 'outputs', return_value=original):
            runner.runtime.restore(original)
            argv = command.call_args.args[0]
            for arg in ('--mode', '--pos', '--transform', '--adaptive-sync', '--scale'):
                self.assertIn(arg, argv)
        wrong = [dict(original[0], scale=2)]
        with patch.object(runner.runtime.subprocess, 'run'), patch.object(runner.runtime, 'outputs', return_value=wrong):
            with self.assertRaises(RuntimeError):
                runner.runtime.restore(original)
        with self.assertRaises(runner.Fatal):
            runner.change_scale([dict(name='wrong', enabled=True)], 1)

    def test_incomplete_preparation_cannot_launch(self):
        from common import save
        runner = module('verification_runner_freeze_test', HERE / 'run.py')
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            save(root / 'preparation-result.json', dict(complete=False))
            with patch.object(runner.subprocess, 'Popen', side_effect=AssertionError('unexpected launch')):
                with self.assertRaises(ValueError):
                    runner.freeze(root, root / 'run', None)

    def test_interruption_restores_and_terminally_records_reservation(self):
        from common import load, save, sha
        runner = module('verification_runner_interrupt_test', HERE / 'run.py')
        original = [dict(name='DP-1', enabled=True, scale=1.25)]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            save(root / 'schedule.json', c.schedule()[:1])
            save(root / 'frozen.json', dict(build=temp, original=original, runtimeSnapshot=None,
                                            scheduleSha256=sha(root / 'schedule.json')))
            with patch.object(runner, 'schedule', return_value=c.schedule()[:1]), patch.object(
                    runner, 'verify_frozen'), patch.object(runner, 'allocated', return_value=0), patch.object(
                    runner.runtime, 'outputs', return_value=original), patch.object(
                    runner, 'change_scale', return_value=original), patch.object(
                    runner, 'Client', side_effect=KeyboardInterrupt('injected interruption')), patch.object(
                    runner.runtime, 'restore') as restore:
                with self.assertRaises(KeyboardInterrupt):
                    runner.execute(root)
                restore.assert_called_once_with(original)
            self.assertEqual([r['event'] for r in runner.events(root)], ['reserve', 'stop', 'restored', 'finished'])
            self.assertEqual(load(root / '00/result.json')['gates']['physicalSizing'], 'incomplete')


if __name__ == '__main__':
    unittest.main()

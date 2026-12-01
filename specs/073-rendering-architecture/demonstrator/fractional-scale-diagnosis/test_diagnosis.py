import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from diagnosis import (SCHEDULE, canonical, checkpoint, limits, protocol, reserve,
                       verify_output, is_file_code, cached_sha, sha)
import run


def output():
    return [dict(name='DP-1', make='test', model='test', serial='1', enabled=True,
                 position=dict(x=0, y=0), transform='normal', scale=2,
                 adaptive_sync=False,
                 modes=[dict(width=1920, height=1080, refresh=60.0, current=True)])]


def records(*lines):
    return [dict(monoNs=i + 1, line=line) for i, line in enumerate(lines)]


CREATE = ' -> wp_fractional_scale_manager_v1#8.get_fractional_scale(new id wp_fractional_scale_v1#9, wl_surface#5)'
PREF = ' [ 123.456] wp_fractional_scale_v1#9.preferred_scale(240)'
DESTROY = ' -> wp_fractional_scale_v1#9.destroy()'


class TraceTests(unittest.TestCase):
    def test_reuse_has_separate_generation(self):
        trace = protocol(records(CREATE, PREF, DESTROY, CREATE, PREF))
        self.assertEqual(trace['errors'], [])
        self.assertEqual([r['generation'] for r in trace['events']], [1, 1, 1, 2, 2])
        self.assertEqual(trace['events'][1]['protocolMs'], 123.456)

    def test_reordered_missing_malformed(self):
        for lines in ((PREF, CREATE), (CREATE, CREATE),
                      (CREATE, 'wp_fractional_scale_v1#9.preferred_scale(bad)')):
            self.assertTrue(protocol(records(*lines))['errors'])
        trace = records(CREATE, PREF)
        trace[1]['monoNs'] = 0
        self.assertIn('reordered receipt clock', protocol(trace)['errors'])

    def test_old_at_syntax(self):
        self.assertEqual(protocol(records(CREATE.replace('#', '@'), PREF.replace('#', '@')))['errors'], [])

    def test_density_and_notification_are_independent(self):
        trace = protocol(records(CREATE, PREF))
        samples = [dict(kind='sample', monoNs=5, density=2, logical=[800, 600], buffer=[1600, 1200])]
        result = checkpoint(trace, samples, 3, 10, 5, 1.25)
        self.assertEqual(result['notification'], 'missing')
        self.assertEqual(result['density'], 2)
        self.assertTrue(result['dimensions'])
        self.assertEqual(result['status'], 'not-converged')

    def test_before_readback_notification(self):
        trace = protocol(records(CREATE, PREF, PREF.replace('240', '150')))
        samples = [dict(kind='sample', monoNs=5, density=1.25, logical=[800, 600], buffer=[1000, 750])]
        result = checkpoint(trace, samples, 4, 10, 5, 1.25, since=3)
        self.assertEqual(result['notification'], 'received')
        self.assertEqual(result['status'], 'converged')

    def test_lifecycle_and_wrong_surface(self):
        trace = protocol(records(CREATE, PREF, DESTROY, CREATE, PREF))
        self.assertEqual(checkpoint(trace, [], 1, 10, 5, 2)['lifecycle'], 'changed-or-unknown')
        self.assertEqual(checkpoint(trace, [], 1, 10, 99, 2)['status'], 'inconclusive')

    def test_deadline(self):
        with self.assertRaises(ValueError):
            checkpoint(dict(events=[], errors=[]), [], 0, 10_000_000_001, 5, 2)


class SafetyTests(unittest.TestCase):
    def test_output_identity_and_full_configuration(self):
        original = output()
        current = copy.deepcopy(original)
        current[0]['scale'] = 1.25
        verify_output(current, original, 'DP-1', 1.25)
        for key, value in [('serial', 'other'), ('transform', '90'), ('enabled', False)]:
            bad = copy.deepcopy(current); bad[0][key] = value
            with self.assertRaises(ValueError):
                verify_output(bad, original, 'DP-1', 1.25)
        with self.assertRaises(ValueError):
            verify_output(current, original, 'HDMI-A-1', 1.25)
        self.assertEqual(canonical(original)[0]['scale'], 2)

    def test_accounting_and_no_retry(self):
        first = SCHEDULE[0]['id']; second = SCHEDULE[1]['id']
        self.assertEqual(reserve([], first), 1800)
        events = [dict(event='start', id=first)]
        with self.assertRaises(ValueError):
            reserve(events, first)
        with self.assertRaises(ValueError):
            reserve(events, second)  # Interrupted reservation consumes budget.
        events.append(dict(event='finish', id=first, seconds=100))
        self.assertEqual(reserve(events, second), 1700)
        with self.assertRaises(ValueError):
            reserve(events, SCHEDULE[2]['id'])

    def test_conditional_control_and_launch_cap(self):
        events = []
        for cell in SCHEDULE[:6]:
            events += [dict(event='start', id=cell['id']), dict(event='finish', id=cell['id'], seconds=10)]
        with self.assertRaises(ValueError):
            reserve(events, SCHEDULE[6]['id'])
        events.append(dict(event='sdl-missing-notification'))
        self.assertEqual(reserve(events, SCHEDULE[6]['id']), 1740)
        for cell in SCHEDULE[6:]:
            events += [dict(event='start', id=cell['id']), dict(event='finish', id=cell['id'], seconds=10)]
        with self.assertRaises(ValueError):
            reserve(events, 'extra')

    def test_wait_accounting_and_identity(self):
        now = [0]
        budget = run.Budget(lambda: now[0])
        now[0] = 3
        budget.pause()
        now[0] = 103
        self.assertEqual(budget.elapsed, 3)
        budget.resume()
        now[0] = 107
        self.assertEqual(budget.elapsed, 7)
        self.assertTrue(run.same_identity(dict(maps='heap1', ldd='address1', hashes={'lib': 'a'}),
                                          dict(maps='heap2', ldd='address2', hashes={'lib': 'a'})))
        self.assertFalse(run.same_identity(dict(hashes={'lib': 'a'}), dict(hashes={'lib': 'b'})))

    def test_deleted_mapping_classification(self):
        self.assertFalse(is_file_code('r-xs', '/memfd:/.glXXXXXX (deleted)'))
        self.assertFalse(is_file_code('r--p', '/etc/ld.so.cache (deleted)'))
        self.assertTrue(is_file_code('r-xp', '/usr/bin/labwc (deleted)'))
        self.assertTrue(is_file_code('r--p', '/usr/lib/libwlroots-0.20.so (deleted)'))
        self.assertTrue(is_file_code('r--p', '/usr/lib/libc.so.6 (deleted)'))

    def test_privileged_observation_freshness_and_pid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'observer.jsonl'
            row = dict(pid=1514, compositor='/usr/bin/labwc', startTime='1',
                       maps='evidence', hashes={}, monoNs=100)
            path.write_text(json.dumps(row) + '\n' + '{partial')
            with patch.object(run, 'RUNTIME_SNAPSHOT', path), patch.object(run.time, 'monotonic_ns', return_value=101):
                self.assertEqual(run.observed_runtime('1514')['pid'], 1514)
                with self.assertRaises(RuntimeError):
                    run.observed_runtime('1515')
            with patch.object(run, 'RUNTIME_SNAPSHOT', path), patch.object(run.time, 'monotonic_ns', return_value=4_000_000_000):
                with self.assertRaises(RuntimeError):
                    run.observed_runtime('1514')

    def test_cached_hash_invalidates_on_file_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'library'
            path.write_text('before')
            first = cached_sha(path)
            self.assertEqual(first, sha(path))
            path.write_text('after')
            self.assertNotEqual(cached_sha(path), first)
            self.assertEqual(cached_sha(path), sha(path))

    def test_limits(self):
        for kwargs in (dict(elapsed=1800), dict(rss=4 * 1024**3 + 1), dict(alive=False), dict(identity=False)):
            args = dict(elapsed=0, rss=0, remaining=1800)
            args.update(kwargs)
            with self.assertRaises(RuntimeError):
                limits(**args)

    @patch.object(run, 'subprocess')
    @patch.object(run, 'outputs', return_value=output())
    def test_restoration_complete_and_readback(self, readback, process):
        run.restore(output())
        args = process.run.call_args.args[0]
        for flag in ('--mode', '--pos', '--transform', '--scale', '--adaptive-sync'):
            self.assertIn(flag, args)
        self.assertIn('1920x1080@60.000000Hz', args)
        readback.return_value = []
        with self.assertRaises(RuntimeError):
            run.restore(output())

    def test_disabled_output_configuration_is_restored(self):
        original = output()
        disabled = copy.deepcopy(original[0])
        disabled.update(name='HDMI-A-1', enabled=False, scale=1.5, transform='90')
        original.append(disabled)
        with patch.object(run, 'outputs', return_value=original), patch.object(run.subprocess, 'run') as execute:
            run.restore(original)
            args = execute.call_args.args[0]
            self.assertIn('--off', args)
            self.assertEqual(args[-4:], ['--scale', '1.5', '--adaptive-sync', 'disabled'])

    def test_restoration_matches_recorded_wlr_schema(self):
        historical = Path(__file__).parents[2] / 'evidence/scale-contract/restoration.json'
        original = json.loads(historical.read_text())['outputs']
        with patch.object(run, 'outputs', return_value=original), patch.object(run.subprocess, 'run') as execute:
            run.restore(original)
            args = execute.call_args.args[0]
            self.assertIn('3840x2160@59.997002Hz', args)
            self.assertEqual(args[-2:], ['--adaptive-sync', 'disabled'])

    def test_interruption_restores_and_accounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            frozen = dict(schedule=SCHEDULE, target='DP-1', original=output(),
                          build='/unused', identities=dict(sdl={}))
            (directory / 'frozen.json').write_text(json.dumps(frozen))
            with patch.object(run, 'inventory', return_value={}), \
                 patch.object(run, 'outputs', return_value=output()), \
                 patch.object(run, 'restore') as restore, \
                 patch('builtins.input', side_effect=EOFError):
                with self.assertRaises(RuntimeError):
                    run.run(directory, SCHEDULE[0]['id'])
                restore.assert_called_once_with(output())
            events = run.read_events(directory / 'journal.jsonl')
            self.assertEqual(events[-1]['seconds'], 1800)
            self.assertIsNotNone(events[-1]['error'])

    def test_freeze_display_failure_has_no_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / 'run'
            with patch.object(run, 'outputs', side_effect=subprocess.CalledProcessError(1, 'wlr-randr')):
                with self.assertRaises(subprocess.CalledProcessError):
                    run.freeze(destination, Path('/unused'), 'DP-1')
            self.assertFalse(destination.exists())


if __name__ == '__main__':
    unittest.main()

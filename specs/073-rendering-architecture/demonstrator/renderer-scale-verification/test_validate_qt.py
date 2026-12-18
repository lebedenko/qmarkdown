import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import validate_qt as validation


class ValidationTests(unittest.TestCase):
    outputs = [dict(name='DP-1', enabled=True, scale=1.25, position=dict(x=0, y=0))]

    def test_schedule_and_output_drift(self):
        specs = validation.schedule(self.outputs)
        self.assertEqual([r['config']['id'] for r in specs],
                         ['6.8.0-distance-opengl', '6.12.0-distance-opengl'])
        for row in specs:
            self.assertEqual((row['kind'], row['fixture'], row['scales']), ('fresh', 'document', [1.25]))
        for extra in ([], self.outputs + [dict(name='DP-2', enabled=True)]):
            with self.assertRaises(validation.run.Fatal):
                validation.schedule(extra)
        changed = [dict(self.outputs[0], position=dict(x=1, y=0))]
        with patch.object(validation.run, 'read_outputs', return_value=changed):
            with self.assertRaises(validation.run.Fatal):
                validation.unchanged(self.outputs)

    def exercise(self, frames, timeout=False, mismatch=False, exit_code=0):
        spec = validation.schedule(self.outputs)[0]
        client = Mock()
        client.rows = [dict(stage='ready', qt='6.8.0', platform='wayland', api=3)]
        state = dict(mapping=dict(logical=[800, 600]), gates=dict(renderingEquality='passed'))

        def command(text, marker):
            self.assertEqual((text, marker), ('exercise', 'exercise-complete'))
            client.rows.extend(dict(stage='motion-frame', frame=i) for i in frames)
            client.rows.append(dict(stage='replay', operation='captured-motion-pose', exact=not mismatch))
            if mismatch:
                raise RuntimeError('client exited')
            client.rows.extend([dict(stage='replay', exact=True),
                                dict(stage='replay', operation='resize-zoom-reset', exact=True)])
            if timeout:
                raise TimeoutError('operation/shutdown deadline')
            client.rows.append(dict(stage=marker))

        def close():
            if timeout:
                client.rows.append(dict(stage='motion-frame', frame=60))
                client.rows.append(dict(stage='exercise-complete'))
            client.rows.append(dict(stage='exit'))
            (folder / 'stdout.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in client.rows))
            return dict(exit=exit_code)

        client.command.side_effect = command
        client.close.side_effect = close
        with tempfile.TemporaryDirectory() as temp, patch.object(validation.run, 'Client', return_value=client), \
                patch.object(validation.run, 'observe_checkpoint', return_value=(state, None)), \
                patch.object(validation.run, 'read_outputs', return_value=self.outputs):
            folder = Path(temp)
            validation.attempt(folder, dict(build=temp, original=self.outputs), spec, 0)
            return validation.summary(folder)

    def test_completion_independent_of_shutdown(self):
        result = self.exercise(range(60), exit_code=1)
        self.assertTrue(result['ordered60'])
        self.assertEqual(result['completion'], 'passed')
        self.assertEqual(result['replay'], 'passed')
        self.assertEqual(result['gates']['renderingEquality'], 'passed')
        self.assertEqual(result['gates']['shutdown'], 'failed')

    def test_late_completion_and_reordered_frames(self):
        result = self.exercise(reversed(range(60)), timeout=True)
        self.assertEqual(len(result['frames']), 60)
        self.assertFalse(result['ordered60'])
        self.assertEqual(result['completion'], 'incomplete')
        self.assertEqual(result['gates']['renderingEquality'], 'incomplete')
        self.assertEqual(result['gates']['shutdown'], 'passed')

    def test_early_mismatch_preserves_progress(self):
        result = self.exercise(range(12), mismatch=True, exit_code=5)
        self.assertEqual(result['frames'], list(range(12)))
        self.assertFalse(result['ordered60'])
        self.assertEqual(result['completion'], 'incomplete')
        self.assertEqual(result['replay'], 'failed')
        self.assertEqual(result['gates']['renderingEquality'], 'failed')

    def test_no_retry_or_scale_write(self):
        frozen = dict(original=self.outputs, attempts=validation.schedule(self.outputs))
        with tempfile.TemporaryDirectory() as temp, patch.object(validation, 'freeze', return_value=frozen), \
                patch.object(validation.run, 'verify_frozen'), patch.object(validation.run, 'change_scale') as scale, \
                patch.object(validation.run.runtime, 'restore') as restore, \
                patch.object(validation.run, 'read_outputs', return_value=self.outputs), \
                patch.object(validation, 'attempt', side_effect=KeyboardInterrupt) as launch:
            root = Path(temp)
            with self.assertRaises(KeyboardInterrupt):
                validation.validate(root, root / 'run', None)
            with self.assertRaises(FileExistsError):
                validation.validate(root, root / 'run', None)
            self.assertEqual(validation.run.events(root / 'run'), [dict(event='reserve', id='01')])
            launch.assert_called_once()
            scale.assert_not_called()
            restore.assert_not_called()

    def test_two_serial_reservations(self):
        frozen = dict(original=self.outputs, attempts=validation.schedule(self.outputs))
        with tempfile.TemporaryDirectory() as temp, patch.object(validation, 'freeze', return_value=frozen), \
                patch.object(validation.run, 'verify_frozen'), patch.object(validation, 'attempt') as launch, \
                patch.object(validation.run, 'read_outputs', return_value=self.outputs):
            root = Path(temp)
            directory = root / 'run'
            validation.validate(root, directory, None)
            self.assertEqual([call.args[2] for call in launch.call_args_list], frozen['attempts'])
            self.assertEqual([(r['event'], r['id']) for r in validation.run.events(directory)],
                             [('reserve', '01'), ('verified', '01'), ('reserve', '02'), ('verified', '02')])

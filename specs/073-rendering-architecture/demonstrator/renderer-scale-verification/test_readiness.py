import os
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from readiness import QT_ROLES, build_inputs, qt_environment, verify_qt_paths
from run import Client, Fatal, freeze


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.build = Path(directory.name)

    def test_freeze_refuses_missing_receipts_before_accessing_display(self):
        names = ('preparation-result.json', 'caret-checks.json', 'offline-checks.json')
        for name in names:
            with self.subTest(name=name), patch('run.runtime.outputs') as outputs:
                destination = self.build / 'run'
                with self.assertRaisesRegex(ValueError, f'missing preparation receipt: {name}'):
                    freeze(self.build, destination, None)
                outputs.assert_not_called()
                self.assertFalse(destination.exists())
            (self.build / name).write_text('{}')

    def test_mismatched_stages_between_qt_builds(self):
        for role, version in QT_ROLES.items():
            prefix = self.build / ('qt-' + role)
            stage = self.build / ('stage-' + role)
            prefix.mkdir()
            stage.mkdir()
            demo = self.build / ('demo-' + role)
            library = demo / 'prepared/src/QMarkdown/libQMarkdown.so'
            library.parent.mkdir(parents=True)
            library.touch()
            client = self.build / role
            client.mkdir()
            shared = f'CMAKE_PREFIX_PATH:PATH={prefix}\nPREPARED_STAGE:PATH={stage}\n'
            (demo / 'CMakeCache.txt').write_text(shared)
            (client / 'CMakeCache.txt').write_text(shared +
                f'EXPECTED_QT:STRING={version}\nPREPARED_LIBRARY:FILEPATH={library}\n')
        with self.assertRaisesRegex(ValueError, 'mismatched staged sources'):
            build_inputs(self.build)

    def test_qt_paths_replaced_and_host_mappings_rejected_at_ready(self):
        prefix = self.build / 'qt'
        platform_dir = prefix / 'lib/qt6/plugins/platforms'
        platform_dir.mkdir(parents=True)
        plugin = platform_dir / 'libqwayland.so'
        plugin.touch()
        core = prefix / 'lib/libQt6Core.so.6.12.0'
        env = qt_environment(dict(os.environ, LD_LIBRARY_PATH='/usr/lib',
                                  QT_PLUGIN_PATH='/usr/lib/qt6/plugins',
                                  QT_QPA_PLATFORM_PLUGIN_PATH='/usr/lib/qt6/plugins/platforms'), prefix)
        self.assertEqual(env['LD_LIBRARY_PATH'], str(prefix / 'lib'))
        self.assertEqual(env['QT_PLUGIN_PATH'], str(platform_dir.parent))
        self.assertEqual(env['QT_QPA_PLATFORM_PLUGIN_PATH'], str(platform_dir))
        verify_qt_paths([core, plugin], prefix, '6.12.0', require_platform=True)
        client = Client.__new__(Client)
        client.attempt = {'config': {'role': 'development', 'qt': '6.12.0'}}
        local = {str(core): 'core', str(plugin): 'plugin'}
        for extra, message in (
                ('/usr/lib/libQt6Gui.so.6.12.0', 'library resolution escaped'),
                ('/usr/lib/qt6/plugins/platforms/libqwayland.so', 'platform plugin escaped')):
            with self.subTest(extra=extra):
                hashes = dict(local, **{extra: 'host'})
                client.frozen = {'qtPrefixes': {'development': str(prefix)}, 'identities': hashes}
                with patch('run.runtime.mapped_runtime', return_value={'hashes': hashes}):
                    client.process = SimpleNamespace(pid=123)
                    with self.assertRaisesRegex(Fatal, message):
                        client.loaded_identity()

    def test_unfrozen_locale_data_is_retained_and_unknown_code_stops_the_run(self):
        client = Client.__new__(Client)
        client.attempt = {'config': {}}
        client.frozen = {'identities': {}}
        client.process = SimpleNamespace(pid=123)
        locale = '/usr/lib/locale/C.utf8/LC_ADDRESS'
        maps = f'1000-2000 r--p 00000000 08:01 100 {locale}\n'
        observation = {'maps': maps, 'hashes': {locale: 'locale'}}
        with patch('run.runtime.mapped_runtime', return_value=observation):
            self.assertEqual(client.loaded_identity(), observation)
            library = '/usr/lib/libforeign.so.1'
            observation['maps'] += f'2000-3000 r--p 00000000 08:01 101 {library}\n'
            observation['hashes'][library] = 'foreign'
            with self.assertRaisesRegex(Fatal, 'unfrozen or changed file: ' + library):
                client.loaded_identity()

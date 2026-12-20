"""Offline regression coverage for the CI image download step."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

script = (Path(__file__).parents[1] / 'scripts/ci-toolchain/kde.sh').read_text()
namespace = {}
exec(script.split("<<'PY'\n")[1].split("records =")[0], namespace)


class Downloads(unittest.TestCase):
    def attempt(self, failures, mismatch=False):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b'archive'
        response.geturl.return_value = 'https://redirect/archive'
        digest = hashlib.sha256(b'archive').hexdigest()
        with patch('urllib.request.urlopen', side_effect=[*failures, response]) as fetch, \
                patch.object(Path, 'write_bytes') as write:
            download = namespace['download']
            if mismatch or len(failures) == 2:
                with self.assertRaisesRegex(SystemExit, 'checksum' if mismatch else 'failed'):
                    download('file', '' if mismatch else digest)
                write.assert_not_called()
            else:
                self.assertEqual(download('file', digest), digest + '  https://redirect/archive')
                write.assert_called_once_with(b'archive')
            self.assertEqual(fetch.call_count, min(2, len(failures) + 1))
            for call, host in zip(fetch.call_args_list, ('download.kde.org', 'mirror.easyname.at/kde')):
                request = call.args[0]
                self.assertEqual(request.full_url, f'https://{host}/Attic/frameworks/6.10/file')
                self.assertEqual(request.get_header('User-agent'), 'QMarkdown-CI/1.0')

    def test_download(self):
        self.attempt([])

    def test_forbidden(self):
        with HTTPError('url', 403, 'Forbidden', {}, None) as error:
            self.attempt([error])

    def test_network(self):
        self.attempt([URLError('offline')])

    def test_exhaustion(self):
        self.attempt([TimeoutError(), URLError('offline')])

    def test_mismatch(self):
        self.attempt([], mismatch=True)


if __name__ == '__main__':
    unittest.main()

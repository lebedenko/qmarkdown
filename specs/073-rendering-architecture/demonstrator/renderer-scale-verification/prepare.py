#!/usr/bin/env python3
"""Rebuild retained renderer sources without historical build-tree dependencies."""
import argparse
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

from common import DEMO, FEATURE, ROOT, load, module, save, sha

QT_COMMIT = 'b6a75270d23f4213f256a78ae7e2a2b80ff333eb'
SKIA_COMMIT = '00227028b0c3cb3052432a456af2027a49e598b2'
MAX_SECONDS = 4 * 3600
MAX_BYTES = 20 * 1024**3


def allocated(directory):
    return directory.stat().st_blocks * 512 + sum(
        p.stat().st_blocks * 512 for p in directory.rglob('*') if not p.is_symlink())


class Preparation:
    def __init__(self, output):
        self.output = output
        output.mkdir(parents=True, exist_ok=True)
        self.started = time.monotonic()
        self.commands = []
        self.offset = len(list(output.glob('prepare-*.log')))
        previous = output / 'preparation-result.json'
        self.previous_seconds = load(previous)['seconds'] if previous.exists() else 0
        if previous.exists():
            previous.rename(output / f'preparation-result-before-{self.offset:03}.json')

    def check(self):
        if self.previous_seconds + time.monotonic() - self.started >= MAX_SECONDS:
            raise RuntimeError('four-hour preparation budget exhausted')
        if allocated(self.output) >= MAX_BYTES:
            raise RuntimeError('20 GiB preparation artifact budget exhausted')

    def run(self, args, cwd=None, env=None):
        self.check()
        index = self.offset + len(self.commands)
        row = dict(argv=list(map(str, args)), cwd=str(cwd or ROOT))
        self.commands.append(row)
        print('prepare', index, *row['argv'], flush=True)
        with (self.output / f'prepare-{index:03}.log').open('xb') as log:
            process = subprocess.Popen(row['argv'], cwd=cwd or ROOT, env=env,
                                       stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                while process.poll() is None:
                    self.check()
                    time.sleep(.5)
                row['exit'] = process.returncode
                if process.returncode:
                    raise RuntimeError(f'preparation command {index} failed ({process.returncode}); see {log.name}')
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait(timeout=10)

    def sources(self):
        stage = module('renderer_qt_stage', DEMO / 'stage.py')
        stage.COMMIT = QT_COMMIT
        prepared = self.output / 'prepared'
        if not prepared.exists():
            stage.stage(prepared)
        identity = load(prepared / 'demo-source.json')
        if identity['commit'] != QT_COMMIT or any(sha(prepared / p) != h for p, h in identity['files'].items()):
            raise ValueError('Qt preparation identity drift')
        checkout = self.output / 'skia'
        if not checkout.exists():
            self.run(['git', 'init', checkout])
            self.run(['git', 'remote', 'add', 'origin', 'https://skia.googlesource.com/skia.git'], checkout)
            self.run(['git', 'fetch', '--depth', '1', 'origin', SKIA_COMMIT], checkout)
            self.run(['git', 'checkout', '--detach', SKIA_COMMIT], checkout)
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=checkout, text=True).strip()
        if revision != SKIA_COMMIT:
            raise ValueError('wrong Skia revision')
        provenance = load(FEATURE / 'evidence/boundary-experiment/build.json')
        patch = DEMO / 'boundary-experiment/fragment-edges.patch'
        pin = load(DEMO / 'boundary-experiment/patch-pin.json')
        if sha(patch) != pin['sha256']:
            raise ValueError('retained patch identity drift')
        normalized = self.output / 'normalized-boundary.patch'
        # Repository whitespace cleanup removed space-only context lines.
        normalized.write_text('\n'.join(' ' if not line else line
                                       for line in patch.read_text().splitlines()) + '\n')
        expected = provenance['patchedSources']
        if any(sha(checkout / name) != digest for name, digest in expected.items()):
            self.run(['git', 'diff', '--exit-code', 'HEAD', '--'], checkout)
            self.run(['git', 'apply', '--check', normalized], checkout)
            self.run(['git', 'apply', normalized], checkout)
        changed = subprocess.check_output(['git', 'diff', '--name-only'], cwd=checkout, text=True).splitlines()
        if set(changed) != set(expected):
            raise ValueError('unexpected Skia modifications')
        for name, digest in expected.items():
            if sha(checkout / name) != digest:
                raise ValueError('patched Skia source hash mismatch: ' + name)
        for name, revision in provenance['inheritedBuild']['dependencies'].items():
            match = re.search(r'"third_party/externals/' + name + r'"\s*:\s*"([^"]+)"',
                              (checkout / 'DEPS').read_text())
            url, recorded = match[1].rsplit('@', 1)
            if recorded != revision:
                raise ValueError('external dependency revision drift: ' + name)
            target = checkout / 'third_party/externals' / name
            if not target.exists():
                self.run(['git', 'init', target])
                self.run(['git', 'remote', 'add', 'origin', url], target)
            if subprocess.check_output(['git', 'remote', 'get-url', 'origin'], cwd=target, text=True).strip() != url:
                raise ValueError('external repository origin drift')
            self.run(['git', 'fetch', '--depth', '1', 'origin', revision], target)
            self.run(['git', 'checkout', '--detach', revision], target)
        self.run([sys.executable, 'bin/fetch-gn'], checkout)
        self.run(['bin/gn', 'gen', 'out/comparison', '--args=' + provenance['inheritedBuild']['gn']], checkout)
        self.run(['ninja', '-C', 'out/comparison', '-j2', 'skia', 'skparagraph', 'skshaper', 'skunicode'], checkout)
        save(self.output / 'source-provenance.json', dict(qt=QT_COMMIT, skia=SKIA_COMMIT,
             patchedSources=expected, normalizedPatchSha256=sha(normalized),
             dependencies=provenance['inheritedBuild']['dependencies']))

    def sdk(self):
        venv = self.output / 'installer'
        self.run([sys.executable, '-m', 'venv', venv])
        self.run([venv / 'bin/pip', 'install', '--cache-dir', self.output / 'installer-cache',
                  'aqtinstall==3.3.0', 'py7zr==0.22.0'])
        self.run([venv / 'bin/aqt', 'install-qt', 'linux', 'desktop', '6.8.0',
                  'linux_gcc_64', '-O', self.output / 'Qt'], cwd=self.output)
        sdk = self.output / 'Qt/6.8.0/gcc_64'
        if subprocess.check_output([sdk / 'bin/qmake', '-query', 'QT_VERSION'], text=True).strip() != '6.8.0':
            raise ValueError('isolated SDK version mismatch')
        return sdk

    def adapters(self, sdk):
        checkout = self.output / 'skia'
        provenance = load(FEATURE / 'evidence/boundary-experiment/build.json')
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=checkout, text=True).strip()
        changed = subprocess.check_output(['git', 'diff', '--name-only'], cwd=checkout, text=True).splitlines()
        if revision != SKIA_COMMIT or set(changed) != set(provenance['patchedSources']):
            raise ValueError('resumed Skia source identity drift')
        if any(sha(checkout / name) != digest for name, digest in provenance['patchedSources'].items()):
            raise ValueError('resumed patched Skia source hash drift')
        for name, expected in provenance['inheritedBuild']['dependencies'].items():
            target = checkout / 'third_party/externals' / name
            if subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=target, text=True).strip() != expected:
                raise ValueError('resumed external dependency revision drift: ' + name)
            self.run(['git', 'diff', '--exit-code', 'HEAD', '--'], target)
        if subprocess.check_output([sdk / 'bin/qmake', '-query', 'QT_VERSION'], text=True).strip() != '6.8.0':
            raise ValueError('isolated SDK version mismatch')
        generator = module('renderer_contract_generator', DEMO / 'scale-contract/prepare.py')
        generator.generate(self.output / 'source')
        cmake = self.output / 'source/CMakeLists.txt'
        cmake.write_text(cmake.read_text().replace('sdl3=3.4.18', 'sdl3=3.4.20'))
        module('renderer_verification_instrument', Path(__file__).with_name('instrument.py')).generate(
            self.output / 'source', self.output / 'skia')
        data = load(DEMO / 'fixtures.json')
        data['fixtures'] += load(DEMO / 'boundary-experiment/minimal.json')['fixtures'][:2]
        data['fixtures'].sort(key=lambda row: row['id'] != 'document')
        if len(data['fixtures']) != 15 or len({f['id'] for f in data['fixtures']}) != 15:
            raise ValueError('fixture matrix drift')
        fonts = {name: sha(Path(name)) for name in data['fonts'].values()}
        save(self.output / 'fixtures.json', data)
        checks = []
        for role, version, prefix in [('minimum', '6.8.0', sdk), ('development', '6.12.0', Path('/usr'))]:
            demo = self.output / ('demo-' + role)
            self.run(['cmake', '-S', DEMO, '-B', demo, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
                      '-DPREPARED_STAGE=' + str(self.output / 'prepared'), '-DCMAKE_PREFIX_PATH=' + str(prefix)])
            self.run(['cmake', '--build', demo, '--target', 'QMarkdown', '-j2'])
            build = self.output / role
            self.run(['cmake', '-S', self.output / 'source', '-B', build, '-G', 'Ninja',
                      '-DCMAKE_BUILD_TYPE=Release', '-DSTUDY_QT=ON', '-DEXPECTED_QT=' + version,
                      '-DCMAKE_PREFIX_PATH=' + str(prefix), '-DPREPARED_STAGE=' + str(self.output / 'prepared'),
                      '-DPREPARED_LIBRARY=' + str(demo / 'prepared/src/QMarkdown/libQMarkdown.so')])
            self.run(['cmake', '--build', build, '-j2'])
        self.run(['cmake', '-S', self.output / 'source', '-B', self.output / 'skia-adapter',
                  '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release', '-DSKIA=' + str(self.output / 'skia')])
        self.run(['cmake', '--build', self.output / 'skia-adapter', '-j2'])
        for role in ('minimum', 'development', 'skia-adapter'):
            target = self.output / role / 'study-layout-check'
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
            result = subprocess.run([target, self.output / 'fixtures.json'], env=env,
                                    capture_output=True, timeout=120)
            (self.output / (role + '-layout.jsonl')).write_bytes(result.stdout)
            (self.output / (role + '-layout.stderr')).write_bytes(result.stderr)
            records = [__import__('json').loads(line) for line in result.stdout.splitlines()]
            rows = [r for r in records if r.get('stage') == 'study-check']
            expected_sources = {f['id']: next((b['text'] for b in f['blocks'] if b.get('text')), '')
                                for f in data['fixtures']}
            failed_inputs = [r['fixture'] for r in records if r.get('stage') == 'offline-input-check' and not r['passed']]
            passed = not (result.returncode or len(rows) != 15 or any(
                    not r['inverse'] or not r.get('contained', True) or
                    r['forward'] != expected_sources.get(r['checkpoint']) or r['reverse'] != r['forward'] for r in rows))
            checks.append(dict(role=role, fixtures=len(rows), passed=passed,
                               exit=result.returncode, failedInputFixtures=failed_inputs))
        save(self.output / 'offline-checks.json', dict(checks=checks, fonts=fonts))
        if any(not r['passed'] for r in checks):
            raise ValueError('offline preflight failed: ' + ', '.join(
                r['role'] + ' ' + str(r['failedInputFixtures']) for r in checks if not r['passed']))

    def execute(self, adapters_only=False):
        result = dict(complete=False, graphicalLaunches=0)
        try:
            if adapters_only:
                sdk = self.output / 'Qt/6.8.0/gcc_64'
                source = self.output / 'source'
                if source.exists():
                    source.rename(self.output / f'source-before-{self.offset:03}')
                fixtures = self.output / 'fixtures.json'
                if fixtures.exists():
                    fixtures.rename(self.output / f'fixtures-before-{self.offset:03}.json')
                checks = self.output / 'offline-checks.json'
                if checks.exists():
                    checks.rename(self.output / f'offline-checks-before-{self.offset:03}.json')
                for path in self.output.glob('*-layout.*'):
                    path.rename(path.with_name(f'before-{self.offset:03}-' + path.name))
            else:
                self.sources()
                sdk = self.sdk()
            self.adapters(sdk)
            self.check()
            result['complete'] = True
        except BaseException as exc:
            result['blocker'] = str(exc)
            raise
        finally:
            result.update(seconds=self.previous_seconds + time.monotonic() - self.started, allocatedBytes=allocated(self.output),
                          commands=self.commands)
            save(self.output / 'preparation-result.json', result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--adapters-only', action='store_true')
    args = parser.parse_args()
    Preparation(args.output.resolve()).execute(args.adapters_only)

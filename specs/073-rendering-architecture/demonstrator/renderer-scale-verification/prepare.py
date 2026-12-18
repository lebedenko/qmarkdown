#!/usr/bin/env python3
"""Rebuild retained renderer sources without historical build-tree dependencies."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

import caret
from common import DEMO, FEATURE, HERE, ROOT, load, module, save, sha

QT_COMMIT = 'b6a75270d23f4213f256a78ae7e2a2b80ff333eb'
SKIA_COMMIT = '00227028b0c3cb3052432a456af2027a49e598b2'
CARET_PATCH_SHA = '86eb75fbda77438619357c80673aef9cb69cff99ba4cd3d7b7a1219d888db226'
CARET_SOURCE_SHA = '5103120c0025987678ed108c4bebfdbfb9aa157ef7c3b514b60c177188d172e8'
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

    def caret_stage(self):
        stage = module('renderer_qt_stage', DEMO / 'stage.py')
        stage.COMMIT = QT_COMMIT
        prepared = self.output / f'prepared-caret-{self.offset:03}'
        stage.stage(prepared)
        receipt = prepared / 'demo-source.json'
        identity = load(receipt)
        if identity['commit'] != QT_COMMIT or identity['patchSha256'] != sha(DEMO / 'prepared-cursor.patch'):
            raise ValueError('Qt preparation identity drift')
        if any(sha(prepared / p) != h for p, h in identity['files'].items()):
            raise ValueError('Qt preparation source drift')
        patch = HERE / 'caret-geometry.patch'
        if sha(patch) != CARET_PATCH_SHA:
            raise ValueError('caret patch identity drift')
        self.run(['git', 'apply', '--check', patch], prepared)
        self.run(['git', 'apply', patch], prepared)
        source = 'src/QMarkdown/private/formattedtext.cpp'
        if sha(prepared / source) != CARET_SOURCE_SHA:
            raise ValueError('caret staged-source identity drift')
        identity['caretPatchSha256'] = CARET_PATCH_SHA
        identity['files'][source] = CARET_SOURCE_SHA
        receipt.write_text(json.dumps(identity, indent=2) + '\n')
        return prepared

    def check_adapter(self, role, kind, manifest, prefix=None):
        self.check()
        target = self.output / role / 'study-layout-check'
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
        if prefix:
            plugins = prefix / 'plugins'
            if not plugins.is_dir():
                plugins = prefix / 'lib/qt6/plugins'
            env.update(LD_DEBUG='libs', LD_LIBRARY_PATH=str(prefix / 'lib'), QT_PLUGIN_PATH=str(plugins),
                       QT_QPA_PLATFORM_PLUGIN_PATH=str(plugins / 'platforms'))
        result = subprocess.run([target, manifest], env=env, capture_output=True, timeout=120)
        stem = self.output / f'{role}-{kind}'
        stem.with_suffix('.jsonl').write_bytes(result.stdout)
        stem.with_suffix('.stderr').write_bytes(result.stderr)
        runtime = {}
        if prefix:
            initialized = [Path(p) for p in re.findall(r'calling init: (/[^\n]+)', result.stderr.decode())]
            libraries = sorted({p.resolve() for p in initialized if p.name.startswith('libQt6')})
            platform = {p.resolve() for p in initialized if p.name == 'libqoffscreen.so'}
            expected_version = '6.8.0' if role == 'minimum' else '6.12.0'
            if (not libraries or any(not p.is_relative_to(prefix / 'lib') for p in libraries)
                    or prefix / 'lib' / f'libQt6Core.so.{expected_version}' not in libraries
                    or platform != {(plugins / 'platforms/libqoffscreen.so').resolve()}):
                raise ValueError(f'{role} checker did not load isolated Qt {expected_version} and offscreen plugin')
            runtime = dict(version=expected_version, libraries=list(map(str, libraries)),
                           platform=str(next(iter(platform))))
        records = [json.loads(line) for line in result.stdout.splitlines()]
        return result.returncode, records, dict(checkerSha256=sha(target), **runtime)

    def adapters(self, sdk, development):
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
        self.build_adapters(self.caret_stage(), sdk, development, checkout)

    def build_adapters(self, prepared, sdk, development, checkout, *, qt_only=False, instrument_qt=None):
        generator = module('renderer_contract_generator', DEMO / 'scale-contract/prepare.py')
        generator.generate(self.output / 'source')
        cmake = self.output / 'source/CMakeLists.txt'
        cmake.write_text(cmake.read_text().replace('sdl3=3.4.18', 'sdl3=3.4.20'))
        module('renderer_verification_instrument', Path(__file__).with_name('instrument.py')).generate(
            self.output / 'source', checkout)
        if instrument_qt:
            instrument_qt(self.output / 'source/qt.cpp')
        data = load(DEMO / 'fixtures.json')
        data['fixtures'] += load(DEMO / 'boundary-experiment/minimal.json')['fixtures'][:2]
        data['fixtures'].sort(key=lambda row: row['id'] != 'document')
        if len(data['fixtures']) != 15 or len({f['id'] for f in data['fixtures']}) != 15:
            raise ValueError('fixture matrix drift')
        fonts = {name: sha(Path(name)) for name in data['fonts'].values()}
        save(self.output / 'fixtures.json', data)
        diagnostic_manifest = caret.manifest(data)
        save(self.output / 'caret-fixtures.json', diagnostic_manifest)
        prefixes = {'minimum': sdk, 'development': development}
        for role, version in [('minimum', '6.8.0'), ('development', '6.12.0')]:
            prefix = prefixes[role]
            env = dict(os.environ, LD_LIBRARY_PATH=str(prefix / 'lib'))
            demo = self.output / ('demo-' + role)
            self.run(['cmake', '--fresh', '-S', DEMO, '-B', demo, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
                      '-DPREPARED_STAGE=' + str(prepared), '-DCMAKE_PREFIX_PATH=' + str(prefix)], env=env)
            self.run(['cmake', '--build', demo, '--target', 'QMarkdown', '-j2'], env=env)
            build = self.output / role
            self.run(['cmake', '--fresh', '-S', self.output / 'source', '-B', build, '-G', 'Ninja',
                      '-DCMAKE_BUILD_TYPE=Release', '-DSTUDY_QT=ON', '-DEXPECTED_QT=' + version,
                      '-DCMAKE_PREFIX_PATH=' + str(prefix), '-DPREPARED_STAGE=' + str(prepared),
                      '-DPREPARED_LIBRARY=' + str(demo / 'prepared/src/QMarkdown/libQMarkdown.so')], env=env)
            self.run(['cmake', '--build', build, '-j2'], env=env)
        roles = list(prefixes)
        if not qt_only:
            self.run(['cmake', '-S', self.output / 'source', '-B', self.output / 'skia-adapter',
                      '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release', '-DSKIA=' + str(self.output / 'skia')])
            self.run(['cmake', '--build', self.output / 'skia-adapter', '-j2'])
            roles.append('skia-adapter')
        diagnostics = []
        for role, prefix in prefixes.items():
            code, records, runtime = self.check_adapter(role, 'caret', self.output / 'caret-fixtures.json', prefix)
            results = caret.evaluate(diagnostic_manifest['fixtures'], records)
            diagnostics.append(dict(role=role, exit=code, runtime=runtime, fixtures=results,
                                    passed=code == 0 and all(r['passed'] for r in results)))
        save(self.output / 'caret-checks.json', diagnostics)

        checks = []
        expected_sources = {f['id']: next((b['text'] for b in f['blocks'] if b.get('text')), '')
                            for f in data['fixtures']}
        for role in roles:
            code, records, runtime = self.check_adapter(role, 'layout', self.output / 'fixtures.json',
                                                        prefixes.get(role))
            rows = [r for r in records if r.get('stage') == 'study-check']
            inputs = [r for r in records if r.get('stage') == 'offline-input-check']
            failed_inputs = [r['fixture'] for r in inputs if not r['passed']]
            layout_passed = (sorted(r['checkpoint'] for r in rows) == sorted(expected_sources)
                and all(r['inverse'] and r.get('contained', True) and
                        r['forward'] == expected_sources[r['checkpoint']] and r['reverse'] == r['forward']
                        for r in rows))
            inputs_passed = (role not in prefixes or
                             sorted(r['fixture'] for r in inputs) == sorted(expected_sources) and not failed_inputs)
            checks.append(dict(role=role, fixtures=len(rows), eventFixtures=len(inputs),
                               passed=code == 0 and layout_passed and inputs_passed, layoutPassed=layout_passed,
                               exit=code, failedInputFixtures=failed_inputs, runtime=runtime))
        save(self.output / 'offline-checks.json', dict(checks=checks, fonts=fonts))
        failures = [r['role'] + ' caret' for r in diagnostics if not r['passed']]
        failures += [r['role'] + ' layout/events ' + str(r['failedInputFixtures']) for r in checks if not r['passed']]
        if failures:
            raise ValueError('offline preflight failed: ' + ', '.join(failures))

    def execute(self, development, adapters_only=False):
        result = dict(complete=False, graphicalLaunches=0)
        try:
            if adapters_only:
                sdk = self.output / 'Qt/6.8.0/gcc_64'
                source = self.output / 'source'
                if source.exists():
                    source.rename(self.output / f'source-before-{self.offset:03}')
                for name in ('fixtures.json', 'offline-checks.json', 'caret-fixtures.json', 'caret-checks.json',
                             '*-layout.*', '*-caret.*'):
                    for path in self.output.glob(name):
                        if not path.name.startswith('before-'):
                            path.rename(path.with_name(f'before-{self.offset:03}-' + path.name))
            else:
                self.sources()
                sdk = self.sdk()
            self.adapters(sdk, development)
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
    parser.add_argument('--development-qt-prefix', type=Path, required=True)
    args = parser.parse_args()
    Preparation(args.output.resolve()).execute(args.development_qt_prefix.resolve(), args.adapters_only)

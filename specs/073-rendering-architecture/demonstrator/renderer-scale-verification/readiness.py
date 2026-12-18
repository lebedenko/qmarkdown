"""Zero-launch provenance checks for the frozen Wayland cohort."""
import os
from pathlib import Path
import re
import subprocess

import caret
from common import DEMO, load, sha
from prepare import CARET_PATCH_SHA, CARET_SOURCE_SHA, QT_COMMIT

QT_ROLES = {'minimum': '6.8.0', 'development': '6.12.0'}
CARET_SOURCE = 'src/QMarkdown/private/formattedtext.cpp'


def cache(build):
    return dict(re.findall(r'^([^#/:\n][^:\n]*):[^=\n]+=(.*)$',
                           (build / 'CMakeCache.txt').read_text(), re.MULTILINE))


def build_inputs(build):
    stages, prefixes = set(), {}
    for role, version in QT_ROLES.items():
        client_dir, demo_dir = build / role, build / ('demo-' + role)
        client, demo = cache(client_dir), cache(demo_dir)
        client_stage = Path(client['PREPARED_STAGE']).resolve(strict=True)
        demo_stage = Path(demo['PREPARED_STAGE']).resolve(strict=True)
        if client_stage != demo_stage:
            raise ValueError(f'{role}: mismatched staged sources')
        stages.add(client_stage)
        prefix = Path(client['CMAKE_PREFIX_PATH']).resolve(strict=True)
        if (Path(demo['CMAKE_PREFIX_PATH']).resolve(strict=True) != prefix
                or client['EXPECTED_QT'] != version
                or Path(client['PREPARED_LIBRARY']).resolve(strict=True) !=
                (demo_dir / 'prepared/src/QMarkdown/libQMarkdown.so').resolve(strict=True)):
            raise ValueError(f'{role}: mismatched Qt build inputs')
        prefixes[role] = prefix
    if len(stages) != 1:
        raise ValueError('Qt builds used mismatched staged sources')
    stage, = stages
    receipt = load(stage / 'demo-source.json')
    files = receipt['files']
    if (receipt['commit'] != QT_COMMIT or receipt['caretPatchSha256'] != CARET_PATCH_SHA
            or receipt['patchSha256'] != sha(DEMO / 'prepared-cursor.patch')
            or files.get(CARET_SOURCE) != CARET_SOURCE_SHA
            or any(sha(stage / name) != digest for name, digest in files.items())):
        raise ValueError('patched Qt stage identity drift')
    return stage, prefixes


def receipt(build, name):
    path = build / name
    if not path.is_file():
        raise ValueError(f'missing preparation receipt: {name}')
    return load(path)


def checked_rows(rows, roles, name):
    if sorted(r['role'] for r in rows) != sorted(roles):
        raise ValueError(f'{name}: missing or duplicate roles')
    for row in rows:
        if row.get('passed') is not True or row.get('exit') != 0:
            raise ValueError(f"{name}: {row['role']} failed")


def verify_receipts(build, *, qt_only=False):
    preparation = receipt(build, 'preparation-result.json')
    strict = receipt(build, 'caret-checks.json')
    offline = receipt(build, 'offline-checks.json')
    if preparation.get('complete') is not True:
        raise ValueError('preparation incomplete')
    checked_rows(strict, QT_ROLES, 'strict caret receipt')
    checked_rows(offline['checks'], QT_ROLES if qt_only else (*QT_ROLES, 'skia-adapter'), 'full-matrix receipt')
    matrix = load(build / 'fixtures.json')
    expected_caret = caret.manifest(matrix)
    if load(build / 'caret-fixtures.json') != expected_caret:
        raise ValueError('strict caret fixture manifest drift')
    for row in strict:
        if (sorted(r['fixture'] for r in row['fixtures']) != sorted(f['id'] for f in expected_caret['fixtures'])
                or any(r.get('passed') is not True or not r.get('checks') or
                       any(v is not True for v in r['checks'].values()) for r in row['fixtures'])):
            raise ValueError(f"strict caret fixture gates incomplete: {row['role']}")
    if len({f['id'] for f in matrix['fixtures']}) != 15:
        raise ValueError('full-matrix fixture manifest drift')
    for row in offline['checks']:
        if (row['fixtures'] != 15 or row['layoutPassed'] is not True or row['failedInputFixtures']
                or row['eventFixtures'] != (15 if row['role'] in QT_ROLES else 0)):
            raise ValueError(f"full-matrix gates incomplete: {row['role']}")
    for row in [*strict, *offline['checks']]:
        if row['runtime']['checkerSha256'] != sha(build / row['role'] / 'study-layout-check'):
            raise ValueError(f"checker identity drift: {row['role']}")
    fonts = offline['fonts']
    if set(fonts) != set(matrix['fonts'].values()) or any(sha(Path(p)) != h for p, h in fonts.items()):
        raise ValueError('offline font identity drift')
    return fonts


def plugin_dir(prefix):
    return prefix / ('plugins' if (prefix / 'plugins').is_dir() else 'lib/qt6/plugins')


def qt_environment(env, prefix):
    plugins = plugin_dir(prefix)
    return dict(env, LD_LIBRARY_PATH=str(prefix / 'lib'), QT_PLUGIN_PATH=str(plugins),
                QT_QPA_PLATFORM_PLUGIN_PATH=str(plugins / 'platforms'))


def wayland_plugins(prefix):
    return sorted((plugin_dir(prefix) / 'platforms').glob('libqwayland*.so'))


def verify_qt_paths(paths, prefix, version, require_platform=False):
    paths = {Path(p).resolve() for p in paths}
    libraries = {p for p in paths if p.name.startswith('libQt6')}
    expected_core = prefix / 'lib' / f'libQt6Core.so.{version}'
    if (expected_core not in libraries
            or any(not p.is_relative_to(prefix / 'lib') or not p.name.endswith('.' + version)
                   for p in libraries)):
        raise ValueError(f'Qt {version} library resolution escaped {prefix}: {sorted(map(str, libraries))}')
    plugins = {p for p in paths if p.name.startswith('libqwayland')}
    expected = {p.resolve() for p in wayland_plugins(prefix) if p.resolve().is_relative_to(plugin_dir(prefix))}
    if (require_platform and not plugins) or not plugins <= expected:
        raise ValueError(f'Qt {version} Wayland platform plugin escaped {prefix} or was absent: {plugins}')


def qt_dependencies(build, prefixes):
    checks = {}
    for role, prefix in prefixes.items():
        plugins = wayland_plugins(prefix)
        if not plugins:
            raise ValueError(f'{role}: Wayland platform plugin absent')
        checks[role] = {}
        for path in [build / role / 'qt-compare', *plugins]:
            if not path.is_file() or (path in plugins and not path.resolve().is_relative_to(plugin_dir(prefix))):
                raise ValueError(f'{role}: missing or foreign Wayland input: {path}')
            result = subprocess.check_output(['ldd', str(path)], env=qt_environment(os.environ, prefix),
                                             text=True, timeout=20)
            if 'not found' in result:
                raise ValueError(f'{path}: unresolved shared libraries\n{result}')
            linked = re.findall(r'(?:=>\s+|^\s*)(/\S+)', result, re.MULTILINE)
            verify_qt_paths(linked, prefix, QT_ROLES[role])
            checks[role][str(path)] = sorted(set(linked))
    return checks

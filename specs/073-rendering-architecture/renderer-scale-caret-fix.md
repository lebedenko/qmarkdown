# Qt caret geometry correction

The user approved implementation of the attached Feature 073 plan on
2026-12-01. Its scope covers the standalone Qt demonstrator, the four offscreen
caret diagnostics and the existing fifteen-fixture preflight. The Wayland freeze
and 50-attempt run are separate work. See the
[baseline diagnosis](renderer-scale-caret-diagnostics.md) for the original traces
and the [verification protocol](renderer-scale-verification-protocol.md) for the
approved fixture scope.

For consecutive cursor stops in a split ligature, the staged Qt code compares
the raw font, glyph index, glyph position and direction. When the next stop's
leading edge lies inside the current shaped span, it becomes the current cell's
trailing edge. The final cell retains Qt's outer trailing edge. At a shared
visual coordinate, the sort gives a zero-width object placeholder priority over
the text starting there. The existing width-reservation pass shifts the text
paint and hit geometry together.

## Reproduction

Use the retained Qt 6.8.0 SDK and patched Skia build. Extract the two cached
Arch packages into the ignored preparation tree. Run from the repository root.

```sh
h=specs/073-rendering-architecture/demonstrator/renderer-scale-verification
b="$PWD/build-ci/073-renderer-scale"
mkdir -p "$b/qt-6.12.0"
for pkg in base-6.12.0-5 declarative-6.12.0-4; do
    bsdtar -xf "/var/cache/pacman/pkg/qt6-$pkg-x86_64.pkg.tar.zst" -C "$b/qt-6.12.0" usr || exit
done
python3 -m unittest discover -s "$h" -p 'test_*.py'
python3 "$h/prepare.py" "$b" --adapters-only --development-qt-prefix "$b/qt-6.12.0/usr"
task check
git diff --check
```

Before rebuilding, the retained unpatched checkers ran the separate four-fixture
manifest with `QT_QPA_PLATFORM=offscreen`, `LD_DEBUG=libs`,
`LD_LIBRARY_PATH=<prefix>/lib`, `QT_PLUGIN_PATH=<plugins>` and
`QT_QPA_PLATFORM_PLUGIN_PATH=<plugins>/platforms`. The minimum SDK uses
`<prefix>/plugins` and the extracted development SDK uses
`<prefix>/lib/qt6/plugins`. The replay below applies the same strict oracle as
preparation to the retained dispatched results.

```sh
PYTHONPATH="$h" python3 - "$b/caret-baseline" <<'PY'
import json
import sys
from pathlib import Path
from caret import evaluate

directory = Path(sys.argv[1])
fixtures = json.loads((directory / 'fixtures.json').read_text())['fixtures']
for role in ('minimum', 'development'):
    records = [json.loads(line) for line in (directory / f'{role}.jsonl').read_text().splitlines()]
    results = evaluate(fixtures, records)
    assert [r['passed'] for r in results] == [False, True, False, True]
    print(role, results)
PY
```

## Source and build identities

| Input | Revision or SHA-256 |
| --- | --- |
| Pinned Qt demonstrator source | `b6a75270d23f4213f256a78ae7e2a2b80ff333eb` |
| Existing preparation patch | `7fa7c94c8b9f3ba5716087ba68d494ceb44a924d2e77f5f5a60905959036d666` |
| Feature 073 caret patch | `86eb75fbda77438619357c80673aef9cb69cff99ba4cd3d7b7a1219d888db226` |
| Patched `formattedtext.cpp` | `5103120c0025987678ed108c4bebfdbfb9aa157ef7c3b514b60c177188d172e8` |
| Arch Qt base 6.12.0-5 | `2b0415667846cb8aacd821bd43c1862f38b7409cbe3b7f85c25913bcf26bca62` |
| Arch Qt declarative 6.12.0-4 | `e1f3b5bf303ea21e0186b00cf5ab24a9bd3c1f614e2af806b0e4f3f2f8b2fc26` |
| Retained Skia revision | `00227028b0c3cb3052432a456af2027a49e598b2` |

## Verification

On both baseline builds, the strict oracle rejected `fl` because its terminal
press returned 1 and both drags selected only `f`. It rejected `ש X` because the
adjacent RTL edge press returned 2. Both controls passed. The dynamic loader
confirmed the matching isolated libraries and offscreen plugin on both runs.

The patched runs passed on all three adapters. Both Qt checkers loaded their
Qt libraries and `libqoffscreen.so` from their isolated prefixes. The host
base and declarative packages stayed at 6.12.1-1. The regenerated full
fixture manifest was byte-identical to the baseline
(`aa4384ec7e368dc18512a7af67dfaa0eb279cf491c1efde9f6b9a22e3b5ebcbd`).

| Adapter | Strict caret fixtures | Layout fixtures | Dispatched event fixtures |
| --- | ---: | ---: | ---: |
| Qt 6.8.0 | 4/4 | 15/15 | 15/15 |
| Qt 6.12.0 | 4/4 | 15/15 | 15/15 |
| Skia with SDL 3.4.20 | — | 15/15 | — |

On both Qt builds the two `fl` cells meet at x = 6.921875. The terminal
press returns UTF-16 offset 2, and both drags select `fl`. The RTL object
keeps its width of 48 and its inside-edge presses return offsets 2 and 3.
The adjacent RTL space starts at x = 48 and its right-edge press returns
offset 1. Both controls pass with exact terminal presses and full-source
drags.

| Built binary | SHA-256 |
| --- | --- |
| Qt 6.8.0 checker | `765c941bd969433cc72db73fc02a949cc77e6c8141280ff5660663818f48b71c` |
| Qt 6.8.0 staged QMarkdown | `9b77e8ddd6d7f758e599113ca1da8136bcbea98b3257129a5e67688210343332` |
| Qt 6.12.0 checker | `f51506de351828a7758bdcec172702aab60dc5223afffff699df55592199eac7` |
| Qt 6.12.0 staged QMarkdown | `ca2b450b377aa96f29b4fb3dac4e4998c424c6bc5c4e78ad71e6ef42e36610fc` |
| Skia checker | `0240eda8e37f5e139ff44c27277a99c6a21c7adb04c418d22fa73a7d4831729c` |

Preparation exited 0 and recorded `complete: true` with zero graphical
launches. The final strict oracle was also replayed against both retained
baseline traces and both patched traces. All 27 focused tests, `task check`
(94 Python tooling tests, documentation and storage checks), and
`git diff --check` passed. Offline preflight has no remaining blocker.
The Wayland freeze and 50-attempt cohort are pending.

Ignored `build-ci/073-renderer-scale/` holds about 2.5 GiB of retained data,
including the 132 KiB baseline trace directory `caret-baseline/`. The patched
Qt source receipt is in `prepared-caret-072/demo-source.json`. The
`caret-checks.json` and `offline-checks.json` receipts record loaded library
and plugin paths, checker hashes and fixture results.

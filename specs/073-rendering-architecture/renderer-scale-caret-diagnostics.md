# Offscreen caret follow-up

Verified on 2026-12-01 with the retained Qt 6.8.0 and 6.12.0 adapters and their
DejaVu Sans test font at 22 layout units. The coordinator changes and diagnostic
scope were [approved for this follow-up](renderer-scale-verification-protocol.md#approved-offscreen-follow-up).

## Terminal ligature

Both Qt builds produced the same geometry. The `f` cell for UTF-16 range
[0, 1) spans local x = 0 to 13.84375. The `l` cell for [1, 2) spans
6.921875 to 13.84375. The Qt leading/trailing coordinates in the trace have
the same shared right edge. The probe just inside that edge is at local
(13.83375, 13), or window (37.83375, 37). Direct `cursorAt` and the dispatched
press both return offset 1 there. The nearest-edge scan keeps the first cell
on an equal distance, so the first cell's trailing edge wins.

The coincident-edge oracle permits [1, 2] for the generic hit comparison.
The terminal visual edge must resolve to offset 2 for endpoint selection.
The starting probe at window (24.01, 37) returns 0. Forward and reverse drags
between those points both return `f`, with actual range [0, 1) and expected
range [0, 2) containing `fl`. The `f l` control has non-overlapping cells.
Its terminal probe at (44.818125, 37) returns offset 3 as expected, and both
drags return `f l` from [0, 3).

## Inline object beside RTL text

In `ש X`, the RTL space occupies [1, 2) and has a local x range from 0 to
6.984375. The rectangle used for the object `X` at [2, 3) spans 0 to 48
and covers that entire cell at the probe height. The space's right edge
should give offset 1. It is inside the object's left half, where painted
object hit testing takes precedence and returns the object's start, offset 2.
The two visual edges are distinct, so the space's expected offset has
no coincident alternative.

| Qt | Local height of both cells | Window probe at the space's right edge | Expected / direct / dispatched |
| --- | ---: | --- | --- |
| 6.8.0 | 36.390625 | (30.974375, 42.1953125) | 1 / 2 / 2 |
| 6.12.0 | 36.40625 | (30.974375, 42.203125) | 1 / 2 / 2 |

At the same respective y coordinates, the object's inside-edge probes at
window x = 24.01 and 71.99 return offsets 2 and 3 as expected. The Hebrew
cell starts at local x = 54.984375. Its left-edge probe at window
x = 78.994375 also resolves to offset 1, so offset 1 is reachable on the
Hebrew cell even though the space's own edge is covered. Both full-source
drags return `ש X` from [0, 3).

The `a X b` control places the object from local x = 20.453125 to 68.453125
between disjoint text interiors. At the same Qt-specific y coordinates, its
object probes at window x = 44.463125 and 92.443125 return the expected offsets
2 and 3. Its rightmost probe at x = 113.380625 returns offset 5 and both drags
return `a X b` from [0, 5).

On each Qt version the direct and dispatched hits agree at all 26 diagnostic
points. The prepared adapter's press and move handlers map the pointer into
paragraph coordinates and use the same `cursorAt` routine. The evidence
places the ligature failure in cursor-edge selection and the RTL failure in
overlapping layout geometry with painted-object precedence. Event dispatch
did not introduce either observed difference.

## Correction proposed at the time of diagnosis

Derive ligature caret edges from the shaped cluster's internal caret stops
and preserve the logical terminal stop when resolving the outer edge.
Verify the exact terminal offset and both drag directions in the standalone
harness. For the RTL object case, resolve the relative visual order of the
placeholder and adjacent RTL cell before expanding the placeholder to its
recorded width. Use the resulting geometry for the painted object and hit
regions together. Confirm that the object interior maps to its source
boundaries and the adjacent text retains a reachable caret edge of its own.
Retain the existing 0.0001 coincident-edge tolerance and exact full-source
expectations. Both failures blocked preflight at the time of diagnosis. See the
[approved correction and offline results](renderer-scale-caret-fix.md).

## Verification and reproduction

Run from the repository root. The diagnostic manifest inherits the existing
fonts, text size and viewport and replaces its fixture list in ignored storage.
The source fixtures are [the ligature pair](demonstrator/renderer-scale-verification/caret-fixtures/ligature.json)
and [the object pair](demonstrator/renderer-scale-verification/caret-fixtures/rtl-object.json).

```sh
h=specs/073-rendering-architecture/demonstrator/renderer-scale-verification
b=build-ci/073-renderer-scale
d=$b/caret-follow-up
python3 -m unittest discover -s "$h" -p 'test_*.py'
mkdir -p "$d"
python3 - "$h" "$b" "$d" <<'PY'
import json
import sys
from pathlib import Path

harness, build, output = map(Path, sys.argv[1:])
manifest = json.loads((build / 'fixtures.json').read_text())
manifest['fixtures'] = [
    fixture for path in sorted((harness / 'caret-fixtures').glob('*.json'))
    for fixture in json.loads(path.read_text())
]
(output / 'fixtures.json').write_text(json.dumps(manifest))
PY
for role in minimum development skia-adapter; do
    QT_QPA_PLATFORM=offscreen "$b/$role/study-layout-check" "$b/fixtures.json" \
        > "$d/$role-layout.jsonl" 2> "$d/$role-layout.stderr"
    echo "$role layout exit $?"
done
for role in minimum development; do
    QT_QPA_PLATFORM=offscreen "$b/$role/study-layout-check" "$d/fixtures.json" \
        > "$d/$role-caret.jsonl" 2> "$d/$role-caret.stderr"
    echo "$role caret exit $?"
done
task check
git diff --check
```

- All 24 focused harness tests passed. The new checkpoint-level regressions
  initially failed against the old gates. They cover missing and matching
  comparisons, observed mismatches, absent and conflicting output evidence,
  surface replacement, duplicate creation, destruction, native identity
  changes, and independent checkpoint results.
- The 15 approved fixtures passed layout/source checks on each of Qt 6.8.0,
  Qt 6.12.0 and Skia. On each Qt, 13 of 15 event fixtures passed, including all
  808 document observations. The original `ligatures` and `bidi-objects`
  failures recurred and both Qt processes exited 4. The Skia layout checker
  exited 0.
- In each four-fixture diagnostic run, `f l` and `a X b` passed, and `fl`
  and `ש X` reproduced the failures above. Both processes exited 4.
- `task check` passed, including all 94 repository Python tooling tests,
  documentation links and storage checks. `git diff --check` passed.
- No graphical attempts were reserved or launched. The complete offline
  preflight must pass before freezing the 50-attempt Wayland cohort.
- Raw follow-up traces are in ignored `build-ci/073-renderer-scale/caret-follow-up/`
  (about 656 KiB). The retained preparation tree occupies about 2.3 GiB.

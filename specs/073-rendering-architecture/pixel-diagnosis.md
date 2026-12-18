# Feature 073 — Offline pixel diagnosis

On 2026-12-18 the owner approved the requirements, design and tasks for this
offline investigation. Compare equivalent document checkpoints from the
[December rerun](renderer-scale-verification-results.md), classify every
changed pixel by block and path, check identity and resource evidence, and
use Skia as an independent control. Test the comparator and recommend one
bounded experiment. Exact decoded RGBA equality remains mandatory. This
approval excludes launches, renderer or dependency changes, shutdown work
and backend selection.

## Results

There are **three distinguishable patterns**. Curve shares the 100% raster
failure with Distance. Only Distance shows native differences. One fresh
Curve capture also contains a selection-like region.

Changed pixels against the same configuration's fresh **post-input** image
are shown in visit order. Zero means exact. A dash means no completed point.
N denotes native, R raster fallback. Classification applies to nonzero cells.

| Attempt | Qt / renderer / API | 200% | 150% | 125% | 100% | 125% | 150% | 200% | Path |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 40 | 6.8 Distance GL | 105 | 18 | 25 | 7060 | 25 | 18 | 105 | N, plus R at 100% |
| 41 | 6.8 Distance Vulkan | 1071 | 618 | 509 | 8264 | 509 | 618 | 1071 | N, plus R at 100% |
| 42 | 6.8 Curve GL | 0 | 0 | 0 | 7042 | 0 | 0 | 0 | R |
| 43 | 6.8 Curve Vulkan | 0 | — | — | — | — | — | — | incomplete |
| 44 | 6.12 Distance GL | 78 | 40 | 13 | 7055 | 13 | 40 | 78 | N, plus R at 100% |
| 45 | 6.12 Distance Vulkan | 639 | 542 | 384 | 8270 | — | — | — | N, plus R at 100% |
| 46 | 6.12 Curve GL | 0 | 0 | 0 | 7042 | 0 | 0 | 0 | R |
| 47 | 6.12 Curve Vulkan | 0 | 0 | 0 | 8014 | 0 | 0 | 0 | R |
| 48 | Skia GL | 0 | 0 | 0 | 0 | 0 | 0 | 0 | exact |
| 49 | Skia Vulkan | 0 | 0 | 0 | 0 | 0 | 0 | 0 | exact |

Of 101 completed checkpoints, 100 matched across input. All 24 repeat
pairs matched the first persistent visit. Fresh comparisons failed 28/61
after input and 30/61 before input. The only additional failures were both
125% visits in 42 against fresh 12. Skia passed all 22 input, 14 pre,
14 post and six repeat pairs within its respective APIs. This controls for
the comparison procedure, without requiring cross-engine pixel agreement.
The nine gaps include two abandoned image pairs without completed receipts.
Exercise coverage and original gate results remain unchanged.

## Evidence and hypotheses

- **Shared raster failure.** At 100%, zero-based blocks 1 (mixed inline),
  7 (long code) and 8 (bidirectional) contribute 2998, 2973 and 1071
  changed pixels on OpenGL and 3390, 3382 and 1242 on Vulkan respectively,
  across every available renderer and version. In 42 the three physical
  boxes are (24,74,701,129), (26,367,619,418) and (26,443,352,466).
  RGBA channel counts are 6166/7042/6166/0, peak absolute deltas
  198/199/198/0. In 47 these are 8014/8014/8014/0 and 198/198/198/0.
  The [adapter](demonstrator/qt.cpp) paints these blocks into QImages with
  a phase translation and scale, then uploads nearest-filtered textures.
  A scale-history effect on glyph rasterization or texture placement at
  unit scale is plausible. Fresh 00 and persistent 40 point 3 have matching
  geometry but mapping generations 1 and 4 and resource counters 11 and 29.
  Repainting across input preserves the discrepancy. There is no second
  100% visit or intermediate image to isolate paint from composition.
- **Distance native differences.** Blocks 0 and 3–6 use native text nodes.
  Even at the initial 200% visit, before any transition, both versions
  differ from fresh while observed Curve controls match. Above 100% peak
  RGB deltas reach 9/5/9 on GL and only 1/1/1 on Vulkan. Differences
  persist across input and recur exactly on return despite new uploads.
  This fits process-dependent distance-field sampling or rounding. A
  scale transition is unnecessary. Atlas placement and shader inputs were
  not recorded, so neither is established as the cause.
- **Fresh 12, 6.8 Curve OpenGL at 125%.** All 27934 changes fall in
  block 7 at (57,450,784,491). Counts are 27880/27910/78/0 and peaks
  99/69/16/0. For 23497 pixels RGB (156,186,239) becomes (239,239,239).
  The blue resembles the adapter's selection color #99bbee. There were
  already 73 raster paints before injected input and 76 afterward,
  versus 3 and 6 in 42's first pair. The [input routine](demonstrator/renderer-scale-verification/instrument.py)
  clears selections and invalidates raster blocks. A transient selection
  is plausible, but the trace cannot identify its origin. The post image
  matches both persistent visits exactly.

Every compared pair has matching study geometry, block bands and Ready
font hashes. Qt mapped the regular, bold, oblique and mono DejaVu files,
Skia also mapped Noto CJK and Color Emoji. Ready mappings cannot establish
per-glyph font choice. Across all 158 Qt captures the resource counter was
uploads plus five native nodes. It counts work, not unique texture or glyph
identities. No changes fell on rule 2, outside block bands or in alpha.

## Smallest proposed experiment

Subject to separate approval, isolate block 1 in the existing document
on Qt 6.8 Curve OpenGL, fresh 100% versus 200→150→125→100%.
Keep layout and input fixed. Record the pre-upload QImage hash, dimensions,
phase, target rectangle and selected range alongside each final capture.
If the image differs at equal phase, isolate glyph painting first. If it
matches, inspect texture placement and sampling first. Require exact final
pixels. This avoids conflating the native Distance effect or block 7
selection with the shared failure. No experiment was launched.

## Reproduction and verification

From the repository root with the harness's existing Pillow installation,
use a new ignored output directory. The tool pins the published manifest,
checks consumed evidence hashes and schedule, and uses only receipted
points. Missing listed files or changed inputs abort analysis.

```sh
d=specs/073-rendering-architecture/demonstrator/renderer-scale-verification
python3 -m unittest discover -s "$d"
python3 "$d/pixels.py" build-ci/073-renderer-wayland-rerun build-ci/073-pixel-report
task check
git diff --check
```

In `pixels.json`, look up left and right filenames in captures for geometry
digests, counters, font hashes and bands. Bands estimate full-width rows
from the 24-unit origin, recorded line bottoms, 12-unit rule and 18-unit
gaps scaled to the buffer. These are spatial classifications, not glyph
bounds. Boxes exclude right and bottom edges. Each failed pair has a white
on black binary mask, RGBA counts and maxima, and its most common color
transition. An empty changed-block list with zero outside pixels is exact
for equal sizes. Completion of the analysis does not imply a passing gate.

Verified on 2026-12-18. All 45 focused tests passed, including five
comparator tests for identity, RGB and alpha changes, missing files,
size mismatch and rule indexing. The offline run produced 247 comparisons,
59 masks and nine missing checkpoint entries (784 KiB in the ignored
report directory). Two analysis passes produced byte-identical JSON.
`task check` passed including 94 repository tests. `git diff --check` passed.

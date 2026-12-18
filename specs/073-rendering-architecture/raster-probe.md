# Feature 073 — Block 1 raster probe

On 2026-12-18 the owner approved the requirements, design and tasks in the
shared raster pixel isolation plan for offline preparation and testing only.
Instrument the generated Qt adapters, verify resource associations and exact
pixel analysis, test a two-launch supervisor with mocks and repeat the offline
fixture and historical controls. Graphical execution needs separate approval.

## Design and interpretation

The [probe](demonstrator/renderer-scale-verification/raster_probe.py) uses
the existing preparation and freeze helpers with explicit instrumentation
and schedule arguments. Their defaults and the 50-attempt runner retain
their original behavior. Only the generated document adapter in live mode
records zero-based block 1. The whole 800 × 600 document remains present.

Before texture creation the adapter saves tightly packed, top-to-bottom
RGBA8888 premultiplied rows without stride padding. SHA-256 covers those
bytes. The upload counter means creation of the Qt texture, as in the
original study. It cannot establish GPU transfer timing. Each paint records
its generation, counts, placement and paint selection. The readback receipt
identifies the current resource and selection. Retained means the same
upload as the preceding capture. Analysis requires ordered, unique receipts,
matching paint and scene generations, mapping, counters, payloads and
evidence hashes. Missing or inconsistent evidence makes diagnosis incomplete.

Compare fresh and persistent 100% pre-input and post-input pairs separately.
The raster PNGs preserve channel bytes for analysis. Interpret their color
values as premultiplied. The final block uses the union of both full-width
logical row bands rounded at 100%. Block boxes are crop-relative. Frame
boxes use window coordinates. Right and bottom edges are exclusive.
Nonzero differences produce binary masks. Each comparison reports changed
pixels, per-channel counts and peaks, and affected bounds. Full-frame
equality and shutdown remain separate gates.

| Raster | Final block | Investigation |
| --- | --- | --- |
| Different | Different | Painting, glyph rasterization and phase |
| Equal | Different | Texture placement, sampling and composition |
| Different | Equal | Intermediate differences hidden by composition |
| Equal | Equal | Failure did not reproduce |

Check geometry, layout digest, selection, phase and target differences
independently before attributing any change to glyph rasterization.

## Offline verification on 2026-12-18

Both retained SDKs built new adapters against the verified patched stage
at commit `b6a75270d23f4213f256a78ae7e2a2b80ff333eb`. Each passed 15/15
layout and event-input fixtures and 4/4 strict caret fixtures offscreen.
Recomputed identities matched the preparation receipt, including six font
hashes, source hashes, executable hashes and dependency resolution for both
clients and their Wayland plugins. Regeneration reproduced the Qt source.

| File | SHA-256 |
| --- | --- |
| minimum/qt-compare | `1a58f4bed02984bec03d49442ed92f69d609fba83141baccb70b12daf9981067` |
| development/qt-compare | `6236ad10f705137abf5919c3f2974572071db0eda63811158802124df5af8beb` |
| source/qt.cpp | `e5e82687081491efcd80bc23a97e7b6327b360fe2f910faa3fb71453e8a8f368` |
| validation.json | `b9c217934f09e84aa0a8118c12d5c59d702120776cb518e9e153a2ee70d82ed9` |
| Replay pixels.json | `ea49a33605c689fba613a021e761a73fb85f5fc1421d55faebc910c63d5cb6b9` |

All 50 focused tests passed, including a padded Qt image, synthetic
two-attempt analysis, stale and conflicting records, reservation limits,
interruption and restoration failures. The [historical replay](pixel-diagnosis.md)
matched byte for byte across 247 comparisons and nine missing checkpoints.
A temporary test combining historical traces with synthetic paint records
also recovered the 7,042 changed post-input frame pixels. This checks
trace compatibility only. No actual pre-upload comparison is available.
`task check` passed including 94 tests. `git diff --check` passed.

Ignored storage uses 41 MiB for `build-ci/073-raster-probe` and 784 KiB for
`build-ci/073-raster-replay`. Reproduce from the repository root with fresh
destinations. Existing evidence and builds are read-only inputs.

```sh
h=specs/073-rendering-architecture/demonstrator/renderer-scale-verification
python3 "$h/raster_probe.py" prepare build-ci/073-renderer-scale build-ci/073-raster-probe-new
python3 -m unittest discover -s "$h"
python3 "$h/pixels.py" build-ci/073-renderer-wayland-rerun build-ci/073-raster-replay-new
cmp build-ci/073-pixel-report/pixels.json build-ci/073-raster-replay-new/pixels.json
task check
git diff --check
```

## Pending separate authorization

No graphical attempt was reserved or launched. No output settings changed.
No observer ran. After separate authorization only, the ordinary desktop
user can run the following with DP-1 as the sole enabled output. If needed,
supply an independently authorized fresh runtime snapshot with
`--runtime-snapshot`. The runner freezes both Curve OpenGL Qt 6.8.0 attempts
before reserving each launch. Attempt 01 starts fresh at 100%. Attempt 02
keeps one process through 200%, 150%, 125% and 100%. Each checkpoint
retains pre-input and post-input images after ten seconds of convergence.
The supervisor restores the original complete configuration after each
attempt, including on handled interruptions, then reads it independently.
Stop on restoration failure. Never retry, resume or expand this schedule.

```sh
python3 "$h/raster_probe.py" validate build-ci/073-raster-probe build-ci/073-raster-live --authorized-wayland
```

Once evidence exists, analysis runs offline and writes `analysis.json`.

```sh
python3 "$h/raster_probe.py" analyze build-ci/073-raster-live build-ci/073-raster-report
```

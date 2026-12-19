# Feature 073 — Block 1 raster probe

On 2026-12-18 the owner approved the requirements, design and tasks in the
shared raster pixel isolation plan for offline preparation and testing only.
Instrument the generated Qt adapters, verify resource associations and exact
pixel analysis, test a two-launch supervisor with mocks and repeat the offline
fixture and historical controls. The later graphical approval and preflight are recorded below.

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

## Authorized Wayland preflight on 2026-12-18

The owner approved the bounded raster diagnosis at `19e2466`, including
two serial attempts, temporary scaling, restoration, read-only runtime
observation and offline analysis. Renderer changes and retries are excluded.

**Incomplete before reservation.** Both binaries, generated source and
validation receipt matched the SHA-256 values above. Recomputing the full
offline identity matched the receipt. DP-1 alone was enabled at 3840 × 2160,
59.997002 Hz, position (0, 0), normal transform, 125% scale, adaptive sync
off. A second read confirmed these settings after preflight.

The privileged observer stopped with `deleted code mapping` before emitting
a snapshot. A read-only check of labwc PID 1480 confirmed deleted mappings
for `/usr/lib/libLLVM.so.23.1` and `/usr/lib/libwlroots-0.20.so`. Hashes of
installed files cannot establish the identity of the running code. No
freeze, reservation, client launch or scale change occurred. Neither attempt
was consumed. There are no capture hashes or affected regions to report.
Resource associations, geometry, selection, phase, pixel equality and
shutdown remain untested. The evidence cannot distinguish painting from
composition.

## Wayland diagnosis on 2026-12-19

**Block 1 already differs before texture creation.** Investigate raster
painting next, particularly glyph coverage and subpixel positioning after
scale transitions. The measured block phase matched. These captures do
not isolate a specific glyph mechanism or exclude additional composition
effects. They establish the result for Curve OpenGL on Qt 6.8.0 only.

After reboot the retained build identities matched again. The read-only
observer supplied fresh labwc metadata for freeze and runtime checks.
DP-1 alone was enabled with the settings above. The supervisor reserved
exactly two serial attempts, fresh at 100% and persistent through 200%,
150%, 125% and 100%. Both restoration checks matched the original complete
configuration after each attempt. A final independent output read also
matched. Both processes recorded normal shutdown and exited with code 0.
No retries remain authorized.

All ten captures passed hash and resource association checks. Each used a
new block 1 upload, numbered 1–2 and 1–8 respectively. Physical sizing,
raster density, input source and resource continuity passed in both runs.
Pre-input and post-input frames matched within each of the five checkpoints.
Only persistent rendering equality failed.

### Exact 100% comparisons

Fresh versus persistent gave the same results before and after input.
Bounds use exclusive right and bottom edges. Only the first row uses
raster coordinates. The block band spans window rows [68, 136).

| Layer | Changed pixels | Bounds (left, top, right, bottom) | Changed R/G/B/A | Peak absolute R/G/B/A |
| --- | ---: | --- | --- | --- |
| Pre-upload raster | 3,390 | (3, 8, 680, 63) | 719/719/719/2671 | 172/172/172/184 |
| Final block 1 | 2,998 | (24, 74, 701, 129) | 2645/2998/2645/0 | 189/186/189/0 |
| Full frame | 7,042 | (24, 74, 701, 466) | 6166/7042/6166/0 | 198/199/198/0 |

Translating each raster mask by its origin (21, 66) covered every changed
block pixel. Another 392 raster differences were invisible in the final
block. The 4,044 changed frame pixels outside the band have no pre-upload
diagnosis from this probe.

All four 100% receipts agreed on geometry (24, 68, 680, 68.390625), phase
(3, 2), fractional phase (0, 0), target (−3, −2, 685, 73), DPR and zoom 1,
and both paint and capture selection (0, 0). Pixel digests below cover
top-to-bottom RGBA bytes, premultiplied for the raster and decoded for
the frame. Each applies to both input states.

| Evidence | SHA-256 |
| --- | --- |
| Block layout | `c23e7d567bbd57386d40a60b743a185761e62a1763da55f7cb97fa48b6891d6b` |
| Fresh raster | `8d5312b30c3f5908e4dd81ab13d3b19f256a0068f9daa3d762b9dbaa6ac35cdd` |
| Persistent raster | `dd0e5c5e232f4a08e92117763d5807a1f0adaf9008c22362804f2ff2a53981d6` |
| Fresh frame | `f63fc846b89c9214eeb6b147c2e821c047f9a0b95ef3e684215f6f415cc19256` |
| Persistent frame | `90d55d222715b3a7e97825dfd3a39f7f96a260d410556e97daeb3049c4ebdfb3` |
| frozen.json | `85b709ec4ffed186f1b4b2e5c29374ff17eab70408977a6e278752eda5891f39` |
| hashes.json | `59decf8e3c1d57023ce0d6789bec2a70507580105f43006a24a74c25da005b90` |
| analysis.json | `8815af24f5c63fc59ac587c63173becf88da9c65e91102abb9a6b3558a9c8f14` |

Ignored storage under `build-ci/` retains `073-raster-live` (13 MiB),
`073-raster-report` (148 KiB) and `073-raster-observer-19.jsonl` (12 MiB).
The time-limited observer stopped. All 50 focused tests passed, as did
`task check` (94 tests) and `git diff --check`.
Replay offline only with a new destination.

```sh
h=specs/073-rendering-architecture/demonstrator/renderer-scale-verification
python3 "$h/raster_probe.py" analyze build-ci/073-raster-live build-ci/073-raster-report-new
```

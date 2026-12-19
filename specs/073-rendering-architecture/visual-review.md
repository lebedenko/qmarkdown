# Feature 073 — Visual rendering quality review

On 2026-12-19 the owner approved the offline screenshot collection and review
plan. The gallery at `/tmp/md-render/index.html` retains 62 original PNGs
representing 216 completed pre-input and post-input captures from the December
Wayland rerun, Qt exercise validation and raster diagnosis. All 40 fresh
configuration/scale combinations are covered. Nine scheduled checkpoints lack
completion receipts; the four unreceipted PNGs are excluded.

The source inventory hashes, checkpoint receipts, physical dimensions and exact
decoded RGBA equality were verified. Exported PNGs retain their original file
bytes. The gallery and manifest occupy approximately 6.4 MiB outside Git.

## Owner review on 2026-12-19

| ID | Rendering configuration | Application-frame visual assessment |
| --- | --- | --- |
| R01 | Qt 6.8.0 Distance OpenGL | Acceptable |
| R02 | Qt 6.8.0 Distance Vulkan | Acceptable |
| R03 | Qt 6.8.0 Curve OpenGL | Acceptable |
| R04 | Qt 6.8.0 Curve Vulkan | Acceptable |
| R05 | Qt 6.12.0 Distance OpenGL | Acceptable |
| R06 | Qt 6.12.0 Distance Vulkan | Acceptable |
| R07 | Qt 6.12.0 Curve OpenGL | Acceptable |
| R08 | Qt 6.12.0 Curve Vulkan | Acceptable |
| R09 | Skia OpenGL | Acceptable |
| R10 | Skia Vulkan | Acceptable |

The owner reported visibly degraded text during the live runs, resembling an
image enlarged by 120–150% or more. All ten exported application-rendered
configurations looked acceptable in the gallery. Individual shared rendering
paths remain undecided. Automated correctness and lifecycle outcomes retain
their independent classifications.

The visual discrepancy remains unresolved. Application readbacks are taken
before desktop composition, and completed checkpoint captures sample settled
frames. The observed live degradation could involve output sampling, transient
scale mismatch, or another difference between the captured and presented
frames. A paired application-frame and compositor-output capture while the
degradation is visible would help localize it. No further graphical
investigation is authorized by this review.

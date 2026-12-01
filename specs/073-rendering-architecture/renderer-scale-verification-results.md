# Current-runtime renderer verification results

2026-11-17 status: **blocked by offline source/input preflight**.
Approval: [owner-approved requirements, design and tasks](renderer-scale-verification-protocol.md).
The [offscreen follow-up](renderer-scale-caret-diagnostics.md) was verified on 2026-12-01.
See the [caret correction record](renderer-scale-caret-fix.md) for the later preflight.

The sibling [harness](demonstrator/renderer-scale-verification/README.md), reproducible
preparation, generated event/resource instrumentation, coordinator and reporting
tools are implemented. The graphical coordinator remains unqualified by live
execution. Zero of the 50 graphical attempts were reserved or launched; zero
of 110 scheduled checkpoints ran. No output configuration was changed. The
privileged observer was not started and no runtime freeze was attempted after
the failing prerequisite. A freeze-refusal check exited 1 with `preparation
incomplete` and created no run directory.

## Preparation and offline findings

Qt preparation was regenerated from rewritten commit
`b6a75270d23f4213f256a78ae7e2a2b80ff333eb` with the existing preparation and
cursor patch. Installed Qt 6.12.0 and isolated Qt 6.8.0 both built successfully.
The SDK was installed under ignored storage using aqtinstall 3.3.0 / py7zr 0.22.0.
System packages and repository dependency/version declarations are unchanged.

Skia commit `00227028b0c3cb3052432a456af2027a49e598b2` and its three recorded
external revisions were rebuilt using the recorded GN arguments and two workers.
Restoring space-only context lines in the retained patch reproduced the historical
patch SHA-256 `9ea4612d93f8fe2f8aff793cb156931dd0663ef61c970fc2f72afdbb7d3ef3c1`.
All five patched runtime source hashes match retained provenance. New compiler
outputs have new hashes in the [concise evidence](evidence/renderer-scale-verification/summary.json).
Both exact-Qt adapters and the exact SDL 3.4.20 Skia adapter built successfully.

The existing fifteen-fixture layout checks passed on all three adapters: 45
checks, including inverse mapping, containment, bidirectional direct source
selection and unchanged geometry. Fixture sources and all six fonts were present
and hashed. The manifest retains the document's 22-unit text and 800×600 viewport.

The added offscreen event checks used actual Qt event dispatch and independent
layout-derived expectations. They completed all fifteen fixtures on each Qt:

| Adapter | Existing layout/source checks | Event-check fixtures | Document event tests |
| --- | --- | --- | --- |
| Qt 6.8.0 | 15/15 passed | 13/15 passed; exit 4 | 808 passed |
| Qt 6.12.0 | 15/15 passed | 13/15 passed; exit 4 | 808 passed |
| Skia / SDL 3.4.20 | 15/15 passed | Not executed offscreen | Not executed |

Failures are identical in both Qt builds:

- `ligatures`: both full-block drag directions return `office affinity ffi fi f`
  instead of `office affinity ffi fi fl`. The last `l` is missing.
- `bidi-objects`: a layout-derived hit expects source offset 4 and returns 5.
  Window coordinates are (98.02125, 42.1953125) on Qt 6.8 and
  (98.02125, 42.203125) on Qt 6.12. No alternative source position shares that
  expected visual edge in the captured cell geometry.

An earlier pre-freeze oracle revision incorrectly treated coincident bidi edges
as unique source positions. That instrumentation issue was corrected using only
geometrically coincident edge alternatives (0.0001 tolerance); its failed traces
remain in ignored storage. Whole-source expectations remain exact. The failures
above persist after that correction. They are preflight observations, not claims
about scale-dependent graphical behavior or a proven root cause. No rendering
behavior was patched.

The approved prerequisite says failed checks block graphical execution. The
event failures therefore block the cohort, including configurations whose own
offline checks passed. No preflight failure was relabelled as a graphical pass.

## Per-configuration graphical gates

Every cell is incomplete because no graphical attempt ran. The offline Qt input
failures above are reported separately from unobserved scale-dependent gates.

| Configuration | Physical sizing | Raster density | Pixel equality | Input/source | Resource continuity | Shutdown |
| --- | --- | --- | --- | --- | --- | --- |
| Qt 6.8 distance OpenGL | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.8 distance Vulkan | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.8 curve OpenGL | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.8 curve Vulkan | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.12 distance OpenGL | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.12 distance Vulkan | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.12 curve OpenGL | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Qt 6.12 curve Vulkan | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Skia OpenGL | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |
| Skia Vulkan | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |

There are no graphical captures or comparison contact sheets to deliver. Runtime
window/surface/context identities were not frozen. Historical Qt 6.8 Vulkan
shutdown failures remain unchanged and unresolved by this work.

## Reproduction and proposed follow-up

These commands use retained local builds. The Qt commands create offscreen
QQuickWindow controls and return 4. They do not change desktop scale or reserve
cohort attempts.

```sh
QT_QPA_PLATFORM=offscreen build-ci/073-renderer-scale/minimum/study-layout-check build-ci/073-renderer-scale/fixtures.json
QT_QPA_PLATFORM=offscreen build-ci/073-renderer-scale/development/study-layout-check build-ci/073-renderer-scale/fixtures.json
QT_QPA_PLATFORM=offscreen build-ci/073-renderer-scale/skia-adapter/study-layout-check build-ci/073-renderer-scale/fixtures.json
```

The Skia command returns 0 and runs layout checks only. A fresh rebuild command is
in the [harness README](demonstrator/renderer-scale-verification/README.md); it
requires network access and should reproduce the blocked preflight without
launching graphical clients.

Recommended follow-up: review overlapping ligature cursor cells and terminal
caret selection, then compare bidi-object cursor cells with painted-atom hit
precedence and source boundaries. Confirm the intended caret-affinity contract
with minimal cases before proposing an isolated correction. Any renderer correction
requires separately approved scope. The graphical cohort requires successful
preflight and frozen identities. Do not relax
whole-source equality, discard failed traces or retry a reserved graphical attempt.

## Verification and artifact retention

- Twenty focused Python tests passed, covering schedule/accounting, missing and
  reordered evidence, stale generations, wrong outputs, buffer/context changes,
  decoded-pixel comparison, authoritative source expectations, malformed records,
  interruption, limits, complete restoration and freeze refusal.
- All three final adapters compiled with two workers. All 45 existing layout
  checks ran; both Qt event preflights failed as detailed above.
- `python3 scripts/check.py` passed, including links, storage/configuration syntax
  and all 94 repository Python tests. Whitespace checks passed.
- No shipping code, dependency declaration, historical runner or historical result
  was changed. Existing uncommitted diagnosis work remains intact. No commit,
  publication, package replacement or compositor restart occurred.

Retained local artifacts are in `build-ci/073-renderer-scale/`: the single pinned
Skia checkout/build, one isolated Qt 6.8 SDK, both Qt builds, generated adapters,
final and preceding pre-freeze offline traces, installer/build logs, preparation
results and a full checksummed manifest. Final preparation supervised phases
totalled 886.037 seconds; all preparation finished within the four-hour wall limit.
Local allocation is approximately 2.3 GiB, below 20 GiB. The manifest covers 27,418
non-Git files (about 2.21 GB of file contents); Git checkout metadata accounts for
additional allocation.

```text
401ae739f8fdce93d7bbf5e47f5e1e9a9aae87599362e2df4830332bc7a740f1  artifact-manifest.json
```

The tracked summary retains binary/library/font hashes, pinned source provenance,
build versions and the six failing event observations. Raw logs, SDKs, binaries,
build trees and bulk traces remain ignored. Owner visual acceptance, full-fixture
graphical qualification, performance, historical attribution and backend selection
remain separate, unestablished gates.

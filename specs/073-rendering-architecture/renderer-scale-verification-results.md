# Current-runtime renderer verification results

See the [offline pixel diagnosis](pixel-diagnosis.md) for the failure matrix and proposed experiment.

## Authorized Wayland rerun

On 2026-12-01 the owner authorized a new cohort after the locale-mapping fix.
Zero-launch readiness and all 31 focused tests passed. The new freeze included
the patched Qt stage, the strict caret and full-matrix receipts, the Qt and
Wayland dependencies, and the same approved schedule.

All **50 attempts launched serially** in 27 minutes 11 seconds. The journal
records 50 unique reservations in schedule order and 50 verified restorations.
A final independent read-back matched the original output configuration in
every field. The observer was stopped. All 50 Ready mapping records passed
identity validation. The longest process ran for 88.2 seconds and the highest
observed RSS was 398.2 MiB.

| Configuration | Physical sizing | Raster density | Pixel equality | Input/source | Resource continuity | Shutdown |
| --- | --- | --- | --- | --- | --- | --- |
| Qt 6.8 distance OpenGL | Passed | Passed | Failed | Passed | Passed | Passed |
| Qt 6.8 distance Vulkan | Passed | Passed | Failed | Passed | Passed | Failed |
| Qt 6.8 curve OpenGL | Passed | Passed | Failed | Passed | Passed | Passed |
| Qt 6.8 curve Vulkan | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Failed |
| Qt 6.12 distance OpenGL | Passed | Passed | Failed | Passed | Passed | Passed |
| Qt 6.12 distance Vulkan | Incomplete | Incomplete | Failed | Incomplete | Incomplete | Passed |
| Qt 6.12 curve OpenGL | Passed | Passed | Failed | Passed | Passed | Passed |
| Qt 6.12 curve Vulkan | Passed | Passed | Failed | Passed | Passed | Passed |
| Skia OpenGL | Passed | Passed | Passed | Passed | Passed | Passed |
| Skia Vulkan | Passed | Passed | Passed | Passed | Passed | Passed |

- **Checkpoints.** The run completed 101 of 110. Attempts 43 and 45 ended
  their checkpoint sequence on stale mapping generations, after 1 and 4 of 7
  checkpoints respectively. All 101 completed checkpoints passed physical
  sizing, raster density, input/source and resource continuity.
- **Rendering.** Qt fresh attempt 12 differed before and after input at 125%.
  Seven Qt persistent configurations differed from their matching fresh
  references at one or more scales. All 24 completed repeat comparisons
  matched their earlier visits. Both Skia configurations passed all
  fresh-reference and repeat comparisons.
- **Fresh exercises.** All eight Skia controls and one Qt control completed
  motion and resize/reset exercise checks. The remaining 31 Qt controls
  timed out waiting for exercise completion. Their captured checkpoint
  results remain in the raw report. The exercise audit records this coverage
  as incomplete even where the checkpoint pixel comparison passed.
- **Shutdown.** All ten Qt 6.8 Vulkan attempts failed the shutdown gate.
  The other 40 clients exited cleanly.

The ignored run directory `build-ci/073-renderer-wayland-rerun/` contains
the gate report, exercise audit, ten contact sheets and raw checkpoint,
client and Wayland traces. It occupies 476 MiB. The shared preparation
directory `build-ci/073-renderer-scale/` occupies 2.8 GiB, including the
rerun's read-only compositor trace. These hashes identify the frozen inputs
and artifact inventory.

| Artifact | SHA-256 |
| --- | --- |
| `frozen.json` | `c4dd306a40fff01846a395d357c13f1bead959ce345c623b5e5476d314b3890e` |
| `schedule.json` | `dad133562ef9760c953bef541c76ba8168257750e3d2021d202681033d2f6b21` |
| `artifact-manifest.json` | `da219e725a05dbabbef5f1f509fd17968de8985c83238ccb3854da519cf430a4` |

To inspect the pixel discrepancy without launching clients, compare
`00/checkpoint-pre-point-0.png` and `40/checkpoint-pre-point-3.png` in the
rerun directory. These are the fresh and persistent Qt 6.8 distance OpenGL
captures at 100%. Attempts 43 and 45 retain their mapping events around the
stale transitions. To investigate the fresh exercise timeout, compare the
`stdout.jsonl` records from attempt 00 and the completed Qt exercise in
attempt 11. Review the Qt exercise command's render scheduling and how its
completion is reflected in the gate report before proposing a separate
reproducer for Qt fresh-reference pixel differences.

## Wayland handoff and cohort stop

On 2026-12-01, the zero-launch check verified the strict caret and fifteen-fixture
receipts against the current checkers. Both builds reference the patched
`prepared-caret-072` stage. With isolated library and plugin paths, both Qt
executables and all three Wayland platform plugins resolved their Qt dependencies
from the matching 6.8.0 or 6.12.0 prefix. The ordinary desktop query confirmed
DP-1 as the sole enabled output at 3840×2160 and 125%. The read-only labwc
observer supplied protected runtime identity for freeze and was stopped after
the run.

The frozen cohort reserved and launched **1 of 50 attempts**. Attempt 00
(Qt 6.8.0 distance OpenGL at 100%) reported Ready on Wayland, and its mapped Qt
libraries and platform plugin passed the prefix check. The broader mapped-file
identity check then stopped the cohort on the glibc locale data file
`/usr/lib/locale/C.utf8/LC_ADDRESS`, which was absent from the frozen inventory.
There were **0 of 110 completed checkpoints**. The client exited with code 0
and emitted its exit record. The complete original output configuration was
restored, with a second independent desktop read-back confirming every field.

| Coverage | Physical sizing | Raster density | Pixel equality | Input/source | Resource continuity | Shutdown |
| --- | --- | --- | --- | --- | --- | --- |
| Attempt 00 | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Passed |
| Remaining 49 attempts | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete | Incomplete |

The interrupted coverage yields incomplete aggregate gates for all ten
configurations. There are no comparison captures. The existing report command
generated the per-configuration table and an artifact manifest in
`build-ci/073-renderer-wayland-run/` (7.6 MiB). Preparation, static dependency
results and the observer trace remain in `build-ci/073-renderer-scale/`
(approximately 2.5 GiB).

| Artifact | SHA-256 |
| --- | --- |
| `frozen.json` | `c81e0f38dd77e5263f08c701e6750fe0f6a1a05197b6806e8cb719b8cf496c87` |
| `schedule.json` | `dad133562ef9760c953bef541c76ba8168257750e3d2021d202681033d2f6b21` |
| `artifact-manifest.json` | `9b90459492440b60de55e142fbfda0604fd26a62550edcb69548cca0789704e5` |
| `wayland-readiness.json` | `b7e76204e635291b4e025382e7ad556c32ad6fdf95ce081e69ef2a8653ceb2c6` |

After the stop, the harness was corrected to retain incidental data mappings in
the evidence while still rejecting unfrozen executable code and shared libraries, and changed hashes for any mapped frozen file. A
focused test covers the locale file and an unknown library. Ready-time mapping
evidence is now saved before validation so it survives a failed identity check.
The correction was verified offline only. The frozen run was preserved and no
attempt was retried. Use the
[harness commands](demonstrator/renderer-scale-verification/README.md) for
readiness and reporting. A new graphical cohort requires approval.

## Historical preflight record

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

# Fractional-scale diagnosis: current-runtime reproduction report

Date: 2026-11-17. Result: **not reproduced on current runtime**.
Approval: [diagnosis protocol](fractional-scale-diagnosis-protocol.md), including
the owner's explicit authorization of automatic desktop-scale changes and the
read-only `sudo -A` runtime observer. No compositor restart or patched code ran.

## Reproduction and checkpoint results

All six persistent SDL windows completed, serially, without retries. All 30
checkpoints received the correct fractional preference and converged within the
ten-second observation to matching density and actual software-buffer dimensions.
Logical size stayed 800×600. Every trace has one fractional object creation and
one destruction after the final checkpoint; no intervening surface recreation.
Independent offline review of the complete raw wire traces found no parser errors.

| Attempt | Verified desktop scales (%) | Received preferences (units of 1/120) | Result |
| --- | --- | --- | --- |
| sdl-0-0 | 200,150,125,100,125,150,200 | 240,180,150,120,150,180,240 | 7/7 converged; restored |
| sdl-0-1 | 200,150,125,100,125,150,200 | 240,180,150,120,150,180,240 | 7/7 converged; restored |
| sdl-0-2 | 200,150,125,100,125,150,200 | 240,180,150,120,150,180,240 | 7/7 converged; restored |
| sdl-1-0 | 125,150,125 | 150,180,150 | 3/3 converged; restored |
| sdl-1-1 | 125,150,125 | 150,180,150 | 3/3 converged; restored |
| sdl-1-2 | 125,150,125 | 150,180,150 | 3/3 converged; restored |

Observed densities were 2, 1.5, 1.25 and 1; corresponding buffers were 1600×1200,
1200×900, 1000×750 and 800×600. These come from protocol/toolkit observations,
independent of requested desktop settings. Notification, density, dimensions and
lifecycle were checked separately. This establishes convergence by the deadline,
not a benchmark of notification latency.

Automated time: 307.030 seconds of the 1800-second budget. Peak observed client RSS:
362.325 MiB, below 4 GiB; the stricter address-space ceiling was also active.
Zero direct-control launches: the approved SDL missing-notification prerequisite
was not met. The direct SHM control was built and remains available conditionally.

Every attempt verified restoration. A final independent `wlr-randr --json` check
matched the complete original configuration: sole enabled DP-1, Samsung U32J59x,
serial H4ZM900512, 3840×2160 at 59.997002 Hz, position 0,0, normal transform,
scale 1.25, adaptive sync disabled. The observer was stopped after execution.

## Running runtime and source identities

Running labwc PID 1514, `/usr/bin/labwc`; process start time, loaded mappings and
file hashes were frozen before any launch. Client loaded mappings were recorded
and checked separately. GPU: NVIDIA GeForce GTX 1660 SUPER, NVIDIA open kernel
module and userspace 620.70.06. Frozen kernel/GPU/PCI details remain in local raw
inventory. Installed packages: labwc 0.20.3-2, wlroots0.20 0.20.2-1, SDL3 3.4.20-1,
Wayland 1.26.0-1, wayland-protocols 1.50-1, wlr-randr 0.5.0-1.

The frozen executable/library hashes match payload bytes from the cached Arch
packages. Retrieved packaging recipes match the exact `.BUILDINFO` recipe hashes;
none of these recipes applies distribution source patches. Labwc packaging adds
`cap_sys_nice=ep`, explaining protected `/proc` runtime metadata. The observer
checked mapped-file device/inode identity and the actual running executable hash.

| Component | Upstream commit | Arch packaging commit |
| --- | --- | --- |
| labwc 0.20.3 | e0a3970b0c70e321814e8004ff7c6dbc7aeaf884 | 22490f9890ea1265e1eabe7e5c3caf4a97d899e9 |
| wlroots 0.20.2 | d783533489e1f75d6886c2ab5c5960090ef268f8 | ca44cfe6609786e67057b8a2aeb5535684df0767 |
| SDL 3.4.20 | f00dc919ca35b9756316e86c4777392de442f9b2 | 7b659a98ce0ed7d70ab92e90f3552d58fb2fbd92 |

SDL's official release source archive also matched the recipe's SHA-512; its
Wayland window source is byte-identical to the pinned commit. The downloaded
archive was checked in memory and was not retained. Pinned wlroots source matches
the resolved release tag. Package payload and recipe hashes are retained in local
`*-identity.json` records and the full artifact manifest.

Frozen runtime SHA-256:

```text
d0301a0053231bc112ce8f51f1d3dedc8cd0202e2dfda16581e3c658dfee9505  labwc
7edca9a7d65855addda68e29ba5db94d57c803eb5fa7d0f86db3136b90ca9837  libwlroots-0.20.so
ff806eab64b21f832e80e410749e69f8667d48550116bcda5146be1d43943e2e  libSDL3.so.0
```

## Source path and attribution

In pinned [labwc output.c](https://github.com/labwc/labwc/blob/e0a3970b0c70e321814e8004ff7c6dbc7aeaf884/src/output.c),
`handle_output_manager_apply` verifies configuration and calls `output_config_apply`,
which sets pending output scale. `output_state_commit` in
[output-state.c](https://github.com/labwc/labwc/blob/e0a3970b0c70e321814e8004ff7c6dbc7aeaf884/src/output-state.c)
commits it through `wlr_output_commit_state`.

In pinned [wlroots scene code](https://gitlab.freedesktop.org/wlroots/wlroots/-/blob/d783533489e1f75d6886c2ab5c5960090ef268f8/types/scene/wlr_scene.c),
`scene_output_handle_commit` includes SCALE among the forced geometry/output-update
conditions. Output changes reach scene-buffer output listeners, including unchanged
output membership when a forced update applies. The
[scene surface listener](https://gitlab.freedesktop.org/wlroots/wlroots/-/blob/d783533489e1f75d6886c2ab5c5960090ef268f8/types/scene/surface.c)
selects the maximum scale among the surface's current outputs, subject to its
suspension condition, and calls `wlr_fractional_scale_v1_notify_scale`.

The pinned [fractional implementation](https://gitlab.freedesktop.org/wlroots/wlroots/-/blob/d783533489e1f75d6886c2ab5c5960090ef268f8/types/wlr_fractional_scale_v1.c)
stores preferences, suppresses unchanged scales and emits `preferred_scale` in
rounded units of 1/120 when a live resource's scale changes. In pinned
[SDL Wayland window code](https://github.com/libsdl-org/SDL/blob/f00dc919ca35b9756316e86c4777392de442f9b2/src/video/wayland/SDL_waylandwindow.c),
`handle_fractional_scale_preferred` divides by 120 and calls
`Wayland_HandlePreferredScaleChanged`; changed factors update stored scale and
configure high-density window geometry. Current traces demonstrate successful
protocol delivery and toolkit handling through the tested transitions.

Historical attribution remains **unresolved**. Labwc 0.20.2 commit
97f28877a343e062f3178d201f0248cd9c2610cf and SDL 3.4.18 commit
829a65d769d935c4852f8159e964312c0957260a were compared with the current revisions.
Labwc `src/output.c` and SDL `src/video/wayland/SDL_waylandwindow.c` are
byte-identical across these version pairs. The
[labwc comparison](https://github.com/labwc/labwc/compare/97f28877a343e062f3178d201f0248cd9c2610cf...e0a3970b0c70e321814e8004ff7c6dbc7aeaf884)
contains xdg size/configure changes; the
[SDL comparison](https://github.com/libsdl-org/SDL/compare/829a65d769d935c4852f8159e964312c0957260a...f00dc919ca35b9756316e86c4777392de442f9b2)
includes Wayland HDR and selection changes. These differences do not establish a
cause or proven historical fix. Historical raw traces and a trustworthy frozen
historical runtime are unavailable. No current source correction is justified.

## Upstream-ready report and regression specification

Title: Persistent-window fractional-scale reductions: not reproduced with labwc
0.20.3 / wlroots 0.20.2 / SDL 3.4.20 on NVIDIA 620.70.06.

Historical symptom: windows created at 200% retained density 2 after reductions.
Current reproduction: follow the [minimal command and schedule](demonstrator/fractional-scale-diagnosis/README.md),
using `--runtime-snapshot build-ci/073-fractional-diagnosis-runtime.jsonl` before
`freeze`/`run` when compositor metadata is protected, and `run --automatic` for the
owner-authorized scale changes. Current result and environment are above; expected
behavior matches all 30 observed checkpoints. No bug was submitted.

Proposed regression coverage, without executing patched code: retain a mapped
surface and fractional object through both sequences, with three attempts each.
At each verified output change, assert the wire preference independently from SDL
density, logical dimensions and actual buffer size within ten seconds. On the
compositor side, exercise a scale-only commit with unchanged output membership,
including reductions, and verify a scene-surface listener receives the changed
preference. On the client side, inject changed preferences on a retained
high-density window and verify geometry updates. If the historical symptom is
reproduced again, use the conditional direct control to separate compositor
notification failure from client handling, then propose a correction at the
observed failing boundary. Current evidence supports this test specification,
not a speculative source patch or closure of production-qualification gates.

## Verification and retained evidence

- Both exact SDL3 3.4.20 and conditional direct-control builds passed.
- Twenty focused Python tests passed, including protected-observer freshness,
  malformed/partial traces, object reuse, ASLR-insensitive identities, JIT mapping
  classification, cache invalidation, accounting, interruption and restoration.
- `python3 scripts/check.py` passed: documentation/links, storage/syntax and all
  94 repository Python tests. Whitespace checks passed.
- Six graphical attempts, 30 checkpoints and six complete restoration checks
  passed, followed by independent raw-trace and final-restoration checks.
- No direct, patched-runtime or full renderer-matrix execution was required.

The tracked [concise machine-readable summary](evidence/fractional-scale-diagnosis/summary.json)
contains process/window/surface identities, per-attempt dimensions, preferences,
limits and trace checksums. Local raw evidence is retained under:

- `build-ci/073-fractional-diagnosis-run-v2/`: frozen identities, journal, complete
  toolkit/wire receipt traces, checkpoints and restoration records.
- `build-ci/073-fractional-diagnosis-runtime.jsonl`: continuous privileged read-only
  compositor observations; helper stopped normally.
- `build-ci/073-fractional-diagnosis-sources/`: pinned source extracts, version
  comparisons, package provenance and `artifact-manifest.json` with SHA-256/bytes.
- `build-ci/073-fractional-diagnosis/`: sole retained build, approximately 620 KiB.
- Earlier `build-ci/073-fractional-diagnosis-run/` and `*-labwc-maps.txt`: small
  preflight diagnostics; no client launch was reserved there.

Initial sandbox-only observations incorrectly described the session as unavailable.
Outside-sandbox access resolved that error. Before any client launch, live preflight
also corrected ASLR-address comparison and JIT/loader-cache classification; all
six actual client launches used the subsequently frozen harness. No client was
retried and no output configuration was changed during failed preflight checks.

Retained local artifacts occupy approximately 114 MiB by `du` (about 112 MiB
of file contents); the observer trace accounts for approximately 104 MiB allocated.
The single build is 620 KiB, six-attempt evidence 6.8 MiB, pinned source/provenance
1.8 MiB, and preflight records 256 KiB. Full manifest SHA-256:

```text
123fe5f90a5cb66cab6ffc94c5fa5d36cfead5390d4fefa646bfc3f100dce697  artifact-manifest.json
405cfc1f84a278fa46c285f62a1664ab0bc2df8ce42756083b83ac6c24535bc5  sdl3-probe
03c15317a0bc76d6ca8429a1b37bea68e9f95791aa11e71a193206707a5d1b7a  direct-probe
```
No raw traces, generated protocol bindings, source archives or binaries are staged
for Git. No system-package replacement, restart, issue submission, commit or
publication was performed.

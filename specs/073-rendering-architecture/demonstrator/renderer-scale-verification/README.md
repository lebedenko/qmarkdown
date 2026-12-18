# Current-runtime renderer scale verification

Sibling implementation of the [approved plan](../../renderer-scale-verification-protocol.md).
Historical runners and shipping code are unchanged. Actual execution status and
the preflight history are in the [results](../../renderer-scale-verification-results.md).
The coordinator has offline tests; its graphical path is not qualified by a live run.

## Preparation and checks

Use a new ignored destination. Network access is required for the pinned Skia
checkout, its three recorded external dependencies and isolated Qt SDK. The
preparer uses the recorded GN arguments and two Ninja workers. It supervises
commands against four hours and 20 GiB, kills their process group on interruption
or exhaustion, and retains command outcomes and logs. It does not launch desktop
clients or change output settings.

```sh
python3 -m unittest discover -s specs/073-rendering-architecture/demonstrator/renderer-scale-verification -p 'test_*.py'
python3 specs/073-rendering-architecture/demonstrator/renderer-scale-verification/prepare.py build-ci/073-renderer-scale-new \
    --development-qt-prefix "$development_qt_prefix"
```

Set `development_qt_prefix` to the exact Qt 6.12.0 installation prefix.
Preparation regenerates the pinned Qt source with the existing preparation patch,
then checks and applies the Feature 073 caret patch and verifies the resulting
source hash. Both Qt checkers must load their own Qt libraries and offscreen plugin.
Skia's normalized patch must reproduce all five retained source hashes; libraries
and executables get new identities. The generated adapter requires exact SDL
3.4.20. The installer pins remain aqtinstall 3.3.0 / py7zr 0.22.0. System packages
and dependency declarations are unchanged.

`--adapters-only` permits a pre-freeze instrumentation correction using an existing
verified SDK/Skia build. It preserves the preceding source, fixture, check and raw
offline output snapshots and accumulates supervised preparation time. It grants
no graphical retry. All three adapters are built before the fifteen-fixture checks
run; failed Qt event checks are retained for every fixture before exit status 4.

The event oracle derives endpoints from layout geometry and source offsets.
Coincident bidi/ligature edges permit only source positions sharing exactly that
layout edge (0.0001 geometry tolerance). Full-source drags still require the exact
fixture source in both directions. Expectations never come from cursorAt or the
handler under test. Qt selection/native paths are restored after each block.

The [caret correction record](../../renderer-scale-caret-fix.md) gives the
offline reproduction commands. Preparation runs the four caret fixtures
separately on Qt and requires exact terminal hits, full drags, the object's
source boundaries and a reachable edge on the adjacent RTL cell. Both the
caret checks and the fifteen-fixture matrix must pass for preparation to complete.

## Frozen graphical cohort

Run the zero-launch dependency check before freeze.

```sh
python3 specs/073-rendering-architecture/demonstrator/renderer-scale-verification/run.py readiness build-ci/073-renderer-scale-new
wlr-randr --json
```

Run the output query from the ordinary desktop session and confirm that DP-1
is the sole enabled output. Readiness verifies the patched source configured in
both Qt builds, both offline receipts, and the dependencies of each graphical
executable and Wayland platform plugin under its matching Qt prefix.

Freeze repeats those checks and hashes the patched stage, receipts, schedule,
SDKs, fonts, binaries, and libraries. At each client's ready event and
subsequent checkpoints, the runner checks the mapped Qt libraries and Wayland
platform plugin against the matching prefix. A foreign mapping stops the cohort. When
compositor metadata is protected, use the existing tested read-only observer in
a separate terminal and supply its fresh JSONL path:

```sh
sudo -A python3 specs/073-rendering-architecture/demonstrator/fractional-scale-diagnosis/observe_runtime.py COMPOSITOR_PID > build-ci/073-renderer-runtime.jsonl
python3 specs/073-rendering-architecture/demonstrator/renderer-scale-verification/run.py freeze build-ci/073-renderer-run --build build-ci/073-renderer-scale-new --runtime-snapshot build-ci/073-renderer-runtime.jsonl
python3 specs/073-rendering-architecture/demonstrator/renderer-scale-verification/run.py run build-ci/073-renderer-run
python3 specs/073-rendering-architecture/demonstrator/renderer-scale-verification/report.py build-ci/073-renderer-run
```

Stop the observer after the cohort. Only it is privileged; the coordinator refuses
root execution. Reservations precede launches and survive interruption. Existing
cohorts cannot be resumed or retried. Runs are serial, change scale automatically,
read back complete output configurations, and restore/verify the original after
every attempt and interruption. SIGINT/SIGTERM enter cleanup. The per-process
startup/operation/shutdown/total limits are 20/10/10/120 seconds; observed RSS is
limited to 4 GiB, and the complete graphical budget is two hours.

Fresh controls capture a clean reference before input and exercise motion/replay,
clipping, resize and zoom/reset. Persistent windows use the seven approved scale
visits with ten-second convergence periods. Checkpoints compare decoded pixels
within the same configuration and on repeated visits. Input uses Qt sendEvent or
SDL PushEvent through existing handlers. Mapping generations, GPU readback extents,
toolkit/wire events and window/surface/context/device identities are retained.
Requested desktop scale is never passed into a rendering transform.

`report.py` keeps raw captures, contact sheets and a checksummed manifest in the
ignored run directory. Copy only its concise results into the feature evidence.
Missing checkpoints remain incomplete, and shutdown has a separate gate. A Qt 6.8
Vulkan shutdown failure cannot be relabelled as full acceptance. No graphical
contact sheet or runtime identity can be claimed when preflight blocks launching.

## Two-window Qt scheduling validation

The [bounded plan](../../qt-exercise-reliability.md) has a separate entry point.
From the repository root, use a new ignored build destination. These commands
only read the retained inputs and controls. The checkers use the offscreen plugin.

```sh
h=specs/073-rendering-architecture/demonstrator/renderer-scale-verification
python3 "$h/validate_qt.py" prepare build-ci/073-renderer-scale build-ci/073-qt-validation
python3 "$h/validate_qt.py" controls build-ci/073-renderer-wayland-rerun
python3 -m unittest discover -s "$h"
task check
git diff --check
```

Stop for separate graphical authorization. After authorization only, use the
ordinary desktop session with DP-1 alone enabled. If protected compositor
metadata requires the observer described above, append `--runtime-snapshot`
with its fresh JSONL path. Leave both windows and the output settings alone.

```sh
python3 "$h/validate_qt.py" validate build-ci/073-qt-validation build-ci/073-qt-validation-live
```

This command freezes both attempts in frozen.json before the first reservation.
It never sets or restores a scale. It checks the full output response before
each launch, around the checkpoint and after shutdown. A changed configuration
stops the run. Never retry or resume. Inspect each summary.json and result.json
alongside stdout.jsonl, point-0.json, captures and the final hashes.json.
The exercise deadline is enforced by the client command. A marker drained
during cleanup cannot establish timely completion. Check ordered60, completion,
replay, selection, renderingEquality and shutdown independently.

## Block 1 raster probe

See the [offline results and bounded protocol](../../raster-probe.md). Graphical execution requires separate authorization.

# Fractional-scale notification diagnosis

Isolated offline-prepared continuation of the approved
[protocol](../../fractional-scale-diagnosis-protocol.md). Historical probes are
unchanged. No renderer, Qt, SDL2, package install or compositor restart is involved.

From the repository root:

```sh
cmake -S specs/073-rendering-architecture/demonstrator/fractional-scale-diagnosis -B build-ci/073-fractional-diagnosis -G Ninja -DEXPECTED_SDL3=3.4.20 -DBUILD_DIRECT_CONTROL=ON
cmake --build build-ci/073-fractional-diagnosis -j2
python3 -m unittest discover -s specs/073-rendering-architecture/demonstrator/fractional-scale-diagnosis -p 'test_*.py'
```

`BUILD_DIRECT_CONTROL` defaults OFF; SDL3 alone builds without Wayland development
protocols. ON also prepares the conditional control, without launching it. Record
any different exact SDL3 version as another cohort. Generated protocol code,
executables and all raw captures stay under ignored `build-ci/`.

In the original workstation's accessible labwc session, freeze the output snapshot,
running compositor executable/mapped file hashes, package/GPU identities, client
binaries/linked files, protocol definitions, harness sources and twelve-cell
schedule before any launch:

```sh
python3 specs/073-rendering-architecture/demonstrator/fractional-scale-diagnosis/run.py freeze build-ci/073-fractional-diagnosis-run build-ci/073-fractional-diagnosis --output DP-1
python3 specs/073-rendering-architecture/demonstrator/fractional-scale-diagnosis/run.py run build-ci/073-fractional-diagnosis-run sdl-0-0
```

Minimal reproduction is the second command after freezing. Each `run` keeps one
window alive through its entire sequence. At each prompt, the coordinator changes
the desktop scale, then types `ready`. The runner independently reads back the
complete output configuration before the ten-second observation. By default the coordinator changes the test scale. With explicit owner
coordination, `run --automatic DIRECTORY ATTEMPT` applies the scheduled scale
itself and counts that time toward the automated budget. Only the target scale may change; this bounded harness
requires a single enabled output to remove placement ambiguity. It refuses
ambiguous/missing fractional surface identities.

Run `sdl-0-0`, `sdl-0-1`, `sdl-0-2` for 200/150/125/100/125/150/200%, then
`sdl-1-0`, `sdl-1-1`, `sdl-1-2` for 125/150/125%. After all six SDL attempts,
`direct-0-0` through `direct-1-2` are allowed only if the journal records SDL
missing notification with a stable object lifecycle and failed convergence.
There are no automatic retries. A process-wide file lock excludes concurrent
runs. A started attempt consumes its slot even if interrupted; an interruption
conservatively exhausts the remaining automated budget and stops continuation.

The runner monitors RSS and uses a stricter 4 GiB address-space ceiling because
Linux does not enforce RLIMIT_RSS. The 1800-second budget excludes explicit user
waits; process liveness, display availability and identity are still checked while
waiting. Runtime drift, malformed client records and resource/deadline failures
stop the attempt. Ctrl-C/SIGTERM trigger teardown and restoration. Restoration
uses one wlr-randr request including mode (refresh in Hz), enabled state, position,
transform, scale and adaptive sync, then compares full read-back. Display loss can
make restoration impossible: the failure remains in the journal and must be
resolved in the original session before further work. SIGKILL/power loss cannot
run cleanup; retain the frozen original configuration for manual recovery.

`receipts.jsonl` retains both streams with parent monotonic receipt timestamps and
unaltered decoded lines, including original WAYLAND_DEBUG timestamps. Toolkit
records have their own monotonic timestamps, process/window identities, software
buffer and logical/pixel dimensions and all SDL events. The wire trace associates
surface IDs with fractional object generations; reused IDs never alias an earlier
object. Raw protocol timestamps are retained separately rather than assumed to
share an epoch with toolkit clocks. Notifications during the user's scale change
are included in the following checkpoint. The deadline starts after read-back.
Initial preferences may precede the first sample. Notification, density, dimensions
and lifecycle are reported independently; requested settings never supply density.

The direct control creates one surface, one fractional object and one viewport.
It waits for a received preference and xdg configure before attaching SHM buffers,
uses ceil(logical × preference/120), and destroys old buffers on compositor
release. It does not recreate/remap the surface on scale changes. An unexpected
registry removal stops it conservatively. Client loaded mappings are saved at the
first checkpoint and rechecked in addition to frozen linked identities.

Before attributing a cause, obtain source and distribution patches matching the
**observed loaded runtime**, following labwc output application → scene/surface
selection → fractional event → SDL handling. The current offline package list
cannot establish this chain. A passing current cohort means only “not reproduced
on current runtime”; it cannot prove the historical failure fixed. Prepare a
source correction/regression specification only if evidence supports one; do not
run patched compositor code or submit an issue in this scope.

Record concise results in the [report](../../fractional-scale-diagnosis-results.md),
with `sha256sum` of retained binaries/traces and `du -sh` of artifact directories.
No raw logs, captures, generated sources or binaries belong in Git.

If compositor capabilities protect `/proc/PID/exe` and `maps`, the read-only
`observe_runtime.py PID` helper can run with `sudo -A`, redirecting JSONL stdout
into ignored build storage as the ordinary user. Add
`--runtime-snapshot build-ci/073-fractional-diagnosis-runtime.jsonl` before the
`freeze` or `run` subcommand. The runner rejects observations older than three
seconds or from a different PID. The helper verifies mapped-file device/inode
identity and the running executable hash. Anonymous JIT memfds and deleted loader
cache data remain in raw maps but are not misclassified as deleted libraries.
Stop the observer after execution. Probe clients never run as root.

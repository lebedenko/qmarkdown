# Live fractional-scale notification diagnosis

## Approval and requirements

The owner approved the supplied Feature 073 continuation plan and explicitly
requested implementation on 2026-11-17. This records approval of its requirements,
design, tasks and bounded investigation before implementation. Historical studies
and probe sources remain unchanged. This is a separate labwc 0.20.3 / SDL3 3.4.20
cohort; installed versions do not establish running runtime identity.

Diagnose persistent windows retaining density 2 after reductions. Distinguish
protocol notification, toolkit density, logical/buffer dimensions and surface
lifecycle. Infer rendering scale only from received preferences and actual buffers.
Historical raw traces are unavailable and must be regenerated.

## Design and constraints

Use the isolated [harness](demonstrator/fractional-scale-diagnosis/README.md).
Build only SDL3 against an explicitly supplied exact version. A conditional direct
Wayland SHM control uses fractional-scale preferences and viewporter, retaining
one mapped surface. Record monotonic times and process/window/surface identities;
correlate fractional object creation/destruction and preferred_scale in
WAYLAND_DEBUG, including object-ID generations. Independently capture complete
wlr-randr JSON before every checkpoint. A requested scale is never observation.

Before graphical execution freeze executable/library/protocol hashes, running
labwc executable and mapped libraries, package versions, GPU driver and schedule.
Trace exact distribution revisions and patches, beginning with labwc src/output.c
and following surface scale selection, fractional notification and SDL handling.
Use matching pinned source for conclusions. Never execute a patched compositor.

Run serially three persistent windows per sequence:
200 → 150 → 125 → 100 → 125 → 150 → 200%, and 125 → 150 → 125%.
Only if SDL reproduces missing notifications run the same six direct controls.
Maximum twelve launches, no automatic retries. User coordinates desktop changes;
read-back must match output identity and configuration before starting each
10-second convergence deadline. Freeze and verify the complete original output
configuration and restore it after completion or interruption, including disabled
outputs, mode, position, transform, scale and adaptive-sync state.

Limit automated graphical time to 1800 seconds excluding user waits and RSS to
4 GiB/client. Stop on display loss, identity drift, resource violation or budget
exhaustion. Interrupted launches remain counted. Record notification, density,
dimensions and lifecycle separately; absent evidence is inconclusive, not success.

## Tasks and acceptance

- [x] Record approved continuation and preserve historical sources/results.
- [x] Prepare isolated SDL build, telemetry, protocol analysis and offline tests.
- [x] Prepare conditional direct SHM control source.
- [x] Freeze runtime identities and complete output configuration in accessible session.
- [x] Execute six SDL attempts with restoration; direct controls skipped because
  missing notifications did not reproduce.
- [x] Trace matching upstream/distribution source; propose correction and regression
  specification only when supported, without patched-runtime execution.
- [x] Deliver concise checkpoint table, raw artifact hashes/usage and upstream report.
- [x] Run focused offline checks and repository lightweight verification.

Acceptance requires either an attributed cause and justified proposal or a precise
unresolved blocker and upstream-ready report. If current runtime passes, state
“not reproduced on current runtime”; version differences alone cannot prove a
historical fix. No public API, shipping renderer, dependency/version changes,
package replacement, compositor restart, Vulkan repair, performance studies,
issue submission, commits or publication. Production qualification stays open.

Actual results are recorded in [diagnosis results](fractional-scale-diagnosis-results.md).

## Live execution coordination — 2026-11-17

The owner requested execution and explicitly selected “Apply the scale changes
automatically now”. The runner may therefore apply each scheduled scale itself,
with verified read-back and original-configuration restoration. Automated changes
count toward the time budget. A read-only privileged observer is authorized via
`sudo -A` to identify the otherwise protected running compositor; probe clients
remain ordinary-user processes. No compositor settings or privileges are changed.

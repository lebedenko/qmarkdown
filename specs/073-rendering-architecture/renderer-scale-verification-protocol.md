# Feature 073: Verify renderer scaling on the current runtime

## Summary

Verify the actual Qt and Skia demonstrators after the successful SDL notification diagnosis. Cover all ten configurations selected by the owner:

- Qt 6.8.0 and 6.12.0, each using distance/curve rendering on OpenGL/Vulkan.
- Native Skia on OpenGL/Vulkan.

Use **40 fresh-window controls and ten persistent windows**, with no retries or additional diagnostic launches. Report rendering, scaling, input mapping and lifecycle independently. Preserve historical failures and results.

## Rebuild and preparation

- Record requirements, design, tasks and this approval within Feature 073. Implement a sibling `renderer-scale-verification` harness; preserve historical runners and shipping code.
- Replace dependencies on deleted build trees with reproducible preparation from retained sources:
  - Stage Qt preparation from rewritten commit `b6a75270d23f4213f256a78ae7e2a2b80ff333eb`, applying the existing preparation/instrumentation and cursor patch.
  - Rebuild pinned Skia revision `00227028b0c3cb3052432a456af2027a49e598b2`, its recorded external dependencies and the normalized explicit-shaping-boundary patch. Verify the five patched source hashes against retained provenance.
  - Generate the existing scale-contract adapter with exact SDL3 3.4.20.
- Use installed Qt 6.12.0. Provision an isolated Qt 6.8.0 SDK using the repository’s pinned installer versions. Do not replace system packages or change repository dependency/version declarations.
- Regenerate the existing fifteen-fixture manifest and verify fonts, source mappings and offline layout checks on both Qt builds and Skia. Missing inputs or failed checks block graphical execution.
- Build with two workers. Limit preparation to four automated hours and 20 GiB of new artifacts; stop with a precise blocker if exceeded. Record new binary hashes rather than expecting historical compiler outputs to match.

## Graphical schedule and checks

Use the existing `document` fixture throughout: it contains mixed styling, padded code, inline objects, bidi text, rules and table rows. Retain its fonts, 22-unit nominal text size and 800×600 logical viewport.

1. **Fresh controls:** at each scale 100%, 125%, 150%, 200%, run the ten configurations in the order listed above. Capture an unselected reference before interaction, then exercise existing motion/replay, clipping, resize, zoom/reset and source-selection checks.
2. **Persistent windows:** run one window per configuration through **200 → 150 → 125 → 100 → 125 → 150 → 200%**. Keep its window, Wayland surface and graphics context/device alive. Buffer-dependent surfaces and swapchain resources may resize.
3. At each live checkpoint, independently verify output configuration, then allow ten seconds for preference, density, GPU-buffer and rendered-frame convergence.
4. Compare clean live captures with the same configuration’s fresh reference at that scale, and compare repeated visits to 125%, 150% and 200%. Require exact decoded-pixel equality within each configuration; do not compare pixels between different renderers.
5. Test input through the actual Qt/SDL event handlers using coordinates derived independently from authoritative layout geometry. Check hit testing, bidirectional source selection for every nonempty document block, and code/object boundaries. Preserve existing tolerances. Clear selection and restore each block’s original native/fallback path before subsequent reference captures.

Extend only isolated instrumentation and test commands. Record mapping/resource generations, actual buffer extents, toolkit/protocol events and window/surface/context identities. Never feed requested desktop scale into rendering.

## Safety and acceptance

- Freeze sources, binaries, SDKs, libraries, fonts, runtime identities and the complete schedule before launching clients. Reuse the tested read-only privileged observer where compositor metadata is protected; clients remain ordinary-user processes.
- Apply desktop-scale changes automatically, with verified read-back. Restore and verify the complete original output configuration after every attempt and on interruption.
- Execute serially, with a maximum of 50 client launches and two automated graphical hours, including scale changes but excluding explicit user waits. Retain 20-second startup, ten-second operation/shutdown, 120-second process and 4 GiB observed-RSS limits.
- Stop the cohort on display loss, identity drift, resource/budget exhaustion or restoration failure. Ordinary configuration failures remain recorded while independent scheduled configurations continue. Never retry a reserved attempt.
- Report separate gates for physical sizing, raster density, rendering equality, input/source correctness, resource continuity and shutdown. Missing evidence is incomplete coverage.
- Qt 6.8 Vulkan shutdown failures remain lifecycle failures even when earlier rendering checks pass. Preserve valid pre-exit observations without declaring the configuration fully accepted.
- Renderer defects produce a reproducer and proposed follow-up; do not patch rendering behavior during the frozen run.

## Verification and delivery

- Add offline tests for schedule/accounting, missing or reordered events, stale generations, wrong outputs, buffer/context changes, comparison failures, input-coordinate expectations, malformed records, interruption, limits and restoration.
- Run focused harness tests, all fifteen-fixture offline checks, `python3 scripts/check.py`, link and whitespace checks.
- Deliver a per-configuration gate table, concise checkpoint summary, comparison contact sheets, reproduction commands, runtime/build identities and a next-step recommendation.
- Keep builds, captures and raw traces in ignored storage. Retain source, specifications and concise results in Git; report artifact locations, SHA-256 values and disk usage.
- Successful results establish only this bounded current-runtime renderer check. Owner visual acceptance, full-fixture graphical qualification, performance, historical-cause attribution and production backend selection remain separate. Commits, publication, package replacement and compositor restart are excluded.

## Approval record

On 2026-11-17 the owner explicitly requested implementation of this supplied
approved plan. This authorizes the requirements, design, tasks, dependency
preparation and automatic output changes above. No graphical attempt may start
until preparation and instrumentation gates pass. Historical results and the
existing uncommitted diagnosis continuation remain intact.


## Approved offscreen follow-up

On 2026-12-01 the owner requested implementation of the supplied approved
follow-up plan. Its scope is the standalone coordinator, regression tests
through `observe_checkpoint`, and two offscreen caret diagnostics with passing
controls. The original fifteen-fixture manifest and its input contract remain
the preflight gate.

Fresh controls require their own pre- and post-input captures. Persistent
checkpoints also require the matching configuration-and-scale fresh reference
and the first capture on repeat visits. Missing comparisons are incomplete.
Any observed pixel difference fails the gate.

Resource continuity requires a DP-1 association, surface creation and native
identity evidence, plus a prior observed surface on persistent transitions.
Missing evidence is incomplete. Observed replacement, duplicate creation,
destruction, native identity change, or wrong or conflicting output association
fails the gate. Wire-dependent raster density requires a confirmed output
association. Independent checkpoint observations remain available when another
gate lacks evidence.

Run the focused tests first, then the existing offscreen preflight on both Qt
versions and Skia, followed by `task check` and `git diff --check`. Record the
caret evidence and a proposed correction for separate approval. The 50-attempt
cohort stays pending until the complete offline preflight passes.


## Approved Wayland handoff

On 2026-12-01 the owner approved a zero-launch check of both Qt graphical
executables and their Wayland platform plugins, verification and hashing of the
patched Qt stage and passing offline receipts, and a desktop read-back confirming
DP-1 as the sole enabled output. The existing 40 fresh and 10 persistent attempts
were authorized once these prerequisites passed. The no-retry and output
restoration rules above apply to this cohort. See the
[Wayland handoff results](renderer-scale-verification-results.md#wayland-handoff-and-cohort-stop).

The owner subsequently authorized a single new cohort after the locale mapping
correction. The original stopped run remains preserved. The new cohort retained
the same schedule, output restoration and no-retry requirements. See the
[rerun results](renderer-scale-verification-results.md#authorized-wayland-rerun).

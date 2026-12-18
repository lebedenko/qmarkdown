# Qt exercise reliability

The owner approved the requirements, design and tasks below through the Feature
073 implementation plan on 2026-12-18. Scope is the isolated
[verification harness](demonstrator/renderer-scale-verification/README.md).

## Requirements and design

1. Start the Qt exercise without waiting for incidental window activity. Request
   a frame after setting the phase and exercise flag. Keep the existing frame
   callback, timing limits and native adapter unchanged.
2. A fresh rendering-equality pass requires a passing checkpoint, successful
   exercise command, completion marker and exact captured-motion replay.
   Missing completion or timeout leaves equality incomplete. Preserve checkpoint
   failures, explicit mismatches and the existing failure for a completed exercise
   missing its required replay. Cleanup cannot retroactively complete a command.
3. Apply the same rule to retained fresh results in memory. Keep original
   evidence, persistent attempts, shutdown and all other gates independent.
   Shipping code and public APIs stay unchanged.

## Tasks and checks

- Check the generated Qt command requests a frame (1).
- Test completion, timeout, mismatch and failure precedence (2–3).
- Replay all 40 retained fresh attempts read-only and run focused tests and
  `task check` (1–3). Record actual outcomes in [verification](verification.md).
- Separate graphical authorization is required for bounded Wayland validation
  on Qt 6.8.0 and 6.12.0 before considering another cohort. Pixel differences,
  Vulkan shutdown diagnosis and backend selection remain deferred.

## Bounded validation approved 2026-12-18

The owner approved the Feature 073 validation plan for 84da7c8. Approval covers
implementation and offline preparation only. Stop for separate authorization
before graphical execution.

1. Regenerate and build only the two Qt adapters in new ignored storage using
   verified retained sources and SDKs. Check 15 layout/input and four strict
   caret fixtures per Qt, versions, dependencies, fonts and executable hashes.
2. Reuse the existing client, limits, checkpoint, identity and equality logic
   in a separate command. Freeze two fresh document attempts at 800 × 600,
   Distance/OpenGL, Qt 6.8.0 then 6.12.0. Require sole enabled DP-1 at current
   scale and unchanged complete configuration. No scale writes, retries,
   manual interaction, cohort, shipping changes or backend decisions.
3. Test frame scheduling, ordered frames, deadline, completion, mismatches and
   independent shutdown. Replay 10/14 as timeouts and 11 as completed. Run
   focused tests, task check and whitespace checks. Record offline evidence.
4. Only after separate authorization, run serially and report unaided start,
   60 ordered frames, completion within ten seconds, replay, pixel equality
   and shutdown separately. Preserve partial progress on early failure.
   Record hashes, reproduction and recommendations in [verification](verification.md).

The owner separately authorized item 4 on 2026-12-18 (“yes, go ahead”).
Authorization covers the two serial Wayland attempts above only. No retries,
output changes or wider cohort are authorized.

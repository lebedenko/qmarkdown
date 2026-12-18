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

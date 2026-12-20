# M1 desktop baseline for QMarkdown 1.18.0

The owner approved these detailed requirements, design, tasks and local execution on 2026-12-20. This work covers [M1](production-plan.md).
The [historical smoke results](verification.md) remain advisory.

## Owner amendment — 2026-12-21

The owner accepted a representative legacy sample and requested an end to
repeated desktop hang prompts. This supersedes R4's exhaustive coverage
condition and the remaining execution tasks below. Preserve completed samples
and failed attempts. Use the existing 1 MiB layout and traversal evidence.
Cancel the last traversal and omit 1 MiB sustained motion and diagnostic
runs. Future legacy invocations retain only parse and replacement at 1 MiB.
Keep both smaller workloads across all modes. Do not suppress compositor
warnings or change desktop settings. Reserve full qualification for 2.0.

Use the [retained results](m1-results.md) for comparisons where matching
measurements exist. Report the reduced denominators, failures and missing
metrics explicitly. No claim of exhaustive M1 coverage or M5 acceptance follows.

## Original requirements

- R1. Measure released commit `b22d5196fa5ee94ce6f36dada45bc61c9fa6106d`
  on native Wayland under Hyprland at 2560 × 1600, 240 Hz and 125% scale.
  Cross exact Qt 6.8.0 and 6.12.0 with OpenGL and Vulkan. Use Release
  builds with math and syntax highlighting disabled.
- R2. Use the released mixed 100 KiB and 1 MiB and dense 10 KiB fixtures,
  a 480 × 640 logical viewport and DejaVu Sans and DejaVu Sans Mono
  at 16 pixels to match the released raster benchmark.
- R3. Separate parse, model replacement, complete layout, first content
  frame, initial and reverse scroll, sustained presentation, raster work,
  texture upload requests, visual item counts and peak RSS.
- R4. Preserve failures and partial measurements per process. Accept M1
  only with reproducible coverage of every metric in all twelve cells.
  The [production targets](production-plan.md) provide comparison thresholds.
  Legacy performance below target does not invalidate a measurement.
- R5. Keep all harness changes under Feature 073. Leave shipping sources,
  dependencies, versions and public APIs unchanged. Defer renderer comparison,
  additional scales, stress, visual acceptance and release work to M5/M6.

## Design

### Isolation and identity

Export the verified tag with git archive into an ignored build directory.
Use separate build and import roots per SDK. Build the standalone viewer
from [production-baseline.cpp](production-baseline.cpp) against each SDK.
Before sampling, check the mapped QMarkdown and Qt library paths, runtime
version, actual scene graph API, platform, screen mode, compositor scale,
effective DPR (1.25), viewport and resolved font families and sizes.
Reject mismatches. Record the host, GPU, driver, build flags and session
settings so the same protocol can be repeated. Leave desktop settings intact.

Reuse workload() from the tag's tests/benchmark.cpp. Pin byte lengths and
SHA-256 digests against that implementation, including padding and final
newlines. Run serially on an idle desktop with builds and captures stopped.
For each cell and process mode discard two fresh warmup processes from
statistics and retain ten fresh measured attempts. Keep diagnostic modes
separate from timing modes.

### Process modes

1. Use the released benchmark operations for parse and BlockModel replacement.
   Prepare projected blocks outside the replacement timer. Record model resets
   and reject empty parses. Flush each completed stage as a JSON line.
2. Measure source submission through settled layout in a separate view.
   Process deferred events and recursively polish as in the tag. Require
   positive content height and unchanged height and recursive visual item
   count for three consecutive completed rounds. Record both values.
3. Start with an exposed empty window. Time submission to the first rendered
   frame synchronized with visible document content. Tag the content generation
   during synchronization and timestamp render completion and swap separately.
   Verify the first content frame with an untimed capture. After settling,
   move down in 60 steps of 12 logical pixels and retrace them, clamping
   travel to the available range. Report swap intervals by direction.
4. In a fresh settled view drive a triangular trajectory from elapsed monotonic
   time at 720 logical pixels/s, reversing at the lesser of 720 pixels and
   maximum scroll. Warm for two seconds and measure the next five seconds.
   Use the presentation observer below.
5. Repeat initial load and both traversal directions with test-only probes
   in a separate instrumented export. Count raster calls and CPU elapsed
   time, upload requests and requested bytes at the raster and texture
   submission sites. Check probe totals against a controlled redraw.
   Report GPU transfer time as unavailable without device timestamps.
   Count visual descendants including the view at settlement, turnaround
   and return outside timed paths. Report deltas and process peak RSS
   (Linux ru_maxrss in KiB) per mode, distinguishing diagnostic memory.

### Presentation and validation

Adapt the [Wayland observer](demonstrator/performance-experiment/native.cpp)
to the Qt window's native surface. Assign a serial per rendered frame and
request feedback before the corresponding surface commit. Keep callback
storage alive through a bounded 500 ms drain. Record clock ID, serial,
swap timestamp, presentation timestamp, refresh period, sequence and
presented, discarded or missing outcome. Check protocol traces against
render serials and commits separately for each Qt/API pair, including
unrelated surface commits. Reject ambiguous associations.

Select frames by submission in the five-second window. Compute intervals
between successive presentations in compositor time, retaining gaps.
Report sample counts, nearest-rank median, p95, p99, maximum, fractions
within 1.1 and 2 refresh periods and count strictly over 100 ms per run.
Use the reported refresh period, flag zero periods and report any fallback
to verified display frequency separately. Keep application swaps separate.
Do not pool runs or substitute swaps for missing feedback.

A Python supervisor enforces 180 seconds per process, terminates timed-out
process groups and preserves stdout, stderr and exit status independently
of emitted rows. Distinguish timeout, signal, nonzero exit, malformed or
incomplete output and clean completion. Continue after every failure,
including Qt 6.8 Vulkan shutdown crashes. Validate unique attempts, identity,
stage coverage, finite values and frame accounting. Summarize distributions
across successful attempts with denominators and list all gaps. Never
silently replace a failed attempt.

## Tasks and acceptance order

- [x] R1–R4. Build isolated targets and implement the viewer, supervisor,
  probes and validator. First run automated fixture, percentile, timeout,
  partial output, crash-after-output and missing coverage tests.
- [x] R1–R3. Smoke a small fixture on all four desktop combinations and
  check identity and clean exit.
- [ ] R3–R4. Independently verify first content, frame association and
  raster/upload counters. Flag any unverified metric.
- [x] R1–R4. Stop at the amended sample and validate retained reports.
  Preserve raw files under ignored build directories.
- [x] R4–R5. Run `task check`, `python3 scripts/check-storage.py` and
  `git diff --check` in order. Add concise results, reproduction commands,
  retained disk use and open gates to [verification.md](verification.md).

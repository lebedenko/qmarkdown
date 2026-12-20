# QMarkdown 1.18.0 desktop baseline — 2026-12-20 to 2026-12-21

The [amended M1 protocol](m1-desktop.md) retains **489 valid measured
processes**. The owner stopped further legacy sampling after repeated
Hyprland unresponsive-window prompts during synchronous 1 MiB work.
The reference represents this workstation. Desktop interruptions limit
confidence in the timings, especially the long cases.

## Reference and method

- Tag `v1.18.0` at `b22d519`, Release, shared, math and syntax backend off.
  Native Wayland on Hyprland, eDP-1, 2560 × 1600 at 240.001 Hz, scale and
  effective DPR 1.25, viewport 480 × 640. DejaVu Sans and DejaVu Sans Mono
  resolved at the released benchmark's 16-pixel size.
- OpenGL used Intel RPL-S graphics with Mesa 26.3.2. Vulkan used the NVIDIA
  RTX 4080 Laptop GPU (Qt reported 620.340.128). API comparisons also change
  hardware. Exact Qt runtime, module path, fixture digest, fonts, geometry
  and backend were checked per accepted process.
- Each group used two warmups then ten measured fresh processes, serially.
  Tables give nearest-rank medians of clean, complete measured runs. A dash
  means no accepted value. Qt 6.12 Vulkan at 1 MiB has nine traversals.
  Other populated groups have ten samples. Times are milliseconds.
- Model replacement excludes projection. Hidden-window layout includes
  source submission and three stable polish rounds. First render uses
  afterRendering following synchronization with positive content height.
  It is a proxy for visible content. Separate captures showed document text
  after settlement, with abnormal colors on Qt 6.8 Vulkan. They do not
  establish the exact first frame's pixels. RSS is process peak in GiB.

| Input | Qt / API | Parse | Replace | Layout | Items | Layout RSS | First render | Traversal RSS | Forward / reverse p95 swaps |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mixed 100 KiB | 6.8 GL | 9.79 | 1.85 | 1313 | 32812 | 0.64 | 971 | 0.76 | 9.10 / 8.74 |
| | 6.8 Vulkan | 9.53 | 1.80 | — | — | — | 968 | 0.83 | 9.10 / 9.20 |
| | 6.12 GL | 9.70 | 1.81 | 1366 | 32812 | 0.66 | 1042 | 0.77 | 8.78 / 8.06 |
| | 6.12 Vulkan | 9.27 | 1.68 | 1446 | 32812 | 0.62 | 1112 | 0.85 | 8.66 / 6.06 |
| Dense 10 KiB | 6.8 GL | 4.87 | 0.018 | 119 | 10 | 0.25 | 39.7 | 0.26 | 4.42 / 4.37 |
| | 6.8 Vulkan | 4.51 | 0.019 | — | — | — | 53.4 | 0.28 | 4.45 / 4.48 |
| | 6.12 GL | 4.41 | 0.021 | 118 | 10 | 0.25 | 41.9 | 0.26 | 4.43 / 4.35 |
| | 6.12 Vulkan | 4.77 | 0.019 | 118 | 10 | 0.21 | 57.8 | 0.28 | 4.47 / 4.47 |
| Mixed 1 MiB | 6.8 GL | 38.91 | 11.08 | 20265 | 336190 | 4.39 | 17143 | 5.50 | 54.91 / 52.73 |
| | 6.8 Vulkan | 36.99 | 10.44 | — | — | — | 20501 | 6.18 | 81.23 / 80.17 |
| | 6.12 GL | 37.47 | 10.11 | 22378 | 336190 | 4.48 | 18528 | 5.66 | 54.02 / 52.35 |
| | 6.12 Vulkan | 37.87 | 10.31 | 22418 | 336190 | 4.45 | 29624 | 6.41 | 78.65 / 77.71 |

## Sustained motion and diagnostics

Five measured seconds after two warmup seconds at 720 logical pixels/s.
Interval percentiles and compliance are medians across runs. Max is the
largest observed presentation gap. No accepted run had missing feedback
or stalls above 100 ms. Qt 6.12 OpenGL mixed had up to 681 discards in
one measured run. Retain this caveat when comparing compositor intervals.

| Input | Qt / API | Presentation median / p95 / p99 / max | Within 1.1 / 2 periods (%) | Swap p95 | Initial paint ms / upload requests |
|---|---|---|---|---:|---|
| Mixed 100 KiB | 6.8 GL | 4.167 / 4.169 / 4.169 / 8.336 | 100 / 100 | 5.110 | 38.48 / 2230 |
| | 6.8 Vulkan | 8.333 / 8.335 / 12.500 / 16.666 | 25.5 / 65.9 | 9.536 | 38.69 / 2230 |
| | 6.12 GL | 4.167 / 4.169 / 8.334 / 37.499 | 96.3 / 98.3 | 5.546 | 37.67 / 2230 |
| | 6.12 Vulkan | 8.333 / 12.500 / 12.502 / 25.001 | 25.9 / 64.7 | 10.649 | 37.89 / 2230 |
| Dense 10 KiB | 6.8 GL | 4.167 / 4.168 / 4.169 / 8.335 | 100 / 100 | 4.428 | 6.49 / 4 |
| | 6.8 Vulkan | 4.167 / 4.168 / 8.334 / 16.667 | 97.3 / 98.6 | 6.035 | 6.58 / 4 |
| | 6.12 GL | 4.167 / 4.168 / 4.169 / 16.668 | 99.2 / 99.5 | 4.449 | 5.92 / 4 |
| | 6.12 Vulkan | 4.167 / 4.168 / 4.169 / 12.501 | 99.8 / 99.9 | 4.522 | 6.26 / 4 |

Separate diagnostic builds timed formatted-text surface paint calls and
counted scene-wide QRhi upload requests and payload bytes.
Median visual item counts stayed constant across both traversals. The mixed
case recorded 2,224 initial paints and 556 in the forward phase (47,093,200
requested bytes). Dense recorded four and one respectively (5,929,000
forward bytes). The forward phase includes an extra settling draw. Both
reverse phases had median zero paints and zero requested bytes. GPU transfer
duration is unknown. Controlled redraws produced five paints and five
requests totaling 423,500 bytes per configuration. Wayland traces matched
4,536 viewer requests to buffer commits across the four smoke traces,
excluding the driver's own feedback objects.

## Failures and exclusions

Of 624 started processes including warmups, 35 Qt 6.8 Vulkan layout
processes ended with SIGSEGV and one timed out at 180 seconds after
emitting results. All three layout groups on that configuration lack clean
samples. One 100 KiB Qt 6.12 OpenGL motion warmup had all 1,147 frames
discarded. The final Qt 6.12 Vulkan 1 MiB traversal was stopped after the
first render and swap. Its exit status was not recorded. These 38 attempts
remain separate. The 96 planned 1 MiB motion and probe attempts were
omitted by amendment. No exhaustive baseline or 2.0 qualification is claimed.

## Reproduction

From the repository root with exact SDKs in `build/qt-6.8.0` and
`build/qt-6.12.0`, CMake, Ninja, Qt private headers, Wayland development
files, wayland-scanner and system presentation-time XML installed, use
fresh output names. Desktop commands open real windows. The revised
matrix skips 1 MiB visual workloads. Run on an idle dedicated desktop.
Inspect captures separately. Validation returns nonzero for any gap.

```sh
d=specs/073-rendering-architecture/desktop
python3 "$d/build.py"
python3 "$d/test_desktop.py"
python3 "$d/runner.py" smoke new-smoke
python3 "$d/validate.py" smoke new-smoke
python3 "$d/runner.py" diagnose new-diagnostics
python3 "$d/validate.py" diagnose new-diagnostics
python3 "$d/runner.py" matrix new-matrix
python3 "$d/validate.py" matrix new-matrix
```

To recheck the existing reference without opening windows, run
`python3 specs/073-rendering-architecture/desktop/validate.py retained reference`.
This includes the original large layout and traversal samples and writes
`build/m1/reference/retained-summary.json` with group distributions,
denominators, failures and omissions. Raw data and builds stay local.

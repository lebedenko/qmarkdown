# Actual verification

## M5.51A Thread CPU clock reliability — 2026-12-25

Before collection the 17,962-byte decomposition.log matched its SHA-256
below. Paced, matched, stability and matched repeat each replayed byte
for byte against both retained reports. The outer sandbox denied
Bubblewrap network namespace setup. The isolated runner then ran outside
that sandbox with the existing private devices and owner permissions.

The [one diagnostic](m5.51.md#r2-thread-cpu-clock-reliability-on-2026-12-25)
ran without competing verification, retries or replacements. Calibration
recorded seven equal adjacent pairs and no regressions. All 480 warmup
and 1,169 measured triplets passed. Both independent reports matched
byte for byte. The original cause remains unresolved. No full
decomposition or native collection ran.

| Ignored file in build/m551 | Bytes | SHA-256 |
|---|---:|---|
| clock-check.log | 960,234 | `89d935c2a0d679029ea9b17b41d05081d084e6bf2709d9667c9659f4fe7ff5c6` |
| clock-check-one.json and clock-check-two.json | 43,241 each | `d095c04b8e2ecb8ab5c21e4f2e223c9376f453652bcd72ebdfd92893087e1d0e` |

All three files have mode 0600 under mode 0700 build/m551, now 85 MiB.
Focused tests passed 45/45, qualification 487/487 and desktop 5/5.
A synthetic tie in a forked child preserved both samples after reap.
Interruption and overwrite checks passed. GCC C11 -O2 -Wall -Wextra
-Werror, shell syntax, Ruff lint and format (215 files), documentation,
storage, whitespace and task check passed.

## M5.51A Baseline CPU variability and workload decomposition — 2026-12-25

Matched, stability and matched repeat independently reproduced both
retained reports byte for byte before collection. Their hashes are
recorded below. All 288 window-level historical pair differences
reconciled to child user, child system and observer CPU.

The single [decomposition attempt](m5.51.md#r2-workload-decomposition-on-2026-12-25)
stopped in excluded block zero at the midpoint ordering assertion.
The parent then failed its expected stop check. No competing verification
ran during collection. Bubblewrap ran outside the outer sandbox after
the latter denied namespace setup. No native execution or second attempt
occurred. Replay rejected the partial log with "interrupted arm".
Neither decomposition-one.json nor decomposition-two.json was produced.

| Ignored file under build/m551 | SHA-256 |
|---|---|
| decomposition.log (partial, 17,962 bytes) | `8e0d621dbac9a1ca1f43db8c82805a883a52053888ac024d750bda1df19eb0b7` |

Mode 0600 under mode 0700 build/m551, 84 MiB retained. The revised
failure path did not run against real samples. A simulated child exit
with stubbed fork and wait4 preserved both the preceding sample and
the tied clock before exiting with status 1. A separate serialization
check confirmed the old six-field format. Focused tests
passed 38/38, qualification 482/482 and desktop 5/5. Interruption checks,
GCC C11 -O2 -Wall -Wextra -Werror, shell syntax and Ruff lint and format
(213 files) passed. Documentation, storage, whitespace and task check
(99 tests) passed.

## M5.51A Matched repeat — 2026-12-25

Both historical replays matched their retained reports before collection
and after sharing the grouping code. The [offline repeat](m5.51.md#r2-matched-repeat-on-2026-12-25)
completed once with 100 unique children, 25 selective candidates and
164,900 updates, including the excluded block. No competing checks ran
during collection. Both independent reports matched byte for byte.
Both CPU comparisons failed in both windows. Reopen baseline stability.
No native work occurred.

| Ignored file under build/m551 | SHA-256 |
|---|---|
| matched-repeat.log | `6ac13ebd354dda36ad4ba9680f5570a897206c374a2ffb7dc5c3c1e927be1e00` |
| matched-repeat-one.json and matched-repeat-two.json | `c8c3141c9a9cddad2877915794327be935f37716b3c8a03d5fba0048f27b87aa` |

The outer sandbox blocked Bubblewrap namespace setup and private Wayland
fixture discovery. The device-free wrapper and full suites ran outside it.
Focused tests passed 33/33, qualification 475/475 and desktop 5/5.
Both interruption paths, GCC C11 -O2 -Wall -Wextra -Werror, shell syntax,
Ruff lint and formatting (210 files) passed. All paired CPU contributions
reconciled. The three files have mode 0600 under mode 0700 build/m551
(84 MiB retained). Documentation, storage, whitespace and task check
(99 tests) passed.

## M5.51A Baseline CPU stability and workload attribution — 2026-12-25

The [offline investigation](m5.51.md#r2-baseline-cpu-stability-on-2026-12-25)
first reproduced the historical matched report byte for byte. The outer
sandbox denied Bubblewrap network namespace setup. The isolated wrapper
ran outside that sandbox, retaining device isolation and owner-only files.
One excluded and 24 measured blocks completed sequentially with 100 unique
children, 164,900 updates and 82,450 sampled updates. Both controls passed.
Two independent replays agreed byte for byte. No native run occurred.

| Ignored file under build/m551 | SHA-256 |
|---|---|
| stability.log | `6813e6b26fd6e7a31cad5d0a5028770dd35a6e844859f6989e066c1a61140be6` |
| stability-one.json and stability-two.json | `65c78d6a75b636d5ce21accd7eae2139b6b9d68011b82905bd310273d0f33303` |

Focused tests passed 30/30, qualification 472/472 and desktop 5/5.
The original paced replay also matched exactly. Both interruption paths,
GCC C11 -O2 -Wall -Wextra -Werror, runner syntax and Ruff lint and
formatting for 210 files passed. Documentation, storage, whitespace and
task check (99 tests) passed. Retained build/m551 uses 81 MiB.

## M5.51A Fixed observer interference and baseline variability — 2026-12-25

The [matched controls](m5.51.md#r2-matched-no-mapping-controls-on-2026-12-25)
completed in owner-only device-free Bubblewrap. The outer sandbox blocked
namespace setup, so the isolated wrappers ran outside that sandbox.
All 100 unique children completed sequentially, including the four
excluded arms. Both replays authenticated the clock and agreed byte for
byte. Both CPU screens failed on individual increases. Baseline
repeatability remains open. No native run took place.

| Owner-only file in ignored build/m551 | SHA-256 |
|---|---|
| matched.log | `ec8a52fde9df67cc167b93340bfb5be1742df5fcd37eb90539fd47bbe42e2d23` |
| matched-one.json and matched-two.json | `d644a8e38e06ce31b66374e90d6cd9693d92554a01d1ec8dda6a5cde2c181d9a` |

Focused tests passed 26/26. Complete qualification and desktop suites
passed. Both interruption paths and original full and selective probes
passed with GCC C11 -O2 -Wall -Wextra -Werror. Replaying the original
110-arm paced log reproduced its retained report exactly. Ruff lint
and formatting passed for 208 files. Runner syntax, documentation,
storage, whitespace and task check (99 tests) passed. Ignored
build/m551 used 72 MiB.

## M5.51A Paced selective observation — 2026-12-25

The [paced diagnostic](m5.51.md#r2-paced-selective-observation-on-2026-12-25)
completed after explicit owner approval for isolated offline fixtures
outside the outer sandbox. Both interruption cases passed. All 110 arms
ran in device-free Bubblewrap. The original full and selective commands
also passed their analyzers. No desktop access, live measurement or
system policy changes occurred.

The two observation reports matched byte for byte. All mapping evidence
reconciled and no update missed its deadline. Only sparse passed all
limits. The control reached +12.98% measured CPU in one pair, so fixed
interference needs investigation before advancing. Native work stays
blocked.

| Owner-only file in ignored build/m551 | SHA-256 |
|---|---|
| paced.log | `4045848178d9fca5e29391672c5429cdb89b01b5717a8b54dc2da52e9115bb6b` |
| paced-one.json and paced-two.json | `df06206cf4eaadedd2a17dbead29b2d12bc5eb10ec8c32a6a6ddbf497504d06c` |

M5.49 authentication and the 480/1,169 split passed. Focused tests
20/20, qualification 462/462 and desktop 5/5 passed. Ruff lint and
format passed for 206 files. Both C sources compiled with GCC C11,
-O2 -Wall -Wextra -Werror. The previous two log hashes and analyzer
results matched. Runner syntax, documentation, storage, whitespace and
task check (99 tests) passed. Ignored build/m551 used 70 MiB, including
the separate paced-test inputs and reports used for analysis tests.

## M5.51A Supervised observer qualification — 2026-12-25

**Blocked before pilot review.** The [offline record](m5.51.md) covers
the denied child map_files opens, incomplete native monitoring and CPU
coverage, unsupported recorder paths and conditional owner procedure.
The isolated startup fixture passed. Both compositor closures and the
corrected guests replayed successfully. The 22-arm synthetic rehearsal
and expanded 1,200-frame fixture passed. Two reports matched SHA-256
`5fa256cf32b9cb03411d3b2e2fd64490ddab75395020daadb0cdeeda44dcefb1`.
Focused 25/25, qualification 455/455 and desktop 5/5 passed. Ruff lint
and format passed for 199 files. Shell and Lua syntax passed. All four
live commands refused execution. Documentation, storage, whitespace and
task check (99 tests) passed. No native authorization or measurement.

The [R2 owner-permission investigation](m5.51.md#r2-follow-up-on-2026-12-25)
produced ten identical controlled runs. The held descriptor and inherited
events identified direct, newly executable and short-lived mappings.
Separate snapshots confirmed execute removal and unmap with zero records
for either operation. Complete mapping lifetime evidence remains blocked.

The [owner-only syscall diagnostic](m5.51.md#r2-syscall-observation-on-2026-12-25)
validated 15,360 entry and exit pairs, including permission removal,
replacement, unmap and failed changes. Across ten alternating pairs the
median traced-to-baseline ratio was 16.43× elapsed and 13.88× combined
CPU. Full syscall tracing is unsuitable for this fixture. Native overhead
remains unknown and pilot execution stays blocked.

The [selective syscall comparison](m5.51.md#r2-selective-syscall-observation-on-2026-12-25)
validated 36,864 selected calls in 24 isolated children. In 12 mixed
triples, selective observation had a median combined CPU ratio of 0.236×
relative to full tracing and 6.90× relative to baseline. The mapping-only
loop showed no consistent improvement over full tracing. The original
command and 13 focused tests passed. R2 remains open.

## M5.50 Native observer preparation — 2026-12-24

**Native work blocked on isolation.** The [runbook and results](m5.50.md)
record the independent user-environment import hook, remaining mapping,
event, CPU and environmental prerequisites, artifact hashes and commands.
No live inspection, graphics access, acquisition or benchmarking occurred.
C remains the reference and M5.1 remains failed.

Both 176-entry compositor closures matched M5.49 using private systemd
and udev. Both retained recorder streams resolved 1,201 measured
primaries each. The separate historical protocol and corrected guest
checks passed. The mock completed 22 fresh arms, ten measured pairs
and a separate interrupted run. Both independent reports matched
SHA-256 `70e0f991749f07391baadd3abb407ad7fcc21caf28e9d266129068c21738a007`.
Ignored build/m550 uses 128 MiB including the earlier draft rehearsal.

Focused 14/14, qualification 444/444 and desktop 5/5 passed. Ruff lint
and format passed for 191 files. Shell and Lua syntax, documentation,
storage, whitespace and task check passed. No native authorization.

## M5.49 Matched observer controls — 2026-12-24

**Offline acceptance passed.** See [M5.49](m5.49.md) for reproduction,
the complete hash manifest, workload envelope and limitations. Both
corrected Release arms passed the ABI, private loader and ownership
contracts, 12 surface tests and 489 schedules with zero violations.
Separate ASan and UBSan diagnostics passed. U had no recorder insertions.
The M5.48 chain and pinned C binaries validated before building.

| Release artifact | SHA-256 |
|---|---|
| U Hyprland | `db2f76566269cc6b94b4a512694ae9cd4dff3679658bd77d4c2f63c4a3102213` |
| U Aquamarine | `1293c72ed2fac6815f71846fc2a91b0ce2499fe4e71b3dcaa9c4030a07f5541e` |
| I Hyprland | `3a09179abf6b7b221f5986a10790a5cd9f08a534635ae883278948b19b49ab8f` |
| I Aquamarine | `70a061ac328d196740d66a36d7fd4731fd257d7cbe6368fac722df7b54b83806` |
| Both replay reports | `344c3b7a4c684cf9e8c9ac6bcee96e67675ee33d9e8ea368e23348040cc624c6` |

Peak synthetic occupancy was 60,455 dispatch and 3,454 worker records.
The enforced maxima of 439,880 and 14,496 fit 32 and 4 MiB respectively.
Exact physical boundaries passed and single-record excesses failed
closed. Each synthetic process resolved 1,201 measured primaries.
Zero sequences still prevent hardware refresh attribution. The strict
synthetic reader does not establish native ordering or traffic bounds.

Focused 13/13, qualification 430/430, desktop 5/5, Ruff lint and format
(183 files), shell syntax, docs, storage, whitespace and `task check`
(99 tests) passed. Independent replays matched byte for byte. Retained
`build/m549/` uses 6.4 GiB. C remains the reference and M5.1 remains
failed. No live runs or overhead measurements occurred. Native session
preparation and execution require separate approval.

## M5.48 Presentation measurement readiness — 2026-12-24

**Native timing blocked.** The [readiness matrix and reproduction
commands](m5.48.md) separate guest attribution from native identity,
refresh, accuracy and cost. No acquisition, builds, desktop changes or
overhead measurements occurred. C remains the reference, M5.1 failed.

The frozen readers matched both 53-file M5.26 trees, M5.30 policy,
M5.31 Intel evidence and M5.32 association reports. The M5.46 manifest,
image, private dependencies, source trees, linked profiles and earlier
chain matched. M5.43 and M5.45 reproduced their unchanged failures at
214 and 39. All four [M5.47 capture sets](qualification/m548/pins.py)
matched their serial, sidecar and paired report pins and fresh decodes.

Sync and queue each had six commits carrying 12 presented requests,
four replaced and two withdrawn. One rejection each preceded 24 and
22 tracked completions including 18 and 16 without new application
presentations. Zero and 13 early redispatches reconciled. All 46 public
sequences were zero, with no clock substitution. Seven-word receipt
matched throughout. No same-run Qt and Intel join or 100/148/350 ns
accuracy guarantee follows. Observed dispatch occupancy was 1069 and
1055 of 2559 slots. The 1,684-transaction queued projection requires
2,047,936 raw bytes even for a subset of probes. No safe upper bound
or matched disabled control exists. Prepare matched builds and offline
capacity checks next, subject to separate approval.

Preparation and two fresh isolated replays passed. Ignored build/m548
retains 86,016 allocated bytes. SHA-256 values follow.

- Manifest `b5d7ec696ceccc6a3208fbf92b7c87ceb93982a98faaff2ac61a8c7a3839bda7`
- Both reports `db71984002db0021a1537fd69cc1a63b00e5c363a1a82e826a34f71d9ed621e7`

Focused tests passed 12/12, qualification 421/421 and desktop 5/5.
Ruff lint and formatting passed across 174 files. Wrapper syntax passed.
Documentation, storage, `git diff --check` and `task check` (99 tests) passed.

## M5.47 Isolated runtime attribution revalidation — 2026-12-24

### Offline gates

The [approved procedure](m5.47.md) used the retained builds and fresh
temporary overlays. Bubblewrap required namespace access outside the
command sandbox. Both independent assemblies reproduced the approved
manifest and image. The recovered kernel, private dependencies, linked
profiles and 65 manifest inputs matched. The original M5.43 missing
dispatch through destruction at 214 and M5.45 live terminal at 39
reproduced independently. All 26 contract scenarios, socket fixtures,
DRM, ASan, UBSan, isolated TSan and both 489-schedule replays passed.
The compatibility matrix passed 853 baseline and 854 modified tests
against each library. ABI layouts matched with 10,914 retained symbols
and 47 additions. Both offline report pairs matched byte for byte.

### Supervised captures

Each invocation used the pinned command, fresh nonce and separate
destination under `build/m546/`. The wrapper exposed only loopback and
private devices. Each complete capture passed seal, identity, PID and
writer checks, atomic virtio DRM, llvmpipe, transcript, linked coverage
and recorder integrity checks. Both reports matched a separate offline
decode. The normal client recorded 12 presentations and four discards.
Withdrawal client records 5–6 requested feedback 11 and 12 on surface 3,
7 committed, 8 flushed, 9 acknowledged two pending, 10–11 withdrew and
closed. Timestamp accuracy remains unproven.

| Case | Compositor / withdrawal / normal PIDs | Raw | Encoded | Framing | Existing | Serial bytes |
|---|---|---:|---:|---:|---:|---:|
| Reference | 119 / 136 / 151 | 12288 | 16384 | 392 | 71870 | 88646 |
| Fallback | 117 / 143 / 150 | 196608 | 262144 | 548 | 86699 | 349391 |
| Sync | 119 / 146 / 152 | 196608 | 262144 | 548 | 94181 | 356873 |
| Queue | 119 / 145 / 151 | 196608 | 262144 | 548 | 94360 | 357052 |

The combined stdout and stderr cap held during supervision. Serial bytes
exclude stderr. Both controls passed with unproven attribution and payload.
Reference used the baseline pair and client lanes only. Coverage lines
127/141/113 counted 26/25/0. Fallback loaded baseline Aquamarine under
the modified compositor. Lines 191/212 counted 25/24, with zero tracking
or queue hits and an empty worker lane.

### Physical withdrawal review

- Fallback (321 dispatch records). PEER 3 bound PID 143 to connection
  94641869901440 generation 1. SURF 12 identified 94641888255664.
  Empty commit/application 15/18 preceded attachment 20–21 of buffer
  94641890379920. MAKE/FBRQ 22–25 identified resources 94641867028096
  and 94641867102544 in wire order. Commit 27, links 28–29, application
  32 and LIVE 34–35 joined both to content 94641887230560. Role and
  mapping were zero at 13, 14, 19, 26, 33 and 45. DOWN 40 preceded
  DISC 41–42 and REAP 43–44 in wire order. DEST 46 and GONE 47
  closed the lifetime before pointer reuse by generation 2 at 48.
- Sync (1069 dispatch records). PEER 32 bound PID 146 to connection
  94705821796544 generation 1. SURF 148 identified 94705821405376.
  Empty commit/application 151/154 preceded attachment 156–157 of
  94705823113760. MAKE/FBRQ 158–161 identified 94705821407488 and
  94705800748752. Commit 163, links 164–165, application 168 and LIVE
  170–171 joined both to content 94705821367600. Role and mapping were
  zero at 149, 150, 155, 162, 169 and 239. DOWN 234 preceded DISC
  235–236 and REAP 237–238 in wire order. DEST 240 and GONE 241 closed
  the lifetime before generation 2 at 242.
- Queue (1055 dispatch records). PEER 33 bound PID 145 to connection
  94671514168400 generation 1. SURF 92 identified 94671498613184.
  Empty commit/application 95/98 preceded attachment 100–101 of
  94671514016112. MAKE/FBRQ 102–105 identified 94671514467312 and
  94671493378032. Commit 107, links 108–109, application 112 and LIVE
  114–115 joined both to content 94671513450320. Role and mapping were
  zero at 93, 94, 99, 106, 113 and 184. DOWN 179 preceded DISC 180–181
  and REAP 182–183 in wire order. DEST 185 and GONE 186 closed the
  lifetime before generation 2 at 190.

All three instrumented paths established dispatch missing in M5.43.
No withdrawal surface changed mapping, acquired a role, drew, was sampled,
joined a batch or entered presentation routing. No live terminal or
presentation attempt occurred, including during teardown. Unlike M5.45,
the only terminal attempts were discards after connection teardown began,
with no delivery and exactly one retirement per resource.

### Tracked submissions

Sync passed with exact attribution and matched payloads. The modified
pair recorded 25 attempts. RJCT 28 rejected registration 1 with matching
receipt and resolution at 29–30. All 24 accepted attempts completed.
Lines 196/212 counted 25/24. No compatibility, queue, retry or early
completion path appeared. On surfaces 652835028993 and 652835028994,
commits 1, 3 and 4 each presented two requests. In that order the
buffer/batch/attempt triples were 413/437/13, 587/614/17, 730/739/20,
834/844/22, 912/925/23 and 977/986/24. Each registration and flip
matched its attempt. Four requests were replaced before submission and
two withdrawn, accounting for all 18.

Queue passed with exact attribution and matched payloads. The modified
pair entered tracked queue 23 times. RJCT 28 and receipt/resolution
29–30 rejected registration 1. Registrations 2–23 each had a successful
worker ioctl and matching result. All 22 accepted submissions completed
(lines 175 and 237 each counted 22). No retry or compatibility fallback
appeared. Thirteen early flips replayed with the original token and slot.
For example, records 455–460 show token 12 arriving early, worker success
and redispatch, followed by lookup 461, retirement 465 and callback 468.
On surfaces 648540061697 and 648540061698 the same commit pattern yielded
407/435/12, 560/587/15, 696/719/18, 816/826/20, 895/908/21 and 961/970/22.
Each queued pair matched its registration and flip. All 18 requests closed
with 12 presentations, four replacements and two withdrawals.

Both tracked decodes verified applied content, batch membership, framebuffer
lineage, controller, flip, callback and payload ownership. These observations
do not establish clock accuracy or performance.

### Retained evidence

SHA-256 values below cover original serial, canonical sidecar and both
identical reports. The four capture directories occupy 100, 356, 372
and 372 KiB respectively within the retained 11 GiB M5.46 tree.
Ignored M5.47 diagnostics occupy less than 1 MiB.

| Case | File | SHA-256 |
|---|---|---|
| reference | serial | `675112f438adf71284ce25117af727f4aac21e1ad8f0908061a14b267cefa2eb` |
| reference | capture.json | `20b384902f75b7210f4bc309f53ad2b3f9d63b45005c369570c682d7db27cc8b` |
| reference | one.json and two.json | `3aa3ca2567cc5c0f341da5a0ef2af702debda7bcea6f5dae704ded139a8c95d7` |
| fallback | serial | `fd54d29f66c09c602c13103de00a11d1e805c070031e22a8b5526f6fd9e879a9` |
| fallback | capture.json | `7da5840e76573e4e784394dc11a1b6c3dd9ea36b200bd41893db9b8cbb200d66` |
| fallback | one.json and two.json | `3359d6a3beae74f02d4637e963c9878e2b234ae88d42add97841bbc3bc765b93` |
| sync | serial | `6230ee32b241d2c784e5aef46c7be8651b451133e1aa2831940c4bdc183afc54` |
| sync | capture.json | `4534213c0ac227ff9461a4ceda0349dab89e93af0d103a9d776af98c176855a0` |
| sync | one.json and two.json | `95c4221a682e422640795eaf12d7afc71a1c62809a3dde131b5687b86a3b4d3f` |
| queue | serial | `a16c31c27284bc7dc982c6e5479812a572808d6ecdbf30dbce081f8d6cf5ca17` |
| queue | capture.json | `a30fdb5df45d080213fc546c25556d64d37e63f75969b2cdb00d50a53d8a5f2e` |
| queue | one.json and two.json | `68464625e6a77af2eacf0899100419dc453a04c1e9eb4d64fd2433783f5b12bd` |

Postflight historical replay, 37 host inventory entries, 65 guest inputs,
both profiles and both approved hashes passed. The focused suite passed
49 tests, qualification 409 and desktop five. Ruff lint and formatting
passed across 43 files. Documentation, storage and whitespace checks
passed, as did all 99 tests in `task check`.

**M5.47 passed.** All four authorizations were consumed in order without
retries. Reference C, failed M5.1, M5.26 uncertainty and M5.30 timestamp
policy remain unchanged. M5.48 may assess measurement readiness subject
to separate approval.

## M5.46 Unmapped withdrawal and offline preparation — 2026-12-24

**M5.46 passed offline.** The [procedure and proposed handoff](m5.46.md)
require separate M5.47 approval before runtime validation. No guest
boot, host graphics, physical devices, timing, overhead, system
installation, production changes or publication were involved.

### Historical and offline results

- The M5.43 sync capture still lacks withdrawal dispatch before destruction
  at record 214. Both M5.45 report pairs replayed byte for byte. Reference
  passed. Fallback remained insufficiently evidenced. The prefix through
  record 38 lacked closure. Record 39 first rejected a live terminal.
  Presentation attempts at 41 and 44 and retirements at 45–46 preceded
  teardown at 49. The historical readers used fresh coverage scratch space
  while preserving original profile paths. All 26 M5.41 scenarios and
  earlier retained evidence passed their replay checks.
- Rootless Bubblewrap required namespace access outside the command
  sandbox. The generated withdrawal client succeeded without an XDG global
  or frame callback in both forced destruction orders. Immediate disconnect,
  mapped XDG, early sync output, presentation, discard and failed round trip
  failed their respective gates as expected. The socket peer models state
  application. Actual compositor runtime behavior remains unverified.
- Sync and queue each returned exact attribution, matched payloads and
  unproven timestamp accuracy for 12 presentations, four replacements and
  two withdrawals. Queue included teardown-only discards. Reuse, role,
  mapping, application, rendering, routing, lifetime and ownership mutations
  passed. The exporter encoded 196,608 raw bytes into 262,144 bytes.
  All five independent budget checks passed, including 16 KiB framing,
  240 KiB existing evidence and 512 KiB combined supervisor output.
- All four compatibility pairs passed with 853 baseline or 854 modified
  consumer tests per library. ABI layouts agreed, 10,914 symbols remained
  and 47 were added. DRM regression, ASan, UBSan and isolated TSan passed.
  Both native replays matched with zero violations across 478 source and
  11 injected schedules. Both pairs of offline reports were byte-identical.
- After correcting an inherited reference test to use the new decoder,
  43 focused, 403 qualification and five desktop tests passed. Ruff lint
  and formatting, documentation, storage, whitespace and `task check` passed.

### Replacement image and dependency pins

Two fresh staging directories produced the same canonical manifest and
archive. All 65 input hashes matched. The manifest lists 531 guest files.
Ignored `build/m546/` occupies 11 GiB including the 758,211,072-byte image.
Paths below are relative to that directory, with absolute paths denoting
guest files. The GLib package and kernel were retained local inputs.

| Artifact | SHA-256 |
|---|---|
| `guest.json` | `3f4436040476f2a7b867c6f1aa9fd1e2980745959681fea2d4cbf7930cc20b36` |
| `guest.cpio` | `dba87c1bb51ecba6573a0676a43f2401117eaaf68679c673186545d7dd8f1d64` |
| `deps.json` | `d97f0c97bef7dbd7b2cb571420c483d0f6523d71ae9aa1fadd209fa720c164c3` |
| `manifest.json` | `4ac1dc995d6445109d13beb8354aef1cc1f3f40e33da68e0a8d5158c4a4148a9` |
| `baseline/build.json` | `0f4e3e72f7fee92cc7678c5ec073a7910a37661c7d1c5927c1fa23545af8850d` |
| `modified/build.json` | `0c1e84b8007029e865d98e1c5a66a58d4b005904d7689e9c82e91fd58dccb30a` |
| `compatibility.json` | `61762e99bea78a1e5d83c64ad2cddde8122355e481b7766cb4a70fecc54f68e4` |
| `sanitizers.json` | `5035a3fabd90a317a85aea8c89e4d7b58b5962e6de47a2786bd1fdb1792eb7c1` |
| `replay/one.json` | `5cd4ded9f3eee3921bffb2eafa22780c2364904f2cc54afab1cfc318cf9cdf3a` |
| `sync.json` | `8ca88c91d913af24539e78645e1de8981c52eb24daa9086e9346c52137e6e59a` |
| `queue.json` | `7e85b7076d306153c8b1bf07828b5d6b3ef0dd6a017b3ef73cca75adac7a1cf6` |
| `one.json` | `0ccbf7de61adeed9135d1e6a1aa90be1bd39f798d47dd4e000155be4b2a00e77` |
| `/client` | `1088ef23cddbad72b3cc646c77961b7e3111cde44da526326ea077dfd068b5a2` |
| `/init` | `453c267fe1ed97a77148a0473467623b2928804c6168725ca54b3448b14e369c` |
| `/usr/lib/libsystemd.so.0` | `553cbae24d9260e98ec13531addbb3f3bfd733d43c98ae0c1639ac0411bf5dfc` |
| `/usr/lib/libudev.so.1` | `f0ac554534b1c0157945a6f384c0e66e3c2d07019aa56048c91e016270e0b2bf` |
| `/baseline/Hyprland` | `61642fe794f6a24ae6f57649dd7cb7d9e1fe56f8917dcfed748774466bb8d29b` |
| `/modified/Hyprland` | `2fc876a64539411a00f0873babd34167c0eac344341ff4de2e2e1bc18b5c636c` |
| `/baseline/libaquamarine.so.15` | `9dcea3cec03f52b83d37f575364defd95ff84b6a6f1e3569db799e587d228289` |
| `/modified/libaquamarine.so.15` | `f81142bfad80f24ed636da8d692629036d9036461a3325c2b924fa6edf461c5f` |
| `glib2-2.90.2-1-x86_64.pkg.tar.zst` | `b395f016a950c9f35a3bc149a2b0828d7c7584ca0d07478fe6fa29eb33a9eba5` |
| `virtio-gpu.ko.zst` | `575c983d83834e364e7aa8fbae35f8ab857f1b4ff62d2bc042d5fc22d2291a49` |
| `virtio_dma_buf.ko.zst` | `ccb70612aff2be2589d5bf98252a41552de4da92bc03209b4b40cb6ffceeed6b` |
| `vmlinuz` | `7bf21cf40f1c5034801d3d3dc807e200d8f02218e48a16b9d386d894ddba94cf` |

All four dry runs retained rootless TCG, four virtual CPUs, 8 GiB RAM,
one single-output virtio GPU and disabled display and networking. The
supervisor limits remain 600 seconds and 512 KiB. Guest configuration
selects llvmpipe and checks atomic DRM. Rendering reference C, failed
M5.1, M5.26 uncertainty and M5.30 timestamp policy remain unchanged.

## M5.45 Isolated runtime attribution revalidation — 2026-12-24

**M5.45 did not pass.** Reference passed. Fallback returned
`insufficiently evidenced` with reason `live terminal`. The [approved
procedure](m5.45.md) stopped after one boot of each control. No retries,
sync or queue boots occurred. Tracked attribution and payloads remain
unverified. No timing or overhead measurement was performed.

### Preconditions and offline checks

The approved M5.44 manifest SHA-256
`8cdf5f5c6f623ce1e79faea265196d4e779e5c875a7ae18727ec37f170153eeb`
and image SHA-256
`58504e7aa9eb32fda9cf20c62ad5853993818e174a34fcb564393c8774f5a8d2`
matched before launch and in both fresh assemblies. All 50 inputs and
the historical host inventory matched. All four destinations were absent.
The host had 32 CPUs, 54 GiB available memory and 266 GiB free storage.
The inspected commands retained rootless TCG, four guest CPUs, 8 GiB RAM,
one virtio GPU, no network or display and the 600-second, 512 KiB limits.

Bubblewrap required namespace access outside the command sandbox. The
initial adapter location added a file to the frozen M5.32 top-level Python
inventory. Moving the new code into its own package restored the exact
inventory before any boot. Revalidation passed historical replay, all
26 contract scenarios, linked profiles, socket and recorder fixtures,
the four compatibility pairs (853 or 854 consumer tests each), ABI,
DRM, ASan, UBSan, isolated TSan and two 489-schedule native replays.
31 focused tests, four adapter tests, 383 qualification tests including
the adapter and five desktop tests passed. Post-run historical revalidation
passed and both guest hashes remained unchanged. Ruff lint and formatting,
documentation, storage, whitespace and `task check` (99 tests) passed.

### Control observations

Both serial seals, sidecars, executable and library pairs, nonce and
writer identities, protocol, coverage and lane integrity checks passed.
Each report pair matched byte for byte and an independent offline decode
reproduced each result. Both guests reported virtio GPU, atomic DRM and
llvmpipe. Both normal clients recorded 68 observations, including 12
presentations and four discards. Both withdrawal clients recorded 11
observations, including flush, acknowledgement with two pending requests,
withdrawal and close. Neither logged a terminal callback.

| Case | Compositor PID | Withdrawal / normal PIDs | Other profile writers | Coordinator line hits |
|---|---:|---|---:|---|
| Reference | 120 | 147 / 153 | 5 | 127 / 141 / 113 = 22 / 21 / 0 |
| Fallback | 120 | 148 / 154 | 5 | 191 / 212 = 21 / 20, 70 / 163 = 0 / 0 |

Reference supplied only client lanes. Attribution, payload and timestamp
accuracy were unproven as required. Fallback recorded 267 dispatch events,
no tracked attempts, no worker records and no overflow. The single encoded
payload met its limit exactly. All sizes below are bytes.

| Case | Raw | Encoded | Framing | Existing | Serial |
|---|---:|---:|---:|---:|---:|
| Reference | 12,288 | 16,384 | 392 | 71,870 | 88,646 |
| Fallback | 196,608 | 262,144 | 548 | 86,697 | 349,389 |

### First non-pass

Fallback generation 1 belonged to PID 148. Dispatch slot 12 created surface
3. Slot 21 attached buffer 12. Slots 22–25 created and attached feedback
IDs 13 and 14. Slots 26–28 committed both. Slots 29–33 queued, scheduled
and applied the buffer with both resources on the same content. This
establishes the compositor dispatch that was missing in M5.43.

The compositor drew that content at 35 and queued it at 36. After the
presentation notification at 38, the first rejected record was **39**
(`SYNC`, output 8). The two `SYNC/KIND/SEND` sequences at 39–41 and
42–44 targeted those same resources. Both retired at 45–46, **before**
the early destruction listener at 49. Surface destruction and late teardown
followed at 51–52. PID 154 joined generation 2 at 53 and reused the surface
pointer and ID at 60. Its later feedback IDs cannot explain these sends.

The round trip established dispatch ordering. It did not prevent presentation
before the server observed disconnect. A send attempt alone cannot establish
client delivery. Conversely, the absence of client callbacks cannot establish
teardown retirement. The evidence rules out counting these two resources
as proven withdrawals. Keep the strict gate and preserve both controls.

### Retained evidence

Ignored storage under `build/m544` used 100 KiB for reference and 356 KiB
for fallback. Diagnostics used 72 KiB in `build/m545`. Both report sizes and hashes apply to each copy individually.

| Case | File | Bytes | SHA-256 |
|---|---|---:|---|
| reference | serial | 88646 | `bc523f28d2d41d7a8733a1000e1241b00166bd1aedbbd761bc4e50487aba8f19` |
| reference | capture.json | 218 | `e1f6dd90226aa335f56b168130bebe669cc92ec84293f67f8d4ce18b6baa028b` |
| reference | one.json and two.json | 2025 | `518b1874fc3eed324a82d3cedcbd443e9587bdcd1fe87085cf7353e0b2334282` |
| fallback | serial | 349389 | `b5e192e6d58b18ac57246b14c407f5a484871a05c2a5b42f818ed025d6f199fa` |
| fallback | capture.json | 217 | `30df04eabadf88948cece1f938ac19e9b20cb408aa765a48f5130597fd994afb` |
| fallback | one.json and two.json | 2658 | `7e9d6143ff84777206b575233b0d552b95e83063ba955bafb0d3cde471ce5936` |

For a separately approved next step, evaluate a withdrawal-only surface
that can apply committed content while remaining ineligible for output
sampling. Require independent proof of application and retirement, and
retain this live-send trace as a negative fixture. Preserve the normal
presentation workload, rendering reference C, the M5.1 failure, M5.26
uncertainty constraints and M5.30 timestamp policy.

## M5.44 Withdrawal attribution correction and offline preparation — 2026-12-24

**Offline acceptance passed.** The [runbook](m5.44.md) covers reproduction
and the proposed M5.45 handoff. No guest boot, host graphics interaction,
physical device test, measurement, installation or publication occurred.

### Historical evidence and dependencies

The M5.42 manifest and image still match the [M5.43 pins](m5.43.md).
All three M5.43 serial captures, sidecars and both reports per capture
matched their original hashes. Replay reproduced the passing controls and
insufficient sync evidence. Dispatch record 214 destroyed the surface after
the initial empty commit. No buffer attachment, feedback request or buffered
commit for PID 169 preceded destruction. Reuse by PID 179 at records 308
and 376–377 cannot establish receipt. Queue remains unobserved.

The original GLib package and private prefix passed inventory checks.
The recovered 6.18.70 kernel and both modules matched the hashes below
in M5.43. Initial historical validation detected additional systemd and
udev drift. The wrapper recovered both libraries from M5.39 and verified
them before private read-only binding. Replacement and historical build
closures, source reconstruction, linked coverage, earlier capture replays
and all 26 M5.41 contract scenarios passed.

### Offline observations

- Both library choices passed 853 baseline and 854 modified consumer tests
  each. ABI layouts matched, with 10,914 retained symbols and 47 additions.
  DRM regression, ASan, UBSan and isolated TSan passed. Both native reports
  matched across 478 source and 11 injected schedules with zero violations.
- The local server initially lacked a frame callback handler. After adding it,
  the generated client completed the acknowledged case and rejected early
  discard and failed acknowledgement. The old immediate client failed
  the new evidence gate. A flush alone also failed. The socket peer tests
  protocol and listener behavior without exercising a display driver.
- Sync tested resource-first retirement. Queue tested surface-first teardown
  with discard attempts. Each yielded 12 presented, four replaced and two
  withdrawn requests, exact attribution, matched payloads and unproven
  timestamp accuracy. Mutations rejected missing dispatch, duplicate or
  inconsistent observations, premature delivery and cross-generation joins.
- The shell exporter and collector round-tripped both inventories. The
  modified trace encoded 196,608 bytes in 262,144 bytes, down from 262,148.
  The five independent bounds, overflow, corruption, truncation, hashes
  and writer ordering checks passed.
- 31 focused, 379 qualification and five desktop tests passed. The first
  suite run hit 45 read-only scratch errors. Scoped test mounts for M5.27,
  M5.28, M5.29 and M5.39 resolved them. M5.41, M5.42 and M5.44 Ruff lint
  and formatting, documentation, storage, whitespace and `task check` passed.

### Replacement artifacts

Two independent staging directories produced identical canonical manifests
and images. The manifest binds 50 inputs and 531 guest files. Ignored
`build/m544` occupies 11 GiB including the 758,207,488-byte archive.
Paths below are relative to that directory except guest paths starting
with a slash.

| Artifact | SHA-256 |
|---|---|
| `guest.json` | `8cdf5f5c6f623ce1e79faea265196d4e779e5c875a7ae18727ec37f170153eeb` |
| `guest.cpio` | `58504e7aa9eb32fda9cf20c62ad5853993818e174a34fcb564393c8774f5a8d2` |
| `deps.json` | `d97f0c97bef7dbd7b2cb571420c483d0f6523d71ae9aa1fadd209fa720c164c3` |
| `manifest.json` | `6d55e26029a15bd5b574da883a8070dc53c21e6e6be24df08dd512ae034510b7` |
| `baseline/build.json` | `bce0cb29573c765e44e1ac997c882159545a00a888eb7e8738b1724dd5404719` |
| `modified/build.json` | `bf0d4e0c30513a5827f6449e80d871951851e6ffe42bd703c4aa34c1aee93168` |
| `/usr/lib/libsystemd.so.0` | `553cbae24d9260e98ec13531addbb3f3bfd733d43c98ae0c1639ac0411bf5dfc` |
| `/usr/lib/libudev.so.1` | `f0ac554534b1c0157945a6f384c0e66e3c2d07019aa56048c91e016270e0b2bf` |
| `/client` | `c32a1cb97c8a50b84b5144377da661a0358d3b9b2fcc4b921dcced26303860e1` |
| `/init` | `453c267fe1ed97a77148a0473467623b2928804c6168725ca54b3448b14e369c` |
| `/baseline/Hyprland` | `3a76830cdea01141fe9a4471c705e8d3cff795a07899639d1cc651e0034e7a22` |
| `/modified/Hyprland` | `191a80c1d8ac27f87f5c248acb920c9409128ac9364552e14b1fc40177203b0b` |
| `/baseline/libaquamarine.so.15` | `1aea6117ca07ee70624f9ad66cdb825498feb8c36722cbc0e5fbc6e21e0ea652` |
| `/modified/libaquamarine.so.15` | `7d5e73e5444372988ceae7f11d32dd91719d50c0eef967b2c23d98399b4d1977` |
| `compatibility.json` | `61762e99bea78a1e5d83c64ad2cddde8122355e481b7766cb4a70fecc54f68e4` |
| `sanitizers.json` | `9b72a245e7da5e76e67690821cc045e225fbb65452d8d2d8020ed0f4d4f97baa` |
| `replay/one.json` | `5cd4ded9f3eee3921bffb2eafa22780c2364904f2cc54afab1cfc318cf9cdf3a` |
| `sync.json` | `90a725b6f73bfb86dcb7d5873ee0398f5cf758fd9a38af1082e11ebf4c5ad9aa` |
| `queue.json` | `57c0279d68fdc34f9e50d77febd574a5e5e8dd42b75ae00953726bd2d77d31f1` |
| `one.json` | `e1195f82e61b68b43a8eb9dfb54dd93787a957d3f50fbd1ace8c796add63c4ff` |

Both `two.json` files match their respective `one.json`. Dry-run inspection
confirmed rootless TCG, four virtual CPUs, 8 GiB RAM, one single-output
virtio GPU, no host display or network and the 600-second, 512 KiB limits.
Guest configuration requests llvmpipe and the inherited evidence checks
require atomic DRM. Their runtime behavior awaits separate M5.45 approval
against the manifest and image above. Rendering reference C, the failed
M5.1 verdict, M5.26 uncertainty constraints and M5.30 timestamp policy stand.

## M5.43 Isolated runtime presentation attribution validation — 2026-12-24

**M5.43 did not pass.** Reference and fallback passed. Sync stopped
progression at surface close. Queue was never booted.

### Recovery and offline gates

The [approved procedure](m5.43.md) restored three files from the verified
Linux LTS package. The host retained 6.18.71. Initial namespace setup hit
a sandbox socket restriction, a missing mount point on the read-only root
and a read-only temporary coverage directory. Private networking, a tmpfs
module parent and writable build storage resolved these before any boot.

| Recovered file | SHA-256 |
|---|---|
| vmlinuz | `7bf21cf40f1c5034801d3d3dc807e200d8f02218e48a16b9d386d894ddba94cf` |
| virtio_dma_buf.ko.zst | `ccb70612aff2be2589d5bf98252a41552de4da92bc03209b4b40cb6ffceeed6b` |
| virtio-gpu.ko.zst | `575c983d83834e364e7aa8fbae35f8ab857f1b4ff62d2bc042d5fc22d2291a49` |

Private GLib inventory, historical replays, source reconstruction, retained
builds and four ABI pairs passed. Each library passed 853 baseline and 854
modified consumer tests. The symbol inventory stayed at 10,914 plus 47.
DRM regression, ASan, UBSan, isolated TSan, two 489-schedule native replays,
26 contract scenarios, linked coverage and both recorder fixtures passed.
All 34 inputs matched. Assembly and dry-run each reproduced the approved
manifest and image hashes in the runbook. All four destinations were absent.
Preflight showed 32 CPUs, 52 GiB available memory and 283 GiB free disk.

### Runtime evidence

- Reference passed. Baseline compositor PID 118 had five excluded profile
  writers. Coordinator lines 127/141/113 recorded 15/14/0 hits. Withdrawal
  and normal clients 149/165 published 9/68 records in 12,288 raw bytes.
  Two normal surface generations each committed four times. The 16 requests
  yielded 12 presentations and four discards. Two further requests were
  withdrawn. Attribution, payload and timestamp accuracy remained unproven.
- Fallback passed. Modified compositor PID 120 with baseline Aquamarine
  had five excluded writers. Lines 191/212 recorded 23/22 hits. Lines
  70/163 and tracked acceptance and completion stayed zero. Clients
  166/174 published 9/68 records with the same outcome counts as reference.
  Dispatch published 179 records, no TRYH and no worker activity. The
  196,608 raw bytes show only the initial empty commit for the withdrawing
  surface before destruction. The fallback gate checks client withdrawal
  and absence of tracking. It cannot establish server receipt of the two
  requests. Attribution, payload and timestamp accuracy remained unproven.
- Sync was **insufficiently evidenced** at `surface close`. Compositor PID
  119 had five excluded writers. Clients 169/179 published 9/68 records.
  Dispatch published 869, worker zero, in 196,608 raw bytes including clients.
  Lines 70/196/212/64 recorded 45/23/22/22 hits. Lines 191 and 163 stayed
  zero. The 23 attempts include rejection of handle 1 (receipt error 5)
  and 22 tracked acceptances and completions. No early SAVE or ERLY occurred.
- Queue was ineligible and never booted. No case was retried.

All three captures passed the inherited protocol, loaded identity, isolated
profile, atomic virtio DRM, llvmpipe and submission gates. All serial seals,
sidecars, nonce and writer checks passed. Lane headers showed zero overflow
and contiguous published slots with zero tails. Each pair of canonical
reports matched byte for byte. Sizes below are bytes. Raw traces include
headers and unused capacity. Base64 traces occupied 16,388 bytes for
reference and 262,148 for each modified case including separate lane padding.

| Case | File | Bytes | SHA-256 |
|---|---|---:|---|
| reference | serial | 88619 | `b542c07214a9bae806cf0856cbd16588c3c385aadf138f9910649357c5e98b86` |
| reference | capture.json | 218 | `b676475e5e463c1bfe0c443fa466914d805250a9e38672b7e7242ad4ca53dcb0` |
| reference | one.json and two.json each | 2025 | `414923c7743c97ac8ac5875ad440bd90209a95316ede1add58a1c206b0099605` |
| fallback | serial | 349358 | `b0d9004662c92d11593e54b9443a39301e2ea805068ee6d624acdd254f2e2006` |
| fallback | capture.json | 217 | `aaf518c1ebeaaa1e7c0016ad28828f1cd342ea6544f12f8d00668f5acf1cd797` |
| fallback | one.json and two.json each | 2713 | `558b8c9e79d4a82c9ce9625f205bb8c6e9b68808c1fd9138f4d1a4ceaa93c322` |
| sync | serial | 356844 | `b93d5e253cd14e8d2587660c5a2baeaa372ea7d6ae1f5663f4b532283aa9cb8a` |
| sync | capture.json | 213 | `b29746526cfa2c7afdeed0ce959a4279ae32d9442b9df6eae896ed1d925909e4` |
| sync | one.json and two.json each | 2687 | `db5cb943240c9f2bf193ca5cd925bc5eadbf698702a8858deb52abcbdf3f2815` |

### Offline diagnosis and proposed correction

The [decoder](qualification/m542/decode.py)
first rejected dispatch slot 214 (DEST). Client 169 slots 4–9 recorded
buffer 12, feedback IDs 13 and 14 on surface 3, commit 1, withdrawal and
close. Dispatch slots 147–151 recorded that peer's surface and applied
its initial empty commit. Before destruction there was no ATCH, FBRQ,
buffered CMIT or FREE. The unmatched client commit was still queued in
the decoder. PID 179 later reused surface ID 3, both pointer values and
feedback IDs 13/14 at slots 308 and 376–377. Joining those across client
lifetimes would fabricate receipt.

The [client](qualification/m537/client.c) flushes and disconnects immediately.
There is no server acknowledgement. The fixture assumes dispatched requests.
The intact serial transport gives no indication of corruption. It cannot
distinguish undispatched client traffic from missing server observations.
The decoder requires complete server-side withdrawal and correctly stops.
There is no demonstrated ownership violation.

For diagnosis only, an independent slot comparison followed PID 179's two
surfaces (3 and 11). Both second commits were superseded by the third.
Discards at 534–535 and 742–743 match labels 2–3 and 10–11. For ordinals
1, 3 and 4 in each generation, the applied content, draw, sample and two
members matched the following synchronous paths.

| Sample slot | Request labels | Handle / registration / private token | Plane framebuffer |
|---|---|---|---|
| 398 | 0–1 | 13 / 13 / 13 | 44 |
| 552 | 4–5 | 17 / 17 / 17 | 43 |
| 601 | 6–7 | 18 / 18 / 18 | 48 |
| 688 | 8–9 | 20 / 20 / 20 | 43 |
| 746 | 12–13 | 21 / 21 / 21 | 48 |
| 795 | 14–15 | 22 / 22 / 22 | 44 |

Each captured primary matched the plane buffer on controller 37. The same
slot was armed, bound, looked up and disarmed per token. Each successful
ioctl and resolved receipt led to a callback enclosing both sends. All
12 client payloads matched. Raw microseconds converted to nanoseconds,
no clock substitution occurred, sequence was zero, refresh was
`floor(10^12 / 74994) = 13334400` ns and flags mapped from 15 to 7.
These partial checks cannot certify the whole trace. Sync attribution
and overall payload remain unproven. Timestamp accuracy stays unproven.

Separate Base64 encoding added four bytes above the documented 256 KiB
estimate for each modified case. Framing used 509 bytes. The combined
512 KiB cap held. The harness checks raw, framing and combined bounds
without a separate encoded-length check. This discrepancy emerged during
offline review and did not trigger the decoder stop.

Propose separately approved withdrawal instrumentation that distinguishes
flush, server dispatch and resource retirement. Test immediate disconnect
and acknowledged delivery, pointer reuse and missing records. Preserve the
strict gate and account for per-lane padding in the transport budget before
a new image and runtime approval. Defer overhead assessment. Reference C,
the M5.1 failure and M5.26 and M5.30 constraints remain unchanged.

### Local verification

Post-run historical revalidation passed, as did 19 focused, 367 qualification
and five desktop tests. M5.41/M5.42 Ruff lint and formatting passed.
Documentation, storage, `git diff --check` and all 99 `task check` tests passed.
Ignored storage occupied 11 GiB for M5.42 including 100/356/364 KiB for
reference/fallback/sync and 16 MiB for M5.43 recovery and diagnostics.

## M5.42 Private presentation instrumentation — 2026-12-24

**Offline acceptance passed.** The owner approved private builds and
offline preparation only. See [reproduction and M5.43 handoff](m5.42.md).

### Reconciliation

The cached GLib 2.90.2-1 package matched SHA-256
`b395f016a950c9f35a3bc149a2b0828d7c7584ca0d07478fe6fa29eb33a9eba5`.
The extracted gio, glib, gmodule and gobject libraries matched both
M5.36 records and the M5.39 image. Initial CMake cache entries still
named three host linker inputs. Explicit cache paths corrected them.
Both final Ninja inventories used private headers and libraries. The
loaded dependency hashes matched the pinned closure for each pair,
excluding the replaced Aquamarine itself. No host package changed.

Fresh extraction and patching matched both replacement inventories.
The original builds, native replay, compatibility and sanitizer evidence,
M5.39 manifest, archive and guest inventory passed revalidation. All four
M5.40 captures rescored identically. Both M5.41 reports and all 26
scenarios matched. Historical attribution remains unproven.

### Local checks

- The first socket-dependent run was sandbox blocked. With private
  sockets available and host displays removed, each baseline consumer
  passed 853 tests and each modified consumer passed 854 with either
  library. All four loader, layout and native test combinations passed.
  The symbol counts remained 10,914 original and 47 added by M5.36.
- A device-free cancellation regression exposed an unbraced probe that
  had moved retirement outside its guard. The corrected private patch
  keeps both statements guarded. The DRM regression, compatibility matrix,
  ASan, UBSan and isolated commit-thread TSan passed. Both native replays
  matched all 489 historical schedules.
- Each sync and queue recorder fixture resolved 12 presentations, four
  replacements and two withdrawals. Shared callback order was reversed,
  wire IDs reused and queued completion delivered early. The client and
  surface edges are modeled. The attempt registry and patched DRM code
  ran with stub device calls. Fork, overflow, corruption, stale generation,
  missing, swapped and duplicate records were tested. Two duplicate checks
  were tightened after the first negative run. Payload mismatch retained
  ownership. Timestamp accuracy remained unproven.
- The linked one-run gcov profiles passed header and zero-hit checks.
  GCC reported the original queue call blocks 52, 54, 55 and 56 at logical
  line 163, with 54 and 56 selecting tracked and plain submission. Lines
  33 and 52 still mapped to resolve and receive. Controlled counts
  exercised the submission and protected transcript gates. No live
  compositor coverage was acquired.
- 19 focused tests, all 367 qualification tests, five desktop tests,
  Ruff lint and formatting, documentation, storage, `git diff --check`
  and all 99 `task check` tests passed.

### Retained offline artifacts

Two independent staging directories produced identical canonical
manifests and 531-file guest inventories. Dry-run printed four future
commands without executing them. Ignored `build/m542/` occupied
11,756,933,120 allocated bytes including diagnostics and both builds.

| Artifact under build/m542 | Bytes | SHA-256 |
|---|---:|---|
| manifest.json (build inputs) | 395 | `cc46da01077a2ed24358f310dbefe4f99d65a827d062c238456b3e4b39d0191d` |
| replay/one.json and replay/two.json each | 111,971 | `5cd4ded9f3eee3921bffb2eafa22780c2364904f2cc54afab1cfc318cf9cdf3a` |
| one.json and two.json each | 6,545 | `f6b6132c091296999163d414c0f0e0953fa608e84145b66a17131831b12e58ea` |
| guest.cpio | 758,197,248 | `90656dd4f9b302c49a633cf5573adb4f5242fc4dcd63fa563027a4e5485b2fac` |
| guest.json (approval target) | 61,591 | `d0d7993027360c4df8749bbda373612a4983ac065ff1389b1e14daeefc091711` |

No guest boot, host graphics interaction, physical device test, timing
acquisition, system installation or publication. Preserve reference C,
the failed M5.1 verdict, M5.26 uncertainty constraints, M5.30 timestamp
policy and all qualification gates. Recommend M5.43 isolated runtime
attribution validation only after separate approval of this guest manifest.

## M5.41 Per-request presentation attribution — 2026-12-23

**Offline acceptance passed.** The owner approved the [M5.41 contract](m5.41.md)
for private offline work only. No compositor rebuild, guest boot, host
graphics interaction, timing acquisition, installation or publication.

The M5.39 manifest, guest archive, both M5.36 source trees, build records,
built files and retained native replay reports matched the recorded hashes.
The original live build check stopped on dependency drift. For both builds
the current host differs for libgio, libglib, libgmodule and libgobject
(2.0.so.0). Reading those four members from the pinned guest archive
recovered the exact recorded library hashes. This validates the retained
inputs only. The live build gate remains blocked.

All four M5.40 serial streams, sidecars, decoded profiles and both reports
per case matched the pins below. Fresh M5.39 scoring reproduced each pass
byte for byte. All 48 presented callbacks had zero sequence. Individual
ownership remains unproven for every historical case.

The 26 synthetic cases include five M5.36 schedules. Matching public
observations admitted two distinct private owners. Correct delivery passed
and swapped witnesses failed. Early events, retries, queued results, shared
requests, background work and negative outcomes matched expectations.
The payload mutation retained exact attribution and failed payload
comparison. No timestamp accuracy verdict advanced. Two independent reads
of the corpus produced identical canonical reports.

| Ignored artifact in build/m541 | Bytes | SHA-256 |
|---|---:|---|
| history.json | 525 | `d2c50eafe4169992a4efd65e3c52edf93d1b55fccb550bbe756e0a117c1a0a4d` |
| corpus.json | 14,539 | `7496de75c50afed3da7f32af05998106caa5dd505acc996cb532106c6d3cc294` |
| one.json and two.json each | 6,406 | `2fb2364d2b3e10840e7801e10da9b9bf5249779b3d13c1ebbea0577a1297cfa1` |

Eight focused tests passed. The sandbox blocked private socket fixtures.
With private sockets available and host display variables removed, all
356 qualification tests passed. Ruff lint and format, documentation,
storage, `git diff --check` and all 99 tests in `task check` passed.
Allocated bytes were 81,920 for M5.41 including local logs, 758,734,848
for M5.39 including M5.40 and 11,064,881,152 for M5.36.

Preserve rendering reference C, the failed M5.1 verdict, M5.26 uncertainty
constraints, M5.30 timestamp policy and all existing qualification gates.
Recommend only [M5.42 private instrumentation and offline preparation](m5.41.md)
under separate approval. Guest validation requires later approval.

## M5.40 Process-isolated runtime validation — 2026-12-23

**All four cases passed.** The owner approved the [M5.40 handoff](m5.39.md)
under manifest SHA-256
`57215b949ed27f3374c661f8df02d144723965dced8f20892fbde46aae73d1ee`.
Selftest passed 7/7. Prepare and dry-run reproduced the approved image
and manifest. All four case directories were absent. UID 1000 had 32 CPUs,
47 GiB available memory and 301 GiB free disk. Each case used one rootless
TCG guest with four vCPUs, 8 GiB RAM and one virtio GPU. Each completed
within 600 seconds and 512 KiB combined output. No retries occurred.

| Case | Serial bytes | Compositor PID | Other writer PIDs | Coordinator observations |
|---|---:|---:|---|---|
| Reference | 71,866 | 118 | 145, 147, 148, 353, 354 | Legacy line 127 hit 23 times, 141 hit 22, 113 zero |
| Fallback | 86,471 | 117 | 167, 169, 170, 375, 376 | Compatibility line 191 hit 23 times, 212 hit 22, 70 and 163 zero |
| Sync | 93,665 | 117 | 146, 148, 149, 354, 355 | Tracked line 196 hit 22 times, 212 hit 21, 163 zero |
| Queue | 93,852 | 118 | 146, 148, 149, 354, 355 | 20 tracked async calls, 19 accepted IDs and 19 submitted results |

Both strict cases showed tracked submission with no compatibility or
plain async call. Accepted receipts, completions and batch finishes each
numbered 21 for sync and 19 for queue. Queue showed no synchronous retry.
All four guests matched their executable and library identities, virtio_gpu
atomic modesetting and Mesa llvmpipe. Each completed withdrawal and the
two-surface sequence. All 16 surviving requests per case received exactly
one terminal, 12 presented and four discarded. Payload and output checks
passed with presentations on both surfaces. All guests shut down cleanly.

Every case used a distinct nonce. Each selected path matched the live
compositor PID and build. Each profile matched its notes, version, stamp
and checksum and recorded exactly one run. Other writers stayed separate.
The serial and sidecar checks passed and the two reports per case were
byte-identical. Each verdict was reviewed before advancing.

| Case | Retained evidence | SHA-256 |
|---|---|---|
| reference | Serial | `51f20f74b346d273dd0f8f46d609032f84c3692b4c7c3299fd7502b6cec1aa34` |
| reference | Sidecar | `5bc447f3b50c16d3430f80763eb1e754daccbaaed239eb2108297539b764eddb` |
| reference | Decoded profile | `11d0811c1e79bd02861f78ab8d469a5ca26e006c69fd42145b3ee4fe7fed45f2` |
| reference | Both reports | `262cd2ce3fdd69fe11715b418e88b07cd3a78dd74420d7cf2c20bf0a5c456a55` |
| fallback | Serial | `edfb69352744be16baebb7a31babe10e44536864f713ee7b7841b5ad5066480e` |
| fallback | Sidecar | `c608990a204f90fe92052dfce7e28888a7be3534466fa3c73a6e28efa86790c4` |
| fallback | Decoded profile | `06ad78f4337ab94b1d52f07c2912607acd61a4d3e18b39f0c2ce9a3acc763819` |
| fallback | Both reports | `fad960e37f89c9f471239b132fd57b4b3dd748ccb4091bb551ffec4c7d5cadcc` |
| sync | Serial | `2e7997c373b75fe85d3b5fb1ada12389a76893d57148cc5466a2ffa200801595` |
| sync | Sidecar | `8d17fc339b43d76a2a3256ca1e9ca76a13a93d868b8175147ca05704242c5efc` |
| sync | Decoded profile | `37b4915de20b7ce7a3157b2707059501de92215e3116a1c7c5198cc831f5cc5f` |
| sync | Both reports | `c1e5c8e04e37459a940d4a0b33b8cdbe330413197fc5b9fffe79e39dc6bd7a14` |
| queue | Serial | `54088e44d5938d23d0e9750e2a7346ba10c6beccc0ab65a5fd6685eac12cbf96` |
| queue | Sidecar | `1d4339acf0c8eb7686448c1fa25c5e1274f32bb8a38b9104fb72422e2f09fed5` |
| queue | Decoded profile | `87d1665d3d936d6b540882e52564b6d34598a0861008cb166344b954ea5c1d2c` |
| queue | Both reports | `17d6fbf924811ad72905becaddad9abbdab6db51bc4195e17bccc995079aa8ce` |

Documentation, storage, `git diff --check` and all 99 tests in `task check` passed.
Post-run selftest passed 7/7. M5.36 build inventories, compatibility,
sanitizers, both reports and fresh native reconstruction matched. The
M5.37 image, M5.38 insufficient-evidence verdict and M5.39 image and
manifest were unchanged. Allocated bytes were 758,734,848 in `build/m539/`,
758,382,592 in `build/m537/` and 11,064,881,152 in `build/m536/`.

This qualifies the isolated software matrix only. Aggregate counts do
not establish individual physical flip attribution or timing precision.
Rendering reference C, the failed M5.1 verdict, M5.26 constraints,
M5.30 timestamp policy and all other qualification gates remain unchanged.
No host graphics interaction, physical testing, timing acquisition,
installation, publication or production change. Further boots require
new approval.

## M5.39 Process-isolated coverage preparation — 2026-12-23

**Offline preparation passed.** [Reproduction and M5.40 handoff](m5.39.md)
require separate approval before any boot. No compositor rebuild, guest
execution, host graphics interaction, physical testing, timing acquisition,
installation, production change or publication occurred.

GCC 16.2.1 (20260810) produced one four-run profile with a shared prefix.
With `%p`, the normally exiting parent, returning child, successful exec
and failed exec each produced one run in their respective PID directories.
This reproduces the merging mechanism. M5.38 does not establish how many
distinct processes contributed those six runs. The original manifest, image, sidecar, serial,
decoded profile and both reports matched their recorded hashes. Historical
replay reproduced the insufficient-evidence verdict for six runs.

Seven focused tests passed. The guest selection fragment rejected missing
and duplicate profiles and bounded 40 other writers to 32. Real gcov
accepted a synthetic single-run synchronous reference with the pinned
baseline notes. Invalid PID, nonce, executable, hash, path, inventory,
profile multiplicity, version, stamp, checksum, notes and merged summary
were rejected. All four synthetic cases with injected submission counts
passed twice with byte-identical replay reports per case.

Prepare and independent dry-run agreed on both hashes. Both revalidated
M5.36 inventories, compatibility, sanitizers, reports and fresh native
reconstruction before and after assembly. The manifest pins all 29
[M5.37 inputs](m5.37.md) plus eight replacement harness and test files.
Independent newc inspection matched all 530 regular file digests.
Only guest init changed. Actual guest profile flushing, transport and
matrix outcomes remain unverified.

| Artifact | SHA-256 |
|---|---|
| Canonical manifest | `57215b949ed27f3374c661f8df02d144723965dced8f20892fbde46aae73d1ee` |
| Guest archive | `14260e4ee97d49ecaa81acd6d35af0ba2fd6f0d648abeb97a56377ef69c6d1e8` |
| Guest init | `4fdda3cb5871e82dd4392628045b5c045a92348921afc08fb6e1538f9e3ff263` |
| GCC | `8aac907d6fbf40394b424b5fa4a2ad1aa291dac7d3a0315c5b415c1f5ace1287` |
| gcov | `1b56b0bb722734b65a1dfc025b8878bd70a0c81e465b07c8cbed6203ccf3d305` |

The sandbox blocked older private socket tests. With private sockets
available and host display variables removed, all 348 qualification tests
passed. Bash syntax and Ruff lint and formatting passed for the new harness.
Documentation, storage, `git diff --check` and all 99 tests in `task check` passed.
Allocated bytes under ignored build directories were 758,329,344 for
M5.39, 758,382,592 for M5.37 including M5.38 and 11,064,881,152 for M5.36.

## M5.38 Isolated compositor runtime validation — 2026-12-23

**Insufficiently evidenced.** One [supervised boot](m5.37.md) used the
approved manifest. Both offline replays returned `merged or missing profile`
and compared byte for byte equal. The matrix stopped without retry.

| Case | Verdict | Observation |
|---|---|---|
| Reference | Insufficiently evidenced | Coordinator profile reports six runs, required one |
| Fallback | Unattempted | Reference did not pass |
| Sync | Unattempted | Fallback gate unreached |
| Queue | Unattempted | Sync gate unreached |

Before capture all four directories were absent. UID 1000 had 32 CPUs,
48 GiB available RAM and 302 GiB free disk. Nine selftests passed and
dry-run reproduced the M5.37 archive and manifest including 29 pinned
inputs. All four commands matched the [isolation design](design.md).
The supervisor completed within the time and output limits.

The 71,794-byte serial capture passed sidecar, nonce and payload checks.
The guest reported `fresh` and `end ok`. Baseline Hyprland and Aquamarine
and mapped libraries matched. Logs identified virtio_gpu, atomic
modesetting and llvmpipe. The native withdrawal and two-surface sequence
with paced commits and immediate replacements completed. All 16 surviving
requests received one terminal each, 12 presented and four discarded.
Shared payloads and output associations passed, with presentations on
both surfaces. Shutdown succeeded.

The nonce-specific profile path, note digest, version, stamp and object
checksum matched. Offline `gcov-dump` confirmed `OBJECT_SUMMARY runs=6`
in the 38,100-byte profile. Reading an unchanged temporary copy with its
baseline notes gave aggregate counts of 24 at line 127, 23 at 141 and
zero at 113. These counts cannot qualify the single-run reference path.

The failure is in coverage provenance. No protocol violation or unavailable
virtual capability was observed. The baseline executor calls
`__gcov_fork` and `__gcov_execl`. Disassembly shows the latter calls
`__gcov_dump` before attempting exec, even when the guest lacks the target
`/bin/sh`. Session startup and shutdown helpers and Xwayland are plausible
child writers sharing the inherited profile prefix. The capture cannot
identify individual writers or establish a compositor defect.

Seek renewed approval for a harness revision that isolates profiles by
process, binds the selected profile to the compositor PID and tests
child writes offline. Keep the single-run check. A replacement manifest
and fresh boots require explicit approval. Strict tracking and queue
eligibility remain untested. No conclusions about individual physical
flips or timing precision follow.

| Retained evidence | SHA-256 |
|---|---|
| Manifest | `78c09f4fe9399c2eda96a3b9568f993c1174d1fb2387104a4a202744dd72506a` |
| Reference serial | `55fe36c0996ea401b46df678b7c4f275dc2d07ecbeb4991bf1810f1ef52fbfca` |
| Capture sidecar | `3423c4175fe4cafe3417eaa1f179e3c5fbd109f6e067f116269af6232ddf3f5f` |
| Decoded coordinator profile | `5345b60e81ad9c50508f8928313447f6f2857e45e25e6ed9f5e64ed6d245e1f9` |
| Both replay reports | `e97603481a9a9fce72e5518cbcf99111521b9ec1dd17d2374c2ce8248fa899cc` |

Post-run M5.36 validation matched both build inventories, compatibility,
sanitizers, both reports and fresh native reconstruction. All nine
M5.37 selftests passed again. Documentation, storage, `git diff --check`
and all 99 tests in `task check` passed. Ignored `build/m537/` retained 758,382,592
allocated bytes including 86,016 under `reference/`. The unchanged
`build/m536/` retained 11,064,881,152 bytes.

## M5.37 Isolated compositor runtime preparation — 2026-12-23

[Offline preparation and handoff](m5.37.md) passed. Preparation and
an independent dry run produced the same archive and manifest. Before
and after each assembly, M5.36 sources, builds, compatibility and
sanitizer records and both pinned replays matched. The fresh native
reconstruction reproduced the accepted M5.36 report. Neither accepted
build was rebuilt or patched.

The C client compiled with warnings treated as errors. Bash syntax and
both generated Lua configurations passed. The LTS kernel release and
module vermagic matched. Independent newc inspection matched all 530
regular file hashes and found all 1,013 DT_NEEDED entries across 222
userspace ELF files in the guest inventory. This static check cannot
establish successful runtime driver loading.

Nine focused tests passed, including two byte-identical reports from
the same synthetic serial fixture with injected path counts. Separate
zero-hit synthetic summaries exercised gcov with both accepted note
files. Mutating version, stamp, object checksum or run count caused
rejection. The timeout and cap fixtures used ordinary child processes.
The sandbox blocked private Wayland discovery in older tests. Rerunning
with private sockets available passed 341/341 qualification tests
including M5.37. Desktop passed 5/5. Ruff lint and format passed for
119 files. Documentation, storage, whitespace and all 99 tests in
`task check` passed.

| Local artifact | SHA-256 |
|---|---|
| Manifest | `78c09f4fe9399c2eda96a3b9568f993c1174d1fb2387104a4a202744dd72506a` |
| Guest archive | `b12347e01e9fb686577f0c901cf87008fb05f8d343ca55bd149f6e00b81339de` |
| Native client | `94998109bc400d8355a060adabfd7a084e85d7beb47b0a82d325ed581d01e79d` |
| LTS kernel | `7bf21cf40f1c5034801d3d3dc807e200d8f02218e48a16b9d386d894ddba94cf` |
| Synthetic reports | `b54c0f872483d3a911b2cf14fce258c38e91ebd6fe6d7bd85291bbdf170dfd12` |

Ignored `build/m537/` retained 758,292,480 allocated bytes. No guest
boot, compositor launch, live graphics query, system installation,
timing acquisition, production change or publication. All four runtime
cases await separate owner approval. Virtual DRM, llvmpipe, seat access,
queue eligibility and guest evidence transport remain unverified.

## M5.36 Local coordinated implementation — 2026-12-23

The [M5.36 implementation](m5.36.md) passed local device-free
acceptance. Pristine and modified Aquamarine and Hyprland built with
the same toolchain. Both patches applied cleanly and the reconstructed
trees matched after generated-file exclusions. No pre-existing compile
failure. Incremental test discovery reported stale gcov profile
checksums after source edits. Coverage counts were not used as evidence.

The controlled DRM fixture exercised legacy and atomic commits, explicit
fence rejection and retry, max_bpc and all-head retries, sibling events,
state retention and failed rearm, no-flip success, primary substitution,
immediate tearing, nested submission, reassignment, stale and duplicate
events, queued ordering, cancellation, failure, shutdown and exhaustion.
An intermediate shutdown test exposed an outstanding scheduler flag.
The shared result path now clears it, and resubmission passed. Review
also caught a missed cursor failure fallback. Both rejection exits now
require the same applied content to be sampled again.

ASan and UBSan passed for the instrumented library, controlled DRM
fixture and native replay. TSan passed for isolated CommitThread worker
and cancellation tests. The sandbox prevented LeakSanitizer thread
inspection and private Wayland client setup. Final runs outside it
passed with leak detection enabled. No sanitizer findings in those runs.

| Hyprland consumer | Baseline library | Modified library |
|---|---:|---:|
| Baseline GoogleTests | 853/853 | 853/853 |
| Modified GoogleTests | 854/854 | 854/854 |

Aquamarine attachments, output and commitThread passed in all four
combinations. The new Wayland fixture checked request creation,
withdrawal, actual presented and discarded messages, replacement,
append and unmap. Loader relocation checks passed. The optional
discovery symbol has no mandatory consumer relocation. All 10,914
baseline dynamic definitions remain, including a weak optional-value
helper initially lost while avoiding eager token allocation. The
modified library adds 47 definitions. SONAME remains
`libaquamarine.so.15`. Fifteen size/alignment pairs and eight offsets
matched. Version, size, missing function and unsupported-output probes
selected compatibility. These checks cover the exercised ABI and
loader paths. Live drivers and third-party plugins remain unverified.

| Native adapter | Schedules | Accepted and closed | Requests | Presented | Violations |
|---|---:|---:|---:|---:|---:|
| Source-supported | 478 | 921 | 1,281 | 579 | 0 |
| Injected | 11 | 13 | 13 | 12 | 0 |
| Total | 489 | 934 | 1,294 | 591 | 0 |

All 591 legitimate presentations survived. Another 695 requests were
discarded and eight destroyed. No duplicate terminals, unrelated
deliveries or shortest counterexamples. In the M5.34 pair, preserving
the owner delivered sequence 301 and replacing it discarded request
100 despite the identical public sequence. The unchanged M5.32 join
reproduced sequences 301 and 302, shared provenance, zero residuals,
95/99 ns candidate bounds and 105/109 ns combined bounds.

The six focused tests, 332 qualification tests and five desktop tests
passed. Ruff lint and formatting passed for 113 files. Documentation,
storage, repository and upstream whitespace checks passed. `task check`
passed all 99 tests. The pinned M5.35
manifest and both reports matched before and after acceptance, including
fresh reconstruction through the inherited chain. The two M5.36 reports
were byte-identical. Ignored `build/m536` retained 11,074,088,960
allocated bytes including the independent builds and sanitizer outputs.

| Local evidence | SHA-256 |
|---|---|
| Aquamarine patch | `6d523efd580b7aa34f194ba272f000b5ad1a4574e2eb88308ecd6e361253def8` |
| Hyprland patch | `4333ae2002e4031938480d15d3d22ceee92308e896abb0d0fe53560e28aeba07` |
| Prepared manifest | `bc63f6d04db29781982930ed148507aec60692f96071944461b53c56565d2051` |
| Baseline build | `88efde76f2d45e0c10869751a440e0ec8d4f3c055a5fab719ab611d69c275a8b` |
| Modified build | `14c307f77d97a4c8df5888421680e72325543449f6a4da14241c06720b2557c9` |
| Both replay reports | `fbd2c0fa862fa7e03f18ecb64d74bf888553907efabac700ca41996c6ab605f5` |

## M5.35 Coordinated presentation ownership contract — 2026-12-23

The [contract comparison](m5.35.md) selected B, an optional tracked
submission with a terminal callback. A fixed the original retained and
replaced histories but left a no-flip success open and delivered an
unrelated substituted primary. The substitution is conditional on
modeset buffer acquisition and driver behavior. C also passed and
requires more shared interface changes. No upstream changes, builds,
live queries, acquisition or gate changes. Rendering reference C and
the failed M5.1 verdict stand.

Inspected both pinned revisions and compared four installed public
headers per component byte for byte. The 16 version/backend probes
selected eight historical, six compatibility and two strict paths.
These are model results. Binary and runtime compatibility remain open.

All 466 frozen schedules reproduced the prior backend design's feedback
records under B and C. New breadth-first search visited 22 states,
merged 16 arrivals and retained two terminal representatives. Counts
below are schedules with any invariant violation.

| Group | Schedules | A notices | B callback | C integrated |
|---|---:|---:|---:|---:|
| Inherited bounded, focused, lifecycle and outputs | 461 | 0 | 0 | 0 |
| Contract cases | 15 | 2 | 0 | 0 |
| Result, flip and cancellation races | 2 | 0 | 0 | 0 |
| Inherited injections | 5 | 3 | 0 | 0 |
| Additional injections | 6 | 0 | 0 | 0 |

B accounted for 934 accepted submissions and 1,294 requests across
489 schedules with zero violations. Injected cases were scored
separately and excluded from selection. The unchanged M5.32 synthetic
join reproduced shared provenance, sequences 301 and 302, zero residuals,
95/99 ns candidate bounds and 105/109 ns combined bounds. Unproven
associations blocked conversion. M5.26 and M5.30 remain unchanged.

All 15 focused tests and selftest passed. The sandbox blocked private
mock Wayland connections. All 326 qualification tests passed outside
the sandbox. Desktop passed five. Ruff lint and formatting passed for
108 files. Documentation, storage, whitespace and task check (99 tests)
passed. Before and after acceptance the three M5.34 pins below matched
and the inherited chain reconstructed. Both canonical reports matched
each other and fresh reconstruction. Ignored build/m535 retains
905,216 allocated bytes.

- Manifest SHA-256 `88e02f5c4e39cf035b801e9599419a166d67e818887d817e147a966e45ab725c`
- Both reports SHA-256 `118b5838d3aa9fe7974a65fd998fe168f11a6a9fee2208c54fbfa5454a6b379a`

## M5.34 Compositor-side presentation ownership design — 2026-12-23

The [design comparison](m5.34.md) selected ownership candidate C under
unchanged commit ordering. **Design the minimal coordinated Hyprland and
Aquamarine change.** The rendering reference remains C and M5.1 failed.
No compositor changes, builds, acquisition or historical verdict changes.

All 438 M5.33 schedules were reconstructed, including the existing and
minimal models' 147 and 12 bounded association failures. The inherited
search visited 5,898 states and merged 737 arrivals. New two-output
enumeration visited 52 states, merged 33 arrivals and kept two terminal
representatives. Counts below are schedules with any invariant violation.

| Group | Schedules | A isolated | B local | C backend |
|---|---:|---:|---:|---:|
| M5.33 bounded | 411 | 0 | 0 | 0 |
| M5.33 focused | 24 | 1 | 0 | 0 |
| Lifecycle extensions | 24 | 3 | 1 | 0 |
| Two outputs | 2 | 0 | 0 | 0 |
| M5.33 injected | 3 | 1 | 1 | 0 |
| Additional injected | 2 | 2 | 2 | 0 |

A left a silent invalidation unaccounted and misassigned replacement
flips. B rejected ambiguous zero and lost a legitimate retained flip.
Both policies saw identical state-only success and public completion in
the paired histories. The separate serialization control passed by delaying
the state call. It changes the schedule. Driver reachability of a particular
retry and historical occurrence remain unresolved. C preserved delivery
and closed all resources across 466 schedules. Injected events did not
determine selection.

The verified synthetic join retained shared provenance, sequences 301
and 302, zero residuals and 95/99 ns candidate bounds, rising to 105/109 ns
including feedback uncertainty. Unproven ownership blocked conversion.

The 13 focused tests and selftest passed. Qualification passed 311 tests
with private mock sockets outside the sandbox. Desktop passed five.
Ruff lint and formatting passed across 103 files. Documentation, storage,
whitespace and task check (99 tests) passed. All three M5.33 pins below
matched before and after acceptance, including reconstruction through the
unchanged inherited validators. Both canonical replays matched a fresh
in-memory reconstruction byte for byte. Ignored build/m534 retains
3,321,856 allocated bytes.

- Manifest SHA-256 `02fcc6c523022e11ffeb7084880c4d2aef32be15204a03d9a5f63c860e52c447`
- Both reports SHA-256 `a61129b55dc1f8d216ec4671e8d576f3c5411fdaecb0cb098dcf4486fec938e7`

## M5.33 Offline presentation feedback association — 2026-12-23

The [offline comparison](m5.33.md) selected strict ownership. **Design the
smallest necessary compositor-side identity correction.** No historical
misdelivery was inferred. C remains the reference and M5.1 remains failed.

The breadth-first search visited 5,898 states and merged 737 equivalent
arrivals. The 399 route tuples retained 411 terminal schedules including
late draws. Counts below are schedules with at least one wrong presentation
in each group. The focused group revisits some bounded paths.

| Group | Schedules | Existing | Minimal | Strict |
|---|---:|---:|---:|---:|
| Bounded | 411 | 147 | 12 | 0 |
| Focused | 24 | 7 | 4 | 0 |
| Injected | 3 | 2 | 2 | 0 |

Existing behavior left resources pending in 173 bounded cases and allowed
failed or cancelled feedback onto later flips in 137. Minimal fixed both.
Both lost legitimate delivery in seven bounded schedules. The shortest
staging witness was sync/sync#1. Submission 1 consumed request 200 on
sequence 301 before submission 2 could deliver 302. Minimal also failed
the repeat, cursor and controller cases. Only injected prepopulation
exposed retagging. Strict had zero violations across all groups.

M5.32 joined both witnessed synthetic sequences with zero residual.
Candidate errors were 95 and 99 ns, rising to 105 and 109 ns with feedback
uncertainty. Wrong commit at identical time, missing identity, zero alone,
stale generation and both agreeing misassigned observers were rejected
before conversion. These checks supply no independent physical reference.

All 13 focused tests and selftest passed. Qualification passed 298 tests
with private mock sockets outside the sandbox after sandbox discovery
failures. Desktop passed five. Ruff lint and formatting passed across
98 files. Documentation, storage, whitespace and task check (99 tests)
passed. Before and after acceptance all three M5.32 pins below matched
and the unchanged validator reproduced the report through its inherited
chain. Both M5.33 replays also matched a fresh in-memory replay byte for
byte. Ignored build/m533 retains 2,699,264 allocated bytes. SHA-256 values follow.

- Manifest `8a1eb772897850768f85929fd447433a043554334befd61f6f05108edb925f3e`
- Both reports `ae843ec9114bdbc087f542ca32dc79c3a87b9ddeaf472857199e23cfebfc9918`

## M5.32 Intel timestamp provenance and sequence association — 2026-12-23

The [offline audit](m5.32.md) demonstrated low-word forwarding and
microsecond flooring at DRM flip serialization on the ordinary path.
Hyprland skips tagging new queue entries. **Correct and verify this
association defect offline** before considering acquisition. Historical
misdelivery remains unresolved. C stays the reference and M5.1 remains
failed. No native runs, builds or qualification changes.

### Separate historical reconstructions

- M5.25 yielded 50 processes, 56,889 microsecond-aligned motion frames
  and 56,839 intervals. High words were zero. Low words ranged from
  280,362,988 to 3,702,504,739. Within processes, 53,799 advances were
  one, 2,966 two and 74 three. No repeats or reversals. Each process
  retains its separate startup result and request-list hash.
- Six protocol preflights yielded 5,896 primary requests including six
  startups. All 5,894 available secondary comparisons agreed. Two final
  secondary responses remained pending. Across all requests 12 were
  pending, 14 unread and none discarded. There were 118 nonprimary
  commits before the first primary, 16,960 between primaries and 38
  after the last. Count each presented commit once and 11,476 remain,
  with high zero, lows 280,348,392–1,833,477,127 and positive steps
  from one through 59 with gaps in that range. Primary motion alone
  had 4,576 single, 1,307 double and one triple advance. Both populations
  showed flags 7 and local output proxy 26. Same-commit agreement
  cannot resolve output submission identity.
- M5.31 reproduced 32 distinct sequences in 32 observations, all with
  nonzero ns residues, six after exit and timestamp and interval GCDs
  of 1 ns. Floor and nearest differed on 16. Rounding first to 100 ns
  changed nearest on two. Floor then nearest always equalled floor.
  No Wayland observations belong to this run.
- On four synthetic floor pairs, direct matched zero, floor and repeated
  floor-then-nearest four, nearest two and intermediate rounding one.
  Both nearest exceptions were −1,000 ns. The intervening refresh
  remained unmatched. All five synthetic sources have separate reports
  within each replay. No physical accuracy bound follows.

### Acceptance and retained evidence

The 11 focused tests passed. Qualification passed 285 tests with private
mock sockets outside the sandbox. Desktop passed five. Ruff lint and
format passed across 92 files. Documentation, storage, whitespace and
task check (99 tests) passed. The two fresh replays matched byte for byte.
Historical checks before and after acceptance covered M5.25 raw reports,
logs and timelines, both final M5.26 summaries, 48 M5.27/M5.28 hashes,
M5.29 tools and evidence, M5.30 manifest and reports and all five
[M5.31 pins](qualification/m532.py). Ignored build/m532 retains 8,216,576
allocated bytes. SHA-256 digests follow.

- Prepared manifest `d191190df19d6c014e8226ff83b03532f5752f07005117068908cdafdcec89ae`
- Both reports `859ec20719f0e85d729380ab4cf8f737e7b9e7ddda6c4cd09f5337d6bd1fb039`

## M5.31 Intel native timing capture — 2026-12-23

**Sub-microsecond numerical information.** The sole [approved
attempt](m5.31.md) completed 32 active, successful reads in 2,138,588,621 ns
including discovery. The reservation is spent. C remains the reference
and M5.1 remains failed.

### Offline acceptance and acquisition

The focused suite passed 8 tests, including continuation through a
clock-translated M5.29 read 11. The initial sandbox blocked private
Wayland sockets. The first unrestricted run exposed excessive future
lead in the synthetic continuation. After correcting its simulated wake
times, the focused suite and all 274 qualification and 5 desktop tests
passed outside the sandbox. Ruff lint and format passed across 90 files.
Documentation, storage, whitespace and task check (99 tests) passed
before native execution.

The desktop user reacquired non-master descriptors on globals 69 and 71.
Both release acknowledgements were missing after transfer. The courier
recorded warnings and exited successfully. The kernel, focused Hyprland
output with VRR disabled, node and mode inventory, monotonic i915 CRTC
152 and separate NVIDIA renderer matched the audited configuration.
No separate readiness run, rebuild or retry occurred.

### Observations

- All 32 sequences were distinct, from 10266463569 to 10266463606.
  There were 25 single advances and six double advances, skipping six
  refreshes with no repeats or reversals. No cross-run sequence continuity
  with M5.29 is assumed. Normalized periods ranged from 4,165,045 to
  4,168,821 ns. Accumulated residual ranged from −614.368 to 1,818.147 ns.
- Entry lateness was 61,191–220,144 ns and ioctl brackets lasted
  1,420–5,110 ns. Of 32 stamps, 26 preceded entry, zero fell inside and
  six followed exit. Reads 3, 8, 13, 18, 23 and 28 led exit by 408,637,
  294,310, 275,711, 326,368, 353,193 and 400,666 ns respectively.
  M5.29 would first stop at read 3. Even that largest lead left
  54,323.993 ns nominal margin under M5.30. No diagnostic stop occurred.
- Timestamp and interval GCDs were both 1 ns. All 32 residues modulo
  1,000 ns were distinct and nonzero (32–981 ns). Neither floor nor
  nearest-microsecond projection reproduced any timestamp. These results
  establish no physical accuracy bound, independence, conversion provenance
  or exact frame association. All M5.26 uncertainty requirements remain open.

**Single next step.** Investigate Intel timestamp provenance and exact
Wayland sequence association. This work requires separate approval.

### Evidence

Both independent offline replays matched byte for byte. Before capture
and after replay, verification passed for all 48 M5.27/M5.28 hashes,
M5.29 tools, readiness, capture and reports, and the M5.30 prepared
manifest and both reports. Ignored build/m531 retains 159,744 allocated
bytes. SHA-256 digests follow.

- Prepared manifest `059da75351e84fc27fb71b945e61a518738e066b26bf104896b9bcbbde17f5b6`
- Capture manifest `6d399f9a89545fad29a9925e6cd3fb0abde64077c25abd66e3452458e855dbe7`
- Observations `2151d7e10d13162d4a378e73a64ba56a88032d3580a38df1ab22eb4889209e92`
- Both reports `469dd9241498317d08d25ca66f486a7d7da9050a27190f5a3ad6bda88036b45a`

## M5.30 Intel timestamp validation — 2026-12-23

**Blanking-compatible, precision inconclusive.** The approved
[offline audit](m5.30.md) reproduced the original read 11 stop. All
11 reads passed the new diagnostic checks. The exit lead of 401,498 ns
leaves 61,462.993 ns nominal margin. Installed binaries and the callback
contract support this interpretation. The runtime path and accuracy
remain unresolved. Request separate approval for one Intel timing
capture. No native work ran. C remains the reference and M5.1 failed.

The focused suite passed 10 tests. Qualification passed 266 after
rerunning outside the sandbox for private mock Wayland sockets. Desktop
passed five. Ruff lint and formatting passed across 88 files. Both
fresh replay destinations produced byte-identical JSON. Documentation,
storage, whitespace and task check (99 tests) passed. Before and after
acceptance, all 48 M5.27/M5.28 hashes and M5.29 tools, prepared manifest,
readiness and capture files and both replay reports matched. Ignored
build/m530 retains 90,112 allocated bytes including verification logs.
SHA-256 digests follow.

- Prepared manifest `e476a368127eb903aac023dcdf8ce1b8e2aa04605ef7e89c6d85c9198bcdd27c`
- Both reports `c0245323664cfd23138157b00be83a646a9bb3e18fd0838eb6862688f4d68330`
- M5.29 ordered input listing `5badff164c36130c29ce45294cfdb104bcc9c12e1bd8409d6970de59cf8ef86b`

## M5.29 Native presentation timing capture — 2026-12-23

**Precision inconclusive.** The owner authorized one [native capture](m5.29.md),
two offline replays, verification, analysis and documentation. The capture
stopped after 2,000,800,042 ns. Read 11 returned a timestamp 401,498 ns
after the monotonic end bracket. The reservation is consumed. No retry,
rebuild or repeat readiness check occurred.

Both destinations were unused. The reacquired non-master descriptors for
globals 69 and 71 matched readiness. Both release acknowledgements were
missing after the shared 100 ms grace period. The courier exited successfully
with two warnings. The full configuration matched before sampling, including
focused Hyprland eDP-1 at 2560 × 1600, scale 1.25 and 240.00101 Hz, Intel
i915 card1 CRTC 152, monotonic timestamps and nominal period 4,166,648.937 ns.
The separate NVIDIA GeForce RTX 4080 Laptop GPU on card0 advertised
VK_EXT_present_timing revision 3. Presentation timing capability remains
unverified.

### Partial observations

- Sequence support observed. All 11 calls returned active with rc and errno
  zero. Ten passed validation. Timestamps increased strictly across 11 distinct
  sequences from 30800876157 to 30800876169 with zero repeats. Eight advances
  were +1 and two were +2 (reads 7 and 11), skipping two refreshes in total.
  Normalized periods ranged from 4,164,876 to 4,167,649 ns.
- At absolute 5 ms intervals, starts were 65,930–548,264 ns late and calls
  took 1,893–37,024 ns. Age brackets for the first ten spanned −11,267 to
  3,767,292 ns. Read 1 straddled zero. Read 11 failed with an age bracket
  of [−411,365, −401,498] ns.
- Timestamp and interval GCDs were both 1 ns. Residues modulo 1,000 ns
  in read order were 503, 379, 28, 1, 582, 298, 671, 124, 161, 591 and 852.
  Floor projection removed those residues. Nearest-microsecond projection
  rounded five up and six down, with absolute errors of 1–497 ns. Neither
  projection reproduced the series.

The analyzer requires all 32 reads and at least two distinct sequences.
The age failure leaves coverage incomplete without establishing an integrity
defect. Numerical detail alone establishes neither physical accuracy,
independence, conversion provenance nor exact Wayland frame association.
Per-timestamp uncertainty targets remain 100 ns preferred, 148 ns for both
dominant classes and 350 ns for the +702 ns class alone. A future pilot
requires zero missing and zero ambiguous associations.

**Single follow-up.** Design a targeted check of how the i915 sequence
timestamp relates to the monotonic read bracket to explain the future
timestamp. Any new instrumentation or native attempt needs separate
approval. C remains the reference and M5.1 remains failed.

### Evidence verification

All 48 historical hashes, 12 source identities, six executables, prepared
manifest and readiness evidence matched before and after capture. Both
offline replays verified the readiness-to-capture chain and produced
byte-identical reports. The unchanged inputs and matching synthetic reports
allow reuse of the offline acceptance below. Documentation, storage and
whitespace checks passed. Ignored `build/m529/` retains
4,292,608 allocated bytes. SHA-256 digests follow.

- Capture observations `b4c9592d222cdd927c042a539627c05e02a4b0ca3e8e36f183fef914fe6104b8`
- Capture manifest `abf652bfe25d72b76fe2fcd0332d5e510400a2457cf9e51d413f985c8e38db03`
- Both replay reports `ebf47168fd325c068e41a2be50c8b57c37e539bfe5a9d2c484e4699999e57147`

## M5.29 DRM descriptor transfer and readiness recovery — 2026-12-22

**Readiness passed.** The single [M5.29](m5.29.md) attempt took
1,955,223,685 ns. Hyprland reported focused eDP-1 at 2560 × 1600,
scale 1.25 and 240.00101 Hz. Globals 69 (226:1) and 71 (226:0) passed
primary identity and non-master validation. Both transferred before
release. Neither acknowledgement arrived by the shared 100 ms deadline.
The courier recorded two warnings and exited successfully.

Intel i915 on card1 drives eDP-1 through connector 512, encoder 511
and active CRTC 152. The progressive 2560 × 1600 mode has a 1,175,045 kHz
pixel clock and 2720 × 1800 totals, giving a 4,166,648.937 ns period.
Both DRM drivers reported monotonic timestamps.

The NVIDIA GeForce RTX 4080 Laptop GPU maps to nvidia-drm on card0
(primary 226:0, render 226:129), separate from the display controller.
Vulkan advertised VK_EXT_physical_device_drm, VK_EXT_present_timing
(revision 3), VK_KHR_calibrated_timestamps, VK_EXT_calibrated_timestamps,
VK_KHR_present_id, VK_KHR_present_id2, VK_KHR_present_wait and
VK_KHR_present_wait2. VK_GOOGLE_display_timing was absent. Extension
advertisement alone does not establish presentation timing precision.

Readiness completed with zero sequence reads and no retries. It left
the capture reservation unused pending separate owner authorization. C remains the reference and M5.1 remains failed.

### Local acceptance

All private helpers compiled. The sandbox lacked usable mock Wayland
socket credentials. With host credentials, 12 focused tests, 256
qualification tests and five desktop tests passed. The old client failed
on the silent server and the new client reached inventory. Independent
synthetic 32-read replays matched byte for byte. Ruff lint and formatting
passed for 86 files. Documentation, storage, whitespace and `task check`
(99 tests) passed. All 48 historical file hashes matched before and
after acceptance. Ignored build/m529 retains 4.1 MiB. SHA-256 digests follow.

- Prepared manifest `8399a77b863e748056023ae6b46ba5146b4ab3f625ff71d0c7e7dfb262c706da`
- Synthetic report `e9d4b191445dc1b1a41a1b7b9622cb06d4af842b56a6b091929c58cb6be5c6a1`
- Native readiness `25dc4171e403b61d63e19fda944bc0341859432d151b954929f949468ea3d19d`

## M5.28 Safe DRM access and presentation timing recovery — 2026-12-22

**Readiness failed before descriptor transfer.** The single approved
[M5.28](m5.28.md) readiness check took 21,821,493 ns. Hyprland was
reachable. Unlike the earlier M5.27 attempt, `hyprctl monitors -j` exited
successfully and confirmed focused eDP-1 at 2560 × 1600, scale 1.25 and
240.00101 Hz. Wayland advertised two wp_drm_lease_device_v1 globals.
Global 69 supplied primary 226:1 and global 71 supplied 226:0. Both passed
device identity and independent non-master checks.

The courier exited 1 with `missing released event`. At least one device
lacked its release acknowledgement at the post-release synchronization
point. The evidence does not distinguish a delayed response from an omitted
one. The courier closed the descriptors before SCM_RIGHTS transfer. The
probe never started. Controller mapping, monotonic capability, RTX 4080
Laptop association and advertised Vulkan timing extensions remain unknown.
Zero sequence reads, no retry and no native capture reservation. C remains
the reference and M5.1 remains failed.

**Recommendation.** In a separately approved follow-up, decouple transfer
of validated descriptors from release acknowledgement. Test delayed and
absent acknowledgements offline. Keep the release requests, bounded event
drain, local cleanup and disconnection, record acknowledgement per global
and retain all identity and non-master checks. Require new readiness
authorization before any further desktop attempt.

### Local acceptance

Compiled all private helpers. Seven focused tests, 244 qualification tests
and five desktop tests passed. The private mock server required host socket
credentials unavailable in the sandbox. Ruff lint and formatting passed
across 84 files. Documentation, storage, whitespace and `task check`
(99 tests) passed. Separate processes replayed the synthetic 32-read
capture byte identically. SHA-256 digests follow.

- Prepared manifest `df2df7c5830f3e10d71f36994b723d1943e7e5e5c5cad479b3c355d888274dba`
- Synthetic report `70a830116be7b0e5002cbecacdede6559b547fa6adacbe52d5d0900cf735e0ee`
- Native readiness `3fda7d24ffda4517e25916dcbd6d129bf9428e3eb4091d18dee8d66df0379bab`

Ignored build/m528 retains 2.1 MiB. All retained build/m527 file hashes
matched their pre-work values.

## M5.27 Native presentation timing capability preflight — 2026-12-22

### Stage 1 — Approved offline preparation

Built both private C++20 executables for [M5.27](m5.27.md). The prepared
manifest SHA-256 is
`07f084d8d708c9e92795c1c2b9a0257693ff68a7adb9ca394f27c98866298055`.
All 15 focused tests, 237 qualification tests and five desktop tests passed.
Ruff lint and formatting passed across 82 Python files. Documentation,
storage, whitespace and `task check` (99 tests) passed.

Separate Python processes replayed the same synthetic 32-read capture
under ignored build/m527/synthetic. The one and two reports matched byte
for byte with SHA-256
`8d9195e9fc1714efd56865180e032fe667d7160d28410c6b2a8f63f3e3fe2e05`.
Total retained M5.27 storage is 1.8 MiB. The synthetic evidence supports
no native capability or accuracy conclusion. C remains the reference.
M5.1 remains failed.

### Stage 2 — Separately approved and attempted once on 2026-12-22

**Inconclusive.** Verified the prepared manifest against the Stage 1 digest
and checked source and executable hashes before reserving the native capture.
The initial `hyprctl monitors -j` query exited with status 1. The retained
error gives no cause. Acquisition stopped after 15,735,961 ns. The focused
display was unverified. The helper never launched, so there was no DRM or
Vulkan inventory and zero sequence reads. No viewer, workload or retry ran.
C remains the reference and M5.1 remains failed.

The partial observations SHA-256 is
`e92ee5f0fd8ef5c08565c22085bbef954f192f1e8d6f920fbf40e25f6b0b9043`.
Independent replays one and two matched byte for byte with report SHA-256
`97bb749c4bd8c45bab5bef8eee8a20bf39e8fab349fdbbe018eef98c047baad2`.
Ignored build/m527 retains 1.8 MiB total, including 8 KiB for the native
capture and 8 KiB for both replays together.

**Recommendation.** Design a separately authorized desktop access check
before another timing attempt. Retain the monitor query diagnostics and
establish whether the launch context can supply existing non-master DRM
descriptors. The preparation shell listed none in `M527_DRM_FDS`. The
native attempt stopped before checking descriptors.

## M5.26 Independent presentation timing feasibility — 2026-12-22

**Request a bounded read-only capability preflight.** The [offline
investigation](m5.26.md) is inconclusive about native accuracy. No integrity
defect emerged. Neither independence nor retained extra precision has
been demonstrated. C remains the reference and M5.1 remains failed.
No live queries, native execution, builds or qualification changes occurred.

### Local provenance audit

Installed package identities from pacman describe the inspection host.
They do not prove historical runtime selection.

- **Demonstrated.** The M5.12 configuration identifies the NVIDIA RTX
  4080 Laptop Vulkan renderer and eDP-1. The output proxy is connection
  local. Neither establishes the display controller. The Qt 6.12.0 viewer
  checks monotonic time. [Observer callbacks](desktop/observer.h) retain
  integer seconds plus ns, both sequence words and sync_output. Wayland
  1.26.0-1 and wayland-protocols 1.50-1 stable presentation-time XML
  permit flip-based approximations. As [M5.25](#m525-native-presentation-timing-and-measurement-precision--2026-12-22)
  found, the first demonstrated grid in actual traced evidence is already
  in presented on the wire. All measured motion stamps lie on 1 µs ticks.
  Neither the conversion site nor the pre-conversion values are observed.
- **Demonstrated interfaces, plausible propagation.** Hyprland 0.57.2-5
  src/protocols/PresentationTime.hpp accepts monitor, timespec, refresh,
  64-bit sequence, flags and commit ID at onPresented. sendQueued takes
  timing and sequence. Aquamarine 0.16.0-2 output/Output.hpp SPresentEvent
  carries a timespec pointer, unsigned sequence, refresh, flags and commit
  ID. backend/DRM.hpp handlePageFlip accepts flip ID, unsigned sequence,
  seconds, **microseconds** and CRTC ID. Expansion by 1,000 would preserve
  the observed grid. Local declarations leave actual forwarding, fallback,
  sequence extension and commit selection unresolved.
- **Demonstrated representation boundary.** libdrm 2.4.134-1 drm.h and
  xf86drm.h expose monotonic flip seconds/tv_usec, 32-bit sequence and
  CRTC ID via page_flip_handler2. This ABI cannot transmit sub-µs detail.
  GET_SEQUENCE returns 64-bit sequence and signed sequence_ns for first
  pixel out. Queued sequence events have time_ns. Linux and headers
  7.3.9.arch1-1 include/drm/drm_vblank.h pairs count with ktime_t time
  and provides both event payloads in drm_pending_vblank_event.
  drm_crtc.h targets first active scanline with a driver error estimate.
  **Plausible** shared vblank measurement, with precision loss at flip
  encoding if finer time exists. The local header tree lacks drm_vblank.c.
  Common sampling, conversion rule, clock accuracy and extra bits in use
  remain **unresolved**.
- **Demonstrated conditional driver code.** In /usr/src/nvidia-620.85.02
  (nvidia-utils 620.85.02-1), src/nvidia-modeset/src/nvkms-rm.c
  GetVblankTimestamp reads GPU raster-generator semaphore ns, subtracts
  gpuCpuTimeDiff and adds triggerToActiveOffsetNs. nvkms-evo.c refreshes
  the sampled offset. Missing state can yield zero. Under kernel-open/
  nvidia-drm, nvidia-drm-crtc.c caches the callback value and returns
  ns_to_ktime or declines for core fallback. nvidia-drm-modeset.c can
  emit boot milliseconds before the first enabled interrupt, otherwise
  delegates to drm_crtc_send_vblank_event. The vblank parameter defaults
  false in nvidia-drm-os-interface.c. Active settings, controller,
  calibration error and historical branch are **unresolved**. The startup
  fallback alone would not explain the finer observed grid.

### Candidate feasibility

Levels follow the approved definitions. All currently available software
evidence is diagnostic (4). Higher levels below are conditional. No measured
end-to-end accuracy bound exists for any candidate.

| Observation and potential level | Time and relationship | Identity, access and cost | Failure and inference limit |
|---|---|---|---|
| CRTC sequence, possible 3 | First pixel estimate, ns field, verify monotonic epoch and shared origin | User primary node read access, connector to CRTC, counter anchors to feedback, repeated ioctl wakeups | Poll gaps, synthetic vblank or coarse source. Matched finer residues could locate quantization, cannot independently prove scanout |
| Page flip, 4 | Monotonic µs, plausible direct ancestor | Compositor DRM client owns events. Would need authorized in-process logging of CRTC, sequence and commit IDs, buffered callback overhead | Separate reader cannot assume access to another client's events. Wrap and fallback confound comparisons. Tests conversion only |
| Vulkan, 4 pending provenance | vulkan_core.h 1:1.4.370.0-1 declares GOOGLE_display_timing actual times and EXT_present_timing first pixel out/visible stages. KHR_calibrated_timestamps relates device ticks and host domains with maximum deviation | Require device, surface and stage support, present IDs linked to commits, output and refresh anchors, domain conversion and calibration calls. Query after measurement where possible | ns fields or device tick period give no panel accuracy. WSI may reuse feedback, omit records or add polling cost. Calibration alone has no display event |
| Kernel display events, 4 | Trace clock arrival and possible driver vblank payload, nominal ns, possibly same count/time | Would require trace access, verified clock, CRTC and atomic commit linkage back to application, per-event buffer writes | Interrupt delay, drops and perturbation. Scheduling diagnostics only unless a distinct bounded scanout latch establishes level 2 |
| Optical, possible 1 | Sensor clock, separately measured photons. Require ≤25 ns sampling interval and calibrated total ≤148 ns for both classes | Physical access, fast photodiode, common reference pulses before/after, coded frame marker and refresh reference at known panel row. External recording plus marker rendering cost | Bound detector bandwidth, threshold jitter, row scan delay, panel response and drift. PWM, repeated content or missing codes can defeat identity. Visibility at the sensor alone cannot date controller scanout |

### Historical replay and sensitivity

Verified M5.25 SHA-256
`0dfe38556a8ee1803ca90290152f6c42c97da2ea141405c261f1204caef146d2`,
50 processes, six separate preflights and 56,839 intervals including
53,775 uninterrupted. Joint extrema reproduce the 41 dependent, three
robust pass and two robust fail verdicts. Mixed C processes 01, 03, 19
and 45 fail throughout and stay separate.

| Symmetric radius in ns | Uninterrupted pass / fail / unresolved | Ambiguous twoPass / twoMiss | Mixed ambiguous twoPass / twoMiss |
|---|---|---|---|
| 0, 25, 50, 100, 125, 149 | 18 / 28 / 0 | 0 / 0 | 0 / 0 |
| 150, 200, 250, 350 | 3 / 28 / 15 | 487 / 0 | 599 / 0 |
| 351, 500 | 3 / 2 / 41 | 487 / 431 | 599 / 514 |

Other categories have zero ambiguity. At 149 ns the −298 ns gap can
reach equality, which passes. Retain the conservative 148 ns target.
At 351 ns a +702 ns miss can pass. From ±500 ns the minimum reductions
are 351 and 150 ns respectively. IDs follow M5.25.

| First change | Process IDs |
|---|---|
| Pass to fail at 150 | 02 06 13 14 15 16 17 18 20 21 23 28 32 38 44 |
| Fail to pass at 351 | 05 07 08 09 11 22 24 25 26 27 29 30 31 33 34 35 37 39 41 42 43 46 47 48 49 50 |
| None through 500 | Pass 04 12 40, fail 10 36 and the four mixed IDs |

Counts needing ≤149 / ≤350 ns respectively are reader-01 2/4,
publication-01 10/8, publication-02 3/14, C 8/14, D 7/12,
first 7/14 and second 8/12. Summary groups also retain every launch index.
A common offset cancels. Scaling gaps by ±1 or ±12 ppm leaves all 661
uninterrupted misses unchanged. At 2T, 12 ppm costs about 100 ns per
gap. Add independent bounded synchronization error to each endpoint
radius, so 100 ns plus 50 ns already exposes the first class. New central
timestamps could change either verdict direction.

Synthetic checks recovered tagged and untagged matches through wrap,
two intervening refreshes, delayed reversed delivery, truncation,
rounding and truncation followed by a 501 ns shift and rounding. The
independent case used +1 ppm, 7,324 ns true offset versus 7,321 estimated
and ±3 ns jitter. All recovered times covered truth. Missing frame 13
remained unmatched and a repeated sequence was rejected.

Two fresh runs (final-one and final-two under ignored build/m526)
matched byte for byte across 53 files each. Summary SHA-256 was
`2e789f5480e4b64cb4ecde315206aae98aa9b9ffc2566abe55bfce0e14dc9cc3`.
Each occupies 316 KiB. Including preliminary one and two, 1.3 MiB
is retained alongside 23 MiB of unchanged M5.25 outputs. Nine focused
tests, 222 qualification tests and five desktop tests passed. Ruff
lint and format passed across 79 files. Documentation, storage,
whitespace and `task check` (99 tests) passed.

## M5.25 Native presentation timing and measurement precision — 2026-12-22

**Design a native presentation precision and independent timing pilot.**
The [approved offline analysis](m5.25.md) found that 41/46 uninterrupted
processes could change verdict under either hypothetical microsecond model.
All five groups contributed. Keep C as reference. M5.1 remains failed.
The uncertainty changes deadline interpretation while preserving every
sequence skip.

### Evidence and clock audit

The M5.13 and M5.24 summary SHA-256 values reproduced exactly as
`814b715234a4c51d6fb740e67badb4548ad20f3aec7807d2ec5497c6f0006c1b`
and `eb0b3d1b3451c43b373c42aab2c18fb65ea0ed6075c8b07dd28e355f2e3f8afb`.
The 50 measured processes yielded 56,839 intervals. The 46 uninterrupted
runs accounted for 53,775 intervals, 1,356 skips and 1,383 lost refreshes.
The other four were mixed C. Traces remained separate. No isolated runs
entered this analysis.

The viewer checks CLOCK_MONOTONIC and samples its origin with clock_gettime.
The [observer](desktop/observer.h) combines high and low seconds, adds
integer ns after scaling seconds, combines both sequence words and retains
the final synchronized output. The [correlator](qualification/presentation.py)
translates those ns onto the startup clock. Every measured frame round-tripped
exactly. All 56,889 motion responses had output proxy 26 within their
respective connections, period 4,166,649 ns and flags 7 (vsync, hardware
clock and hardware completion). No missing, discarded, duplicate or reversed
motion feedback was found. Both timestamp and interval grids were 1,000 ns
with zero timestamp residue. The grid is visible already in traced Wayland
presented events. Hardware indications establish neither effective precision
nor where the grid originated. Untraced runs have no independent wire record.

Every uninterrupted affine and endpoint estimate was longer than recorded T.
The five group medians and all single omissions retained the positive direction.
Median absolute affine deviation was **50.699 ns** (range 48.862–52.484,
about 12.17 ppm at the median), well below 500 ns. Endpoint deviations had
median 50.750 ns and range 47.414–54.086. Retain recorded T. Median process
p95 absolute phase error was 57,471 ns recorded, 1,654 ns endpoint and
1,316 ns affine. The fitted periods are descriptive only.

Of 634 failing two-refresh gaps, 431 had residual +702 ns, 188 had +1,702
and 15 had +2,702. Of 695 passing gaps, 487 were at −298 ns. The dominant
failure therefore sits one grid step from the dominant pass, within ordinary
one-refresh variation (16,372 at −649 and 9,154 at +1,351 ns).
In matched seconds 18,698/41,316 overlapping sums crossed 2T (45.3%),
against 634/1,329 actual doubles (47.7%). The median within-process
difference was +2.30 percentage points, positive in 24/46. Crossing is
common even without losing a refresh. Overlapping sums share endpoints.

### Joint uncertainty

Exact replay reproduced both compliance fractions and 18 passes, 28 failures
among uninterrupted processes. All allowed corrections preserve ordering,
clock bounds, the 1.1T classification and stall gates. Reconstructed minimum
and maximum witnesses under nearest and truncation both gave 230–1,148
misses against 661 recorded. Of these, 431 could pass and 487 additional
passes could fail. Both models have identical correction width, so translating
every correction by 500 ns preserves all differences. M5.24 offsets +1,000
and −1,000 ns happened to yield the same totals and changed 26 and 15
verdicts respectively. Those independent shifts need not be attainable in
general. Mixed processes had 781 misses, 514 potential recoveries and 599
potential new misses individually, yet only 418–1,362 jointly. No probability
or actual correction is inferred.

IDs follow M5.24. Period columns show signed deviations in ns. The last
column gives the minimum symmetric radius in ns, with zero for an official
pass and a dash for unreachable through 500 ns. Both microsecond models
give the reported bounds and verdict. Robust passes were 04, 12 and 40.
Robust failures were 10 and 36 plus all mixed runs marked M.

| ID | Session/policy | Endpoint | Affine | Misses | Joint range | Verdict | Radius |
|---|---|---:|---:|---:|---:|---|---:|
| 01 M | reader-01/C | +52.17 | +52.50 | 277 | 152–479 | fail | — |
| 02 | reader-01/C | +52.42 | +52.43 | 2 | 1–12 | dependent | 0 |
| 03 M | reader-01/C | +51.58 | +52.31 | 94 | 57–175 | fail | — |
| 04 | reader-01/C | +53.25 | +52.48 | 5 | 3–11 | pass | 0 |
| 05 | reader-01/C | +51.58 | +52.37 | 26 | 8–39 | dependent | 351 |
| 06 | reader-01/C | +53.25 | +52.32 | 10 | 5–17 | dependent | 0 |
| 07 | reader-01/C | +54.09 | +52.42 | 25 | 10–41 | dependent | 351 |
| 08 | reader-01/C | +54.09 | +52.44 | 15 | 5–22 | dependent | 351 |
| 09 | reader-01/C | +51.58 | +52.44 | 24 | 8–39 | dependent | 351 |
| 10 | reader-01/C | +53.25 | +52.48 | 22 | 12–41 | fail | — |
| 11 | publication-01/C | +49.92 | +48.99 | 19 | 3–30 | dependent | 351 |
| 12 | publication-01/D | +47.41 | +48.87 | 6 | 2–11 | pass | 0 |
| 13 | publication-01/D | +48.25 | +48.86 | 5 | 1–17 | dependent | 0 |
| 14 | publication-01/C | +49.92 | +48.95 | 10 | 3–14 | dependent | 0 |
| 15 | publication-01/C | +49.08 | +49.01 | 11 | 4–20 | dependent | 0 |
| 16 | publication-01/D | +47.41 | +48.93 | 7 | 1–15 | dependent | 0 |
| 17 | publication-01/D | +48.25 | +48.88 | 9 | 2–13 | dependent | 0 |
| 18 | publication-01/C | +48.25 | +49.01 | 6 | 3–20 | dependent | 0 |
| 19 M | publication-01/C | +49.33 | +49.17 | 144 | 65–229 | fail | — |
| 20 | publication-01/D | +49.08 | +49.14 | 10 | 6–19 | dependent | 0 |
| 21 | publication-01/D | +49.08 | +49.20 | 10 | 4–19 | dependent | 0 |
| 22 | publication-01/C | +49.92 | +49.11 | 22 | 8–34 | dependent | 351 |
| 23 | publication-01/C | +50.75 | +49.25 | 8 | 2–20 | dependent | 0 |
| 24 | publication-01/D | +49.92 | +49.19 | 12 | 4–21 | dependent | 351 |
| 25 | publication-01/D | +50.17 | +49.39 | 15 | 5–25 | dependent | 351 |
| 26 | publication-01/C | +49.08 | +49.26 | 13 | 7–22 | dependent | 351 |
| 27 | publication-01/C | +49.08 | +49.39 | 12 | 5–14 | dependent | 351 |
| 28 | publication-01/D | +49.92 | +49.38 | 8 | 3–21 | dependent | 0 |
| 29 | publication-01/D | +51.00 | +49.34 | 14 | 5–28 | dependent | 351 |
| 30 | publication-01/C | +49.92 | +49.22 | 24 | 7–47 | dependent | 351 |
| 31 | publication-02/D | +50.75 | +50.70 | 20 | 5–28 | dependent | 351 |
| 32 | publication-02/C | +50.75 | +50.70 | 11 | 3–21 | dependent | 0 |
| 33 | publication-02/C | +49.08 | +50.61 | 20 | 5–26 | dependent | 351 |
| 34 | publication-02/D | +49.92 | +50.69 | 27 | 6–45 | dependent | 351 |
| 35 | publication-02/D | +50.75 | +50.51 | 20 | 7–32 | dependent | 351 |
| 36 | publication-02/C | +51.58 | +50.89 | 29 | 15–54 | fail | — |
| 37 | publication-02/C | +51.58 | +50.96 | 20 | 7–27 | dependent | 351 |
| 38 | publication-02/D | +49.33 | +50.91 | 7 | 2–15 | dependent | 0 |
| 39 | publication-02/D | +51.58 | +50.82 | 12 | 2–21 | dependent | 351 |
| 40 | publication-02/C | +50.75 | +50.87 | 5 | 3–8 | pass | 0 |
| 41 | publication-02/C | +53.25 | +50.79 | 18 | 7–30 | dependent | 351 |
| 42 | publication-02/D | +51.83 | +51.08 | 21 | 9–32 | dependent | 351 |
| 43 | publication-02/D | +51.58 | +50.92 | 15 | 5–21 | dependent | 351 |
| 44 | publication-02/C | +52.42 | +51.09 | 11 | 5–21 | dependent | 0 |
| 45 M | publication-02/C | +51.33 | +50.84 | 266 | 144–479 | fail | — |
| 46 | publication-02/D | +51.58 | +51.05 | 15 | 5–23 | dependent | 351 |
| 47 | publication-02/D | +50.75 | +51.10 | 13 | 2–28 | dependent | 351 |
| 48 | publication-02/C | +50.75 | +50.93 | 22 | 8–39 | dependent | 351 |
| 49 | publication-02/C | +51.58 | +51.08 | 13 | 3–21 | dependent | 351 |
| 50 | publication-02/D | +50.75 | +51.03 | 12 | 4–24 | dependent | 351 |

### Protocol preflights

All 5,896 primary requests including startup reconciled in order. All
5,894 available same-commit comparisons agreed on time, sequence, output,
period and flags. Reader every and publication-01 every each lacked the last
secondary response at shutdown. The primary request, target and commit
were still identified. Across six traces, 14 unread secondary startup
responses and 12 pending secondary requests were retained separately.
No timer association was missing for a measured interval.

Measured columns count ordinary intervals and skips relative to the prior
measured frame. Surface counts include startup and intervening buffers and
use the preceding surface presentation. The last column counts commits
without an attachment.

| Trace | Cadence | Agreements/primary | Ordinary | Skips | Late skips | Surface skips/timed | No attachment |
|---|---|---:|---:|---:|---:|---:|---:|
| reader-01 control | persistently alternating | 601/601 | 0 | 599 | 599 | 3/1929 | 1936 |
| reader-01 every | uninterrupted | 1160/1161 | 1118 | 41 | 0 | 44/1887 | 1894 |
| publication-01 every | mixed | 600/601 | 0 | 599 | 599 | 5/1930 | 1937 |
| publication-01 coalesced | uninterrupted | 1162/1162 | 1122 | 38 | 0 | 40/1890 | 1897 |
| publication-02 coalesced | uninterrupted | 1201/1201 | 1199 | 0 | 0 | 4/1929 | 1936 |
| publication-02 every | uninterrupted | 1170/1170 | 1137 | 31 | 0 | 33/1899 | 1906 |

Newly established stderr SHA-256 identities in table order follow.

- `159db46aa0a2ad0185e2c9ed27c9b150ed2dd79899bd2144a45381334eea72a9`
- `41f8ef3eaca7cf3ada6ba5ae15aa419727f76396c640b4b941ef7ce856952cff`
- `32e994cf04d96b7ec7577b375fb6ced11af8b0439d5c7cb0ac7ec8a4af672df6`
- `8f52aba43d1895554ae7db488beeb5c71bfed6d70b997b65c4080cde0e1e2daf`
- `e3b24d0fe1bd9023738e6a2d0a258dcdfd2d067d21d485d31e95700a5f6c209a`
- `7f8715344858763b817d51b9cb48240f1a28a48c634ba09fe11d0d2cfe533146`

Three uninterrupted traces across three sessions met coverage. All 110
skips and all 4,576 ordinary intervals in the four uninterrupted traces
had early targets. The first reader every skip targeted 500,351 ns before
the next boundary and presented 4,667,702 ns after target. Publication-01
coalesced included one early target with two residual losses. No ordinary
interval reached the next refresh with an apparently late target. Neither
margin interpretation changes these results. Commit timing fails the 75%
rule. In the alternating and mixed traces every measured pair contained an
intervening buffer. Their targets excluded one measured boundary with zero
residual loss. Relative to successive surface presentations all surface
skips had early targets. Constraints reveal intended scheduling only.
Latch time, GPU completion and untraced scheduling remain unknown.

### Proposed pilot and local acceptance

Seek an independently timestamped scanout or physical display transition
with demonstrated sub-microsecond resolution and a unique frame identifier.
Calibrate offset, rate and uncertainty against CLOCK_MONOTONIC before and
after each run. An observer sharing the original timestamp source cannot
settle precision. Interleave instrumented and uninstrumented C runs, buffer
records in memory and compare cadence, CPU cost and losses. Stop if source
independence or access fails, frame identity is ambiguous, clock error
obscures the 702 ns distinction, or observation shifts cadence. Optical
latency and display processing could mask scanout. No pilot was executed.

Both final replays matched byte for byte across 57 files. Summary SHA-256
was `0dfe38556a8ee1803ca90290152f6c42c97da2ea141405c261f1204caef146d2`.
Ignored outputs occupy 7.7 MiB each plus 7.6 MiB for the preliminary
replay. Original session directories occupy 68/88/90 MiB. Eleven focused,
213 qualification and five desktop tests passed. Ruff lint and format
passed across both suites. Documentation, storage, whitespace and
`task check` (99 tests) passed.

## M5.24 Native presentation deadlines — 2026-12-22

**Investigate native presentation timing and measurement precision together.**
The [approved analysis](m5.24.md) found material deadline sensitivity and
no reproducible pre-swap distinction for refresh loss. Keep C as reference.
M5.1 remains failed. Timing precision cannot explain lost refreshes.

Checkpoint `44ca03ae833e2f1d6d433312c5c18439b1091f81` preceded all edits
with a clean tree. Offline replay reproduced M5.13 SHA-256
`814b715234a4c51d6fb740e67badb4548ad20f3aec7807d2ec5497c6f0006c1b`,
all 50 pacing verdicts and 56,839 intervals. The 46 uninterrupted processes
provided 53,775 intervals, 1,356 skips and 1,383 lost refreshes. The first
increase of at least half a period occurred after swap in 1,316 skips.

### Deadline sensitivity

The raw grid was 1,000 ns throughout. With T = 4,166,649 ns, 8,333,000
passes and 8,334,000 fails. Pooled signed excess over 2T in ns follows.

| Class | Count | Median | p95 | p99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| One | 52419 | -4166298 | -4165298 | -4164298 | -4158298 |
| Two pass | 695 | -298 | -298 | -298 | -298 |
| Two fail | 634 | 702 | 1702 | 2702 | 2702 |
| Three plus | 27 | 4167702 | 4168702 | 4168702 | 4168702 |

431/634 two-refresh failures (68.0%) were within 1,000 ns. Adding 1,000 ns
flipped 26/46 processes (56.5%). Reader C stage 9 and second publication C
stage 2 still failed. Group columns show passes in reader C, publication-01
C/D and publication-02 C/D order. Zero is the unchanged official boundary.

| Offset ns | Intervals changed | Verdicts changed | Passes | R C | P1 C | P1 D | P2 C | P2 D |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| -2000 | 673 | 17 | 1 | 0 | 0 | 0 | 1 | 0 |
| -1000 | 487 | 15 | 3 | 1 | 0 | 1 | 1 | 0 |
| -500 | 487 | 15 | 3 | 1 | 0 | 1 | 1 | 0 |
| 0 | 0 | 0 | 18 | 3 | 4 | 7 | 3 | 1 |
| 500 | 0 | 0 | 18 | 3 | 4 | 7 | 3 | 1 |
| 1000 | 431 | 26 | 44 | 7 | 9 | 10 | 8 | 10 |
| 2000 | 619 | 27 | 45 | 8 | 9 | 10 | 8 | 10 |

### Matched results

Loss matched 1,349/1,356 cases to 1,323 distinct controls. All 46 processes
contributed. Boundary matched 330/634 to 250 distinct controls. Only
4/5/3/8/8 processes contributed across groups, below required coverage in
three groups. The local boundary comparison had zero contributors. There
were 92 unknown advance phases. Values are medians of process medians in
ns, with positive/negative process counts among contributors.

| Metric | Loss | +/− | Boundary | +/− |
| --- | ---: | ---: | ---: | ---: |
| Swap headroom | 11461.25 | 25/21 | 331 | 14/14 |
| Submission headroom | 8289.5 | 25/21 | -18723.5 | 12/16 |
| Advance to sync | -33531.5 | 19/27 | -7364 | 12/16 |
| Sync | 750 | 33/13 | -360 | 12/16 |
| Rendering | 2793.75 | 33/13 | -3189.75 | 9/19 |
| Submission spacing | -3074 | 23/23 | 37127 | 16/12 |
| Submission to swap | 6193.5 | 29/17 | 6098 | 18/10 |
| Remaining outcome | 4070700 | 46/0 | 2331 | 15/13 |

Loss swap headroom changed sign between 8 and 32 bins (+68,151.25 and
−23,393.5 ns). The unrestricted-second and local estimates were +15,725.5
and +8,531.25 ns. First and second launch estimates were +14,043 and
+10,611 ns, while C and D differed in sign (−40,949.5 and +35,967.25 ns).
No tested pre-swap metric reached either 85% agreement or 100,000 ns.
The post-swap association cannot distinguish GPU completion, compositor
latch or display scheduling. None was observed.

### Recurrence and recovery

There were 666 isolated and 690 clustered skips. Subsequent skip counts
at lags 1–12 were 1, 1, 30, 137, 23, 1, 18, 99, 107, 14, 8 and 32.
Lag four (137/1,349) exceeded every other rate in only 16 processes.
Per-second skips were 27/10,968, 292/10,741, 332/10,700, 356/10,677 and
349/10,689. The last four seconds together contained 1,329/42,807.

At offsets −1, 0, +1 and +2, medians across process nearest-rank medians
for swap headroom were 3.191, 3.105, −0.838 and 3.110 ms. Submission
spacing was 4.169, 4.247, 8.149 and 4.321 ms while presentation gaps were
4.167, 8.333, 4.167 and 4.167 ms. Presentation spacing typically recovered
as submissions slowed. These overlapping observations cannot establish cause.

### Process outcomes

IDs match compressed timelines. Within each group, entries follow stage
0–9. Each entry gives ID, misses and official pacing result (P/F).
Mixed trajectories carry an asterisk and are excluded from group totals.

- reader-01/C `01/277F* 02/2P 03/94F* 04/5P 05/26F 06/10P 07/25F 08/15F 09/24F 10/22F`
- publication-01/C `11/19F 14/10P 15/11P 18/6P 19/144F* 22/22F 23/8P 26/13F 27/12F 30/24F`
- publication-01/D `12/6P 13/5P 16/7P 17/9P 20/10P 21/10P 24/12F 25/15F 28/8P 29/14F`
- publication-02/C `32/11P 33/20F 36/29F 37/20F 40/5P 41/18F 44/11P 45/266F* 48/22F 49/13F`
- publication-02/D `31/20F 34/27F 35/20F 38/7P 39/12F 42/21F 43/15F 46/15F 47/13F 50/12F`

Mixed IDs 01, 03, 19 and 45 had their first substantial increase at
submission in 591/591, 208/213, 274/282 and 596/598 skips respectively.
This different timing pattern would distort the uninterrupted comparison.

### Local verification

Both independent runs (`replay`, `repeat`) matched byte for byte across all
51 files. Summary SHA-256 was
`eb0b3d1b3451c43b373c42aab2c18fb65ea0ed6075c8b07dd28e355f2e3f8afb`.
Ignored M5.24 outputs occupy 71 MiB, native session directories 68/88/90 MiB
and untouched M5.23 evidence 116 MiB. Nine focused tests, 202 qualification
tests, five desktop tests and Ruff lint and format across both suites passed.
Documentation, storage, whitespace and `task check` passed.

## M5.23 Controlled scheduling — 2026-12-22

**Interrupted and inconclusive. Keep C as reference and M5.1 failed.**
The [approved protocol](m5.23.md) stopped at launch 21 after 20 successful
inspections. All 21 viewer processes finished with 42 parent snapshots
and a 120.000210149 s session interval. No replacements or retries.
The supervisor indexed an absent M5.22 comparison on the fifth launch
of session two, a sham with 64 measured continuations and zero onsets.
The interrupted manifest records `KeyError('measurement/onset/10000')`
and 132 checksums. Its SHA-256 is
`a19ec6c3bcd80a345c522df19cbcbae0a25583fdf36a97e9fea1a6235481eec7`.
The corrected offline comparison retains the empty stratum. Full capture
and balanced replay remain closed.

### Descriptive prefix only

All 21 saved processes passed offline validation including warmup
ordinal 256, assignments, Vulkan associations, publication, calibration
and cadence. Only ten A and nine B contributed (8/8 in session one,
2/1 in session two versus six each required, 14 each overall).
Launch 17 had only eight controls and launch 21 no ordinary exposure.
No formal effect or carryover decision is possible.

Assignments cover all presentations from ordinal 256, control/selected.
The next columns give absolute onset fractions by assignment, selected
minus control in points, then the same difference excluding earlier
second deliveries. Last columns give selected elapsed return to release
and the difference of median return-to-swap durations in ns. A received
no intentional hold. Dashes indicate undefined probabilities.

| Launch | Assignments | Control | Selected | Δ pp | Temporal | Hold p50 | Hold p95 | Swap Δ |
|---|---|---|---|---|---|---|---|---|
| 1 A | 99/102 | 24/50 | 7/32 | -26.12 | -28.65 | 45 | 101 | -32 |
| 2 B | 96/112 | 5/22 | 13/14 | +70.13 | +70.13 | 232500 | 234005 | 232551 |
| 3 B | 101/102 | 7/15 | 13/13 | +53.33 | +57.14 | 232529 | 234299 | 232598 |
| 4 A | 103/99 | 11/26 | 13/37 | -7.17 | -1.45 | 44 | 120 | 3 |
| 5 B | 98/103 | 6/19 | 14/14 | +68.42 | +68.42 | 232564 | 234644 | 232742 |
| 6 A | 94/104 | 9/34 | 18/47 | +11.83 | +11.31 | 43 | 110 | 56 |
| 7 A | 99/101 | 10/50 | 13/49 | +6.53 | +5.07 | 45 | 120 | 12 |
| 8 B | 94/110 | 5/18 | 20/20 | +72.22 | +72.22 | 232423 | 235235 | 232596 |
| 9 B | 98/105 | 8/19 | 18/20 | +47.89 | +50.58 | 232479 | 232988 | 232504 |
| 10 A | 104/93 | 12/47 | 7/36 | -6.09 | -6.77 | 51 | 196 | -72 |
| 11 A | 100/100 | 10/46 | 16/47 | +12.30 | +12.61 | 47 | 109 | -59 |
| 12 B | 101/100 | 8/17 | 12/14 | +38.66 | +37.56 | 232511 | 233000 | 232549 |
| 13 A | 107/93 | 11/53 | 10/32 | +10.50 | +10.50 | 49 | 120 | -96 |
| 14 B | 88/108 | 3/11 | 15/16 | +66.48 | +66.06 | 232537 | 236428 | 232741 |
| 15 B | 110/89 | 5/17 | 15/17 | +58.82 | +57.25 | 232447 | 235047 | 232491 |
| 16 A | 114/89 | 12/35 | 7/20 | +0.71 | +5.77 | 40 | 53 | -38 |
| 17 B | 111/95 | 6/8 | 16/16 | +25.00 | +25.00 | 232393 | 233061 | 232500 |
| 18 A | 105/100 | 14/27 | 7/21 | -18.52 | -15.83 | 42 | 145 | -24 |
| 19 A | 106/98 | 12/29 | 13/22 | +17.71 | +20.11 | 47 | 91 | -55 |
| 20 B | 95/106 | 2/12 | 15/19 | +62.28 | +62.28 | 232472 | 233073 | 232168 |
| 21 A | 70/84 | 0/0 | 0/0 | — | — | 147 | 247 | -449 |

All nine contributing B differences were positive, median +62.28 points
(+58.82 and +62.28 by session, +66.48 AB and +53.33 BA). Single omissions
left +58.82 to +62.28. Temporal median was +62.28 (+57.25 and +62.28).
Six of ten A differences were positive, median +0.71 (+10.50 AB and
−6.09 BA). Paired differences among nine eligible pairs had median +56.59
(+56.59 and +44.57 by session, +55.98 to +56.59 after omissions).
The second session contributes just one eligible pair.

Across all available primary gaps, B selected had 151/163 onsets versus
55/158 controls. Twelve selected gaps remained ordinary. Of selected
second deliveries, six preceded return, 31 fell during hold and 114
followed release. Controls had two before and 53 after. A had 12 and
17 earlier deliveries selected and control respectively. No ties occurred.
All earlier deliveries accompanied onset. In B selected gaps median
advance and second delivery offsets from release were +487386 and
+11229 ns versus +242877 and +207592 for controls with available timing.

### Manipulation and timing

No requested holds in A or B controls. All ten B selected distributions
met the duration limits individually. Median swap separation among
contributors was 232551 and 232168 ns by session. The required 14
processes could not be demonstrated. Pooled nearest ranks in integer ns
describe calls only. Calibration uncertainty ranged from 15682 to 18105 ns.
Adjusted gaps account for 677 ns of hold beyond sampled swap in aggregate.

| Arm and interval | Median | p95 | p99 | Max |
|---|---|---|---|---|
| A control elapsed (1101) | 47 | 181 | 2852 | 4469 |
| A selected elapsed (1063) | 46 | 181 | 2668 | 4454 |
| B control elapsed (992) | 42 | 132 | 2986 | 4606 |
| B selected elapsed (1030) | 232497 | 233844 | 321804 | 403906 |
| B selected overshoot | 52497 | 53844 | 141804 | 223906 |
| B control downstream | 4940986 | 5371449 | 6949753 | 10517412 |
| B selected downstream | 4946138 | 5396364 | 6030837 | 10864550 |
| B control wrapper | 4941205 | 5371582 | 6949876 | 10517568 |
| B selected wrapper | 5178722 | 5629628 | 6264158 | 11099287 |
| B selected return to swap | 233345 | 235852 | 324338 | 405449 |
| B selected release to swap | 829 | 2182 | 6898 | 9996 |

Across ten complete launch pairs B lost 9–31 frames and gained
14.68–40.31 extras per 100 gaps in every pair. Across all launches
GPU incidence was 5/11 A and 3/10 B, quarter incidence 3/11 and 0/10.
Continuation medians among contributors were −3.59 A and +50.19 B.
The next two gap medians were +2.61 and +6.50 A versus −1.68 and
−8.16 B. With previous control, B median was +57.14 across ten defined
comparisons. B warmup, first half, final quarter and last 100 ms medians
were +60, +60, +60 and +50 across 8, 10, 10 and 6 defined comparisons.
No left-tail contrasts or adequately populated lead strata were available.
Separately, fresh sham M5.22 matching found 224/238 onsets with ten
positive medians (median 103490 ns) versus historical 354/419 and
178004 ns across 16. These comparisons cannot replace the missing launches.

**Recommendation. Prioritize native uninterrupted deadline investigation**
under the insufficient-evidence rule. The isolated artificial delay cannot
establish the cause of natural Vulkan latency or support production changes.
Historical reader 0 and 2 and publication 01 C4 and 02 C7 stayed mixed.
Uninterrupted native two-period misses persist (reader C 129, publication
C 125 and 149, D 96 and 162).

### Local verification

Preflight reproduced the 130-process history, M5.19 stopped prefix,
M5.18–M5.21 pins and exact M5.22 summary with 354/419 matches.
Two independent final prefix replays matched byte for byte across
21 compressed timelines and summary.json (SHA-256
`e61b0e06efe477355e552e76e2e9a01452f021b89eaf17474b3bb1e887a13279`).
Ignored build/m523 retains 116 MiB including 21 MiB of isolated evidence
and both initial and refined replay pairs. Eight focused, 193 qualification
and five desktop tests passed, along with both private C++ mocks and
Ruff lint and format across qualification and desktop.

## M5.22 Vulkan presentation timing and extra-render recurrence — 2026-12-22

**Recurrence passed. Keep C as reference and M5.1 failed.** The
[frozen experiment](m5.22.md) completed 32 fresh launches, 16 pairs,
64 parent snapshots and a 120.000171829 s idle. No retries or replacements.
Preflight replayed 130 historical processes, including exact M5.18,
M5.20 and M5.21 results, and validated the separate M5.19 stopped prefix.
Historical B matched 239/254 measured onsets with 16 positive medians
(13217 to 181831 ns). All results below use only the fresh cohort unless
explicitly identified as historical.

### Observer checks

Neither paired metric met M5.20 materiality. B minus A frames fell
1.711% (sessions −0.362%, −1.711%) and extras rose 2.535 per 100 gaps
(+2.043, +2.535). Each direction held in 10/16 pairs. Omission medians
ranged from −1.770 to −1.653% and +2.375 to +2.695. Pair 2 gained
13.21% frames and lost 16.60 extras per 100 gaps. Pair 3 lost 10.83%
and gained 21.88. GPU incidence was 4 A and 5 B (discordant pairs 2, 3,
15), quarter incidence 2 A and 3 B (2, 3, 10, 14, 15). Neither difference
reached three. This leaves possible smaller observer effects.

### Measured presentation before second delivery

All eight B processes per session qualified and all 16 medians were
positive. 354/419 onsets matched 221 distinct stable controls. The
combined median was 178004 ns, with 148255 and 197596 ns by session,
169742 and 178004 ns by AB and BA order. Every omission left 178004
or 180783 ns. Symmetric clipping changed no primary pair.

Rows give global launch, order, matched/total, distinct controls,
nonpositive pairs, nearest-rank paired differences in ns, symmetric
median and M5.21 unmatched full-call difference of medians.

| Launch | Order | Coverage | Controls | ≤0 | Median | p95 | p99 | Max | Symmetric | Unmatched |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | AB | 30/30 | 20 | 0 | 136029 | 435293 | 666406 | 666406 | 136029 | 147039 |
| 3 | BA | 21/27 | 15 | 0 | 178004 | 395344 | 399589 | 399589 | 178004 | 192300 |
| 5 | BA | 17/20 | 9 | 2 | 133144 | 331077 | 331077 | 331077 | 133144 | 158047 |
| 8 | AB | 20/27 | 12 | 0 | 169742 | 714458 | 1505957 | 1505957 | 169742 | 186328 |
| 9 | BA | 28/28 | 16 | 1 | 180783 | 494734 | 1200532 | 1200532 | 180783 | 214768 |
| 12 | AB | 26/26 | 18 | 1 | 148255 | 382647 | 441515 | 441515 | 148255 | 167074 |
| 14 | AB | 12/25 | 5 | 1 | 104138 | 389376 | 389376 | 389376 | 104138 | 165534 |
| 15 | BA | 24/30 | 16 | 2 | 149621 | 463333 | 834668 | 834668 | 149621 | 171982 |
| 17 | BA | 23/24 | 12 | 2 | 188730 | 471673 | 5183014 | 5183014 | 188730 | 167486 |
| 20 | AB | 16/21 | 10 | 4 | 183373 | 509918 | 509918 | 509918 | 183373 | 168782 |
| 22 | AB | 23/25 | 17 | 0 | 197596 | 854388 | 1360015 | 1360015 | 197596 | 231746 |
| 23 | BA | 25/28 | 15 | 0 | 139064 | 376875 | 388397 | 388397 | 139064 | 136377 |
| 26 | AB | 24/29 | 14 | 0 | 197626 | 638722 | 694350 | 694350 | 197626 | 200033 |
| 27 | BA | 23/31 | 12 | 2 | 235693 | 406245 | 425446 | 425446 | 235693 | 247194 |
| 29 | BA | 19/22 | 17 | 2 | 256936 | 429851 | 429851 | 429851 | 256936 | 253586 |
| 32 | AB | 23/26 | 13 | 1 | 219880 | 497609 | 1487353 | 1487353 | 219880 | 207520 |

Of the 354 linked onset calls, 283 returned before second delivery
and 71 were still active. No ties. All 18 negative differences came
from completed calls. Launch 29 gap 38 versus gap 35 gave −157812 ns.
The pooled distribution describes timing only. Reused controls and
repeated gaps do not supply independent votes.

| Pooled duration in ns | Median | p95 | p99 | Max |
| --- | ---: | ---: | ---: | ---: |
| Full onset | 5050484 | 5308918 | 6261888 | 9928073 |
| Clipped onset | 5048616 | 5293065 | 6261888 | 9928073 |
| Stable | 4862819 | 4976464 | 5004679 | 5016538 |
| Paired difference | 183370 | 448172 | 1360015 | 5183014 |

### Sensitivity and alternatives

Each row summarizes process medians in ns. Only the primary row imposes
the five-match and three-control minimum. Numeric suffixes give lead
tolerance in ns. Local uses at most ten gaps. Lead minimizes lead
difference first. First, quarter and final100 select case times.

| Comparison | Matches | Controls | Positive | Session 1 | Session 2 | Median | p95 | p99 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| measurement/continuation/10000 | 438 | 220 | 16/16 | 190754 | 227828 | 192679 | 486885 | 486885 | 486885 |
| measurement/onset/10000 | 354 | 221 | 16/16 | 148255 | 197596 | 178004 | 256936 | 256936 | 256936 |
| measurement/onset/25000 | 410 | 255 | 16/16 | 144829 | 197596 | 170844 | 254252 | 254252 | 254252 |
| measurement/onset/50000 | 418 | 258 | 16/16 | 146548 | 173497 | 168428 | 256936 | 256936 | 256936 |
| measurement/onset/final100 | 30 | 26 | 11/11 | 200727 | 146577 | 197596 | 334241 | 334241 | 334241 |
| measurement/onset/first | 191 | 133 | 16/16 | 165473 | 184099 | 178004 | 256936 | 256936 | 256936 |
| measurement/onset/lead | 354 | 208 | 16/16 | 147542 | 184099 | 175811 | 254204 | 254204 | 254204 |
| measurement/onset/local | 196 | 154 | 16/16 | 144829 | 162747 | 158591 | 305867 | 305867 | 305867 |
| measurement/onset/quarter | 74 | 58 | 15/15 | 134066 | 146577 | 145756 | 299503 | 299503 | 299503 |
| warmup/continuation/10000 | 42 | 33 | 14/14 | 114025 | 109726 | 114025 | 333286 | 333286 | 333286 |
| warmup/onset/10000 | 60 | 47 | 14/15 | 158762 | 215958 | 161870 | 289086 | 289086 | 289086 |

Continuation exceeded recovery in process medians but 11 of 438 matched
pairs went against the direction (498 candidates). Warmup matched 60/99
onsets with a contrary median at launch 23. Two tail onsets and three
tail continuations had no matches. The association persists near onset
and during continuation without identifying the trigger for recovery.

The unmatched measured presentation difference was positive in all
16 processes (median 171982 ns). Pre-submission pending rises were
more frequent at onset in 14, with exceptions at launches 8 and 20.
After matching, median process differences in publication lead and
rise relative to presentation entry were +396 and −1553 ns. Prior and
following armed presentation differences were +7436 and −28747 ns,
positive in only nine and six processes. Corresponding current submit,
acquire, fence wait, command completion, GPU execution and nominal
outside-call work changed by +21, +3, −5, +5, −32 and +529 ns.
Both calibration extremes retained +178539 ns median residual presentation
difference (all positive, process uncertainty 11811–13479 ns across arms).
M5.18 baseline pricing gave median final-quarter B count and duration
contributions of −175196 and −8980 ns per gap, rounded individually.

### Applicability and decision

The four historical mixed C processes (reader 0 and 2, publication 01 C4
and 02 C7) persisted through the end without recovery. Uninterrupted
reader C missed 129 two-period deadlines, publication C 125 and 149,
and D 96 and 162. No native Vulkan timing is available. Isolated host
durations cannot establish driver causality or explain native misses.

**Recommendation.** Design a narrowly controlled render-loop scheduling
experiment that varies presentation timing while holding publication
policy fixed. The pre-delivery difference survived matching and both
session checks. The counterexamples rule out treating a longer call
as necessary for every onset.

### Local verification

Two independent replays matched byte for byte across 32 compressed
timelines and summary.json (SHA-256
`f40f21e49063821aabadf5fa8cf52f0d4fc6173c031707355654f2cd142d3776`).
Ignored build/m522 retains 71 MiB including 24 MiB of isolated evidence.
After pinning the fresh manifest, two temporary replays reproduced all
output hashes. Passed 16 focused tests, 185 qualification tests, five
desktop tests, Ruff lint and format across both directories, documentation,
storage, whitespace and `task check` (99 tests).

## M5.21 extra-render onset and recovery — 2026-12-22

**Keep C as reference. M5.1 remains failed.** All 130 unique processes
passed [offline replay](m5.21.md), including exact M5.18 and M5.20 report
bytes and all 50 historical native cadence classifications and runs.
No new measurements or M5.19 prefix entered the comparison.

### Transition counts

Each onset starts a run after an ordinary gap. Extras include initially
extra gaps and continuations. W, M and T count warmup, measured and tail
onsets. Every isolated process had both onset and recovery.

| Cohort | Processes | W | M | T | Continuations | Recoveries | Extras |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M5.15 F | 8 | 51 | 233 | 0 | 210 | 287 | 500 |
| M5.16 F | 8 | 48 | 204 | 1 | 292 | 252 | 549 |
| M5.17 F across observers | 32 | 184 | 835 | 7 | 1157 | 1024 | 2204 |
| M5.20 control | 16 | 58 | 253 | 0 | 204 | 312 | 520 |
| M5.20 instrumented | 16 | 63 | 254 | 1 | 352 | 321 | 678 |
| Reader C | 10 | 1 | 1 | 0 | 1039 | 0 | 1041 |
| Publication 01 C | 10 | 0 | 1 | 0 | 272 | 0 | 273 |
| Publication 02 C | 10 | 1 | 0 | 0 | 834 | 0 | 835 |
| Publication 01 D | 10 | 0 | 0 | 0 | 0 | 0 | 0 |
| Publication 02 D | 10 | 0 | 0 | 0 | 0 | 0 | 0 |

Of 6,600 intervening renders, 5,559 advanced exact composition, zero
repeated and 1,041 reader renders lacked exact evidence. Publication
was the sole candidate in the 5,559 trace associations. This cannot
establish which update Qt serviced.

### What distinguished the gaps

In isolated runs the first publication after delivery was eligible at
all 2,192 onsets and 5,653 stable gaps. Both showed pending work at the
setter. After an extra render the additional barrier interrupted coverage.
The first publication failed continuity and motion request checks in all
2,215 continuations and 2,196 recoveries. Neither group entered the setter
pending. Early invalidation, explicit update, assignment and a publication
pending rise occurred in both groups. These signals identify the preceding
cadence but do not explain why it changes.

A pending rise before submission covered 619/1,563 historical onsets and
581/2,107 stable gaps. M5.20 A gave 153/311 and 562/1,917, B gave 145/318
and 515/1,629. It also covered 221/556 M5.20 continuations and 191/633
recoveries. Median matched measured onset increases in percentage points
were +25.29 and +16.62 in A, +25.61 and +8.28 in B by session. All four
stayed positive under single omissions. M5.15 session two and M5.16
session three instead gave −1.12 and −1.85 points. M5.17 A gave +8.23
and +13.13, sampled B +5.00 and +7.98.

Second delivery before next advance separated all isolated extra gaps
from ordinary ones. Only 70/629 M5.20 onsets had it before swap. Recovery
lost the second delivery despite the same publication eligibility failure
as continuation. Delivery is a marker of the change. The cause remains
unresolved.

### Timing before and after onset

M5.20 B matched process median differences in integer ns follow. Positive
counts are per session. Continuation compares to recovery. Only five first
session processes contributed that comparison during measurement.

| Measured linked presentation | Session 1 | Positive | Session 2 | Positive |
| --- | ---: | ---: | ---: | ---: |
| Prior armed, onset | 19832 | 8/8 | 11310 | 6/8 |
| Left armed, onset | 53868 | 8/8 | 59779 | 8/8 |
| Right armed, onset | 275 | 5/8 | 22668 | 8/8 |
| Left armed, continuation | 75395 | 4/5 | 64737 | 7/8 |

Left presentation remained longer in every measured process after
clipping at second delivery. Full-call omission medians spanned
53,868–86,421 and 59,779–94,555 ns. Clipped residual presentation
increased 53,568 and 61,035 ns under either calibration endpoint shift.
Corresponding left submit, acquire, fence wait, command completion and
nominal residual outside calls changed by +94/+85, +3/+1, +12/−8,
+12/+26 and +296/+46 ns. GPU execution changed by 0/−64 ns.

Of 254 measured onsets, presentation returned before second delivery in
220. A longer than ordinary median call completed before it in 181.
Using only elapsed call time by delivery, 214 exceeded that median,
leaving 40 exceptions and 659/1,326 stable counterexamples. The repaint
had already raised pending before presentation entry in 145 onsets and
during the call in 109. Launches 22 and 26 had shorter prior calls.
Warmup left medians increased in 6/8 and 7/7 matched processes, while
the prior median fell 11,313 ns in session one. Timing can accompany a
scheduling change without triggering the original request.

Baseline pricing reproduced the [M5.20 breakdown](#cadence-and-recommendation).
Count led seven of nine slower B processes. Launch 32 saved 1,570,538 ns
per gap on count while duration added 168,277 ns. Launches 2 and 17 were
led by remaining CPU work.

### Native transfer and decision

All four mixed C processes retained the second delivery through the end.
All four onset deliveries occurred after submission and before swap.
The table counts stable pre-submission pending rises in the same process,
phase and eligibility stratum. Reader eligibility is unknown.

| Session and run | Tick | Phase | Rise lead ns | Delivery after submission ns | Stable counterexamples | Extra run |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Reader 0 | 5 | warmup | 49586 | 48177 | 0/3 | 830 |
| Reader 2 | 1243 | measurement | 124194 | 166396 | 0/764 | 211 |
| Publication 01 C4 | 1109 | measurement | 77105 | 123660 | 1/313 | 273 |
| Publication 02 C7 | 9 | warmup | 99418 | 113637 | 3/7 | 835 |

Across phases there were 32 stable exceptions in reader C and 33 and 27
in publication C. Preserve [M5.10](m5.10.md)'s 343 ordinary exceptions
across its wider cohort and its competing alignment requests. A 50 µs
lead still excludes reader tick 5. Both publication onsets were eligible.
D deferred in 9,042 and 9,055 stable gaps, with replacement in 913 and
899. No D onset or native recovery was available for matching. Two
publication C recurrences cannot establish prevention by D.

Uninterrupted runs missed 129 two-period deadlines in reader C (8 runs),
125 and 149 in publication C (9 runs each), and 96 and 162 in D (10 each).
Native Vulkan host spans are unavailable. The isolated timing association
cannot explain these misses or establish native presentation behavior.

**One recommendation.** Design a separately approved Vulkan recurrence
experiment. The measured pre-delivery presentation difference held in
both sessions and all 16 processes. Test its recurrence independently of
publication lead. This finding does not establish driver causality or
justify a scheduling intervention.

### Local verification

Two independent replays compared byte for byte across all 130 compressed
timelines and summary.json. Both summary files had SHA-256
`cdafaa088635cb2b4eea2c8b7ad0191480ed48204b440d6c453ff029f1479b1e`.
Ignored build/m521 used 234 MiB including run1 and run2 (about 74 MiB
each) and two development passes (a and first, excluded from results).
Historical evidence was unchanged. Seven focused tests, 180 qualification
tests, five desktop tests, Ruff lint and format for both directories,
documentation, storage, whitespace and `task check` (99 tests) passed.

## M5.20 balanced Vulkan timing — 2026-12-22

**32/32 complete. Attribution remains inconclusive. Keep C and failed M5.1.**
The [approved schedule](m5.20.md) ran once with 16 matched pairs, a
120.000070 s idle and 64 parent snapshots. Both arms used calibrated F.
No historical launches entered the comparison. No retries or replacements.

### Observer interference

Median paired B minus A changes follow. Timing rows use µs. Session and
order columns are medians within each subset.

| Measure | Overall | Session 1 | Session 2 | AB | BA |
| --- | --- | --- | --- | --- | --- |
| Frames (%) | -3.506 | -0.345 | -8.197 | -2.942 | -4.034 |
| Extras per 100 gaps | +5.651 | +3.443 | +13.680 | +5.651 | +6.334 |
| GPU execution | +0.064 | +0.064 | +0.048 | +0.048 | +0.064 |
| Swap | +8.670 | +8.670 | +14.168 | +8.670 | +20.567 |
| Residual | +0.299 | +0.299 | +10.229 | +7.699 | -6.338 |
| CPU render | +1.413 | +1.727 | +1.254 | +1.115 | +2.650 |
| Publication | -126.897 | -198.009 | +57.904 | -177.075 | +57.904 |
| Startup composition | -932.888 | +255.422 | -3479.308 | -705.601 | -2315.627 |
| Startup swap | -949.442 | +242.677 | -3440.564 | -706.295 | -2269.760 |
| Forward | -73.487 | -1820.416 | +4704.333 | +4704.333 | -2148.465 |
| Reverse | +5923.064 | -1863.095 | +7315.641 | +4649.782 | +8252.145 |
| Motion | +3753.142 | -7661.989 | +6986.569 | +5780.632 | -570.090 |

Frames fell in 10 pairs and extras rose in 11. All omissions retained
the median directions, but neither reached 14 pairs or five units in
both sessions. Pair 5 lost 35.3% of frames and added 61.6 extras per
100 gaps. Pair 8 gained 20.6% and removed 26.1. The two metrics both
rose in pair 6 and frames tied in pair 7. Neither detector had a
discordant pair or an incidence flag. These checks do not establish
equivalence, particularly given the larger second-session changes.

### Process evidence and recurrence

Only launches 31 A and 32 B had sustained GPU increases, at 971.48
and 948.88 ms. Neither had a complete following 100 ms window for GPU
onset or its submission. All other detected onset windows were complete.
Neither arm had a quarter slowdown. Swap and residual onsets coincided
by process in 9 B and 18 A, neither with a GPU increase.

Counts below cover measurement. Changes compare first half to final
100 ms. Residual and clipped presentation changes are µs per render,
spacing and extra-count cost are µs per armed gap. The last column lists
positive return offsets in ns. A has no intercepted calls.

| Launch | Armed | Unarmed | Δ residual | Δ present | Δ spacing | Extra-count cost | Positive offsets |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 A | 154 | 8 | +8.37 | — | +33.83 | -250.62 | — |
| 2 B | 145 | 18 | +10.03 | +10.20 | +655.34 | +104.48 | none |
| 3 B | 156 | 6 | -37.73 | -37.86 | -293.72 | -188.95 | none |
| 4 A | 141 | 24 | -225.84 | — | -849.50 | -978.92 | — |
| 5 B | 135 | 30 | -351.89 | -351.33 | -2076.32 | -2224.80 | none |
| 6 A | 144 | 18 | -60.41 | — | -536.95 | -636.97 | — |
| 7 A | 145 | 15 | +170.16 | — | +1027.50 | +814.04 | — |
| 8 B | 144 | 22 | +126.27 | +126.04 | +958.57 | +697.76 | none |
| 9 B | 97 | 72 | +129.44 | +128.41 | +2643.27 | +2229.27 | none |
| 10 A | 150 | 19 | -58.35 | — | -433.19 | -667.54 | — |
| 11 A | 146 | 16 | -56.70 | — | +493.29 | +237.90 | — |
| 12 B | 147 | 20 | +80.64 | +80.41 | +1221.50 | +1043.56 | none |
| 13 A | 149 | 16 | -34.86 | — | -424.46 | -533.54 | — |
| 14 B | 149 | 13 | +82.03 | +82.03 | -255.79 | -200.91 | none |
| 15 B | 152 | 11 | +26.70 | +26.65 | +549.07 | +477.29 | none |
| 16 A | 126 | 42 | -18.38 | — | -20.43 | +54.26 | — |
| 17 B | 147 | 17 | -36.61 | -36.13 | +99.61 | -17.80 | none |
| 18 A | 140 | 23 | -6.46 | — | +320.57 | +459.85 | — |
| 19 A | 143 | 19 | +11.27 | — | -45.23 | +288.05 | — |
| 20 B | 147 | 16 | -111.52 | -111.52 | -415.04 | -523.03 | 110 |
| 21 A | 154 | 6 | -11.70 | — | -623.96 | -260.39 | — |
| 22 B | 146 | 16 | +55.44 | +55.57 | +964.19 | +971.70 | 67 |
| 23 B | 111 | 66 | +156.22 | +155.43 | +2518.40 | +2506.33 | none |
| 24 A | 125 | 47 | -179.64 | — | -2523.49 | -2722.79 | — |
| 25 A | 132 | 37 | +123.20 | — | +2352.25 | +2672.16 | — |
| 26 B | 115 | 55 | -30.22 | -30.24 | +688.18 | +717.83 | 49, 17, 4 |
| 27 B | 108 | 67 | +1.52 | +1.04 | -259.18 | -1461.05 | none |
| 28 A | 110 | 64 | -79.91 | — | -561.47 | -564.11 | — |
| 29 B | 125 | 47 | -35.24 | -35.75 | -1734.41 | -1770.87 | none |
| 30 A | 147 | 16 | +49.01 | — | -420.50 | -158.66 | — |
| 31 A | 114 | 56 | +113.61 | — | +1169.68 | +1138.33 | — |
| 32 B | 101 | 72 | +205.92 | +206.02 | -1871.95 | -1570.54 | none |

B recorded 7,282 presentation calls. All 2,673 measured B renders
linked unambiguously and all 2,125 armed gaps reconciled exactly.
Signed offsets ranged from −24,810 to +110 ns with median −913 ns.
Five returns crossed swap. There were no negative measured B residuals
or other-thread residual intersections.

In 32 B, mean GPU execution rose 10.5 µs. Full presentation rose
219.38 µs and its clipped portion rose 206.02 µs against 205.92 µs
residual growth. Outside time fell 0.10 µs. Armed and unarmed residuals
rose 146.46 and 289.66 µs, with presentation contributing 146.58 and
289.77 µs. Presentation alone cleared 75% for all three groups across
all nine calibration combinations. One B process in one session cannot
meet the three-process, two-session criterion. Neither detector supports
a dominance conclusion. Host timing cannot distinguish driver causes.

### Cadence and recommendation

Nine B processes had longer mean spacing. In seven, additional renders
priced at baseline were the largest positive contribution. In 2 and 17,
remaining CPU intervals contributed more. In 23 both count and duration
added cost (+2,506 and +124 µs per gap). Conversely, 32 had 31.1 fewer
extras per 100 gaps. Count saved 1,571 µs per gap despite 168 µs higher
intervening duration cost and 98 µs more previous swap time. Remaining
CPU intervals fell 568 µs. Thus the only B GPU increase accompanied
improved cadence.

**Recommendation.** Keep presentation blocking as a hypothesis and
defer render-loop changes until recurrence supports attribution. No
extension of this experiment is authorized.

### Local verification

Preflight reproduced M5.18 byte for byte (48 calibrated, nine increases,
seven quarter slowdowns) and the unchanged M5.19 prefix (three processes,
919 linked renders, 340 measured, 244 gaps, +3 and +37 ns). Pinned mock,
control environment, synthetic balanced analysis and live validation
passed. Two full checksum-verified replays matched byte for byte.
Ignored build/m520/ retains 38 MiB alongside 4.2 MiB in build/m519/.
Passed 173 qualification tests, five desktop tests, Ruff lint and format,
documentation, storage, whitespace and `task check`.

- Manifest SHA-256 `dd4c555c073afa7338a9b5eab051fa74dc93f6888d4e45afc9d41b180c6c85cb`
- Analysis SHA-256 `c552624daab14e1e61b27f4bde09c636fe8f6dd60667a1826e5e250e21ddbb10`

## M5.19 isolated Vulkan call timing — 2026-12-22

**Interrupted at 3 of 32. Retain C. M5.1 remains failed.** The single
approved [M5.19](m5.19.md) capture launched A, B, B in session one.
The first B passed live validation with 5,082 records and 461 linked
renders. The second B stopped the supervisor. No replacements, retries,
second session, native launches, continuous polling or product changes.

The initial validator incorrectly required presentation to return by the
reconstructed Qt swap boundary. On launch 3, zero-based render serials
392 and 439 returned 3 and 37 ns later. The viewer reads CLOCK_MONOTONIC
immediately before starting its elapsed timer. That separate sampling
can introduce a small offset. The exact offset is unknown. Offline replay
preserves both boundaries and clips the intersection. Query pairs, submit
and present links and their order checked out for all 919 instrumented
renders. All 340 measured instrumented renders and 244 armed gaps
reconciled exactly, including calibration shifts for the residual.
No trace overflow or other-thread residual overlap was observed.

### Descriptive evidence only

Changes compare first half with final 100 ms in µs per render. The final
column measures the portion of presentation within the residual. Error
is maximum selected calibration deviation plus absolute drift in ns.

| Launch | Armed | Unarmed | Error | Spacing onset ms | Residual change | Presentation overlap change |
| --- | --- | --- | --- | --- | --- | --- |
| 1 A | 112 | 63 | 16492 | 766.75 | +55.78 | unavailable |
| 2 B | 121 | 50 | 16513 | 588.73 | −141.53 | −141.52 |
| 3 B | 123 | 46 | 16819 | 578.41 | −61.53 | −61.33 |

All three spacing onsets had complete adjacent windows. None had a
sustained GPU increase, quarter slowdown, swap or residual onset.
Mean full presentation durations were 5.011 and 5.020 ms in B.
Armed and unarmed residuals fell by 135.62 and 162.77 µs in launch 2
and 26.30 and 182.19 µs in launch 3. Extras per 100 gaps fell from
44.07 to 30.77 in launch 2 and rose from 29.23 to 33.33 in launch 3.
In the latter, extra-render presentation cost increased 150.39 µs per
gap while mean spacing decreased 42.05 µs. Spacing alone remains
nonspecific. One completed pair cannot establish interference, and
these decreases cannot establish attribution for the historical increases.

Recommend a separately approved balanced run with the corrected
intersection check. Keep the original thresholds and require complete
paired evidence before attribution. No further run is authorized here.

### Local verification

Reproduced the M5.18 analysis byte for byte, including 48 calibrated
processes, nine sustained increases and seven quarter slowdowns. Built
the disposable layer and passed mock dispatch, concurrent capacity and
overflow tests. Two partial replays were byte-identical. Retained about
4.2 MiB under ignored `build/m519/`. Interrupted manifest SHA-256
`4aa3e85c2ac28239b4a17061d6a9dbd68e2c9e73dac2ff4af2b79b5c0c8596c1`.
Partial analysis SHA-256
`7061cc23fe757c3cc36e945be8ec6a0ce0f1cc040430975dd793141645939165`.
Passed 169 qualification and five desktop tests, Ruff lint and format,
documentation, storage, whitespace and `task check`. Full experiment
acceptance remains unmet.

## M5.18 GPU end to frame swap — 2026-12-22

**Retain C. M5.1 remains failed.** [M5.18](m5.18.md) locates most
additional swap time after the GPU ending marker. Additional unarmed
renders amplify the cadence loss. Prepare a separately approved isolated
Vulkan experiment timing submission, presentation, acquisition and
synchronization, retaining armed and unarmed labels. The unresolved
interval alone cannot identify a call, establish causation or support
native compositor or physical display conclusions.

### Process comparisons

Replayed pinned history through M5.17 and verified retained checksums.
Counts below cover measured renders and later-tick gaps. Changes are
medians of process mean changes in µs from first half to last 100 ms.
Residual columns use armed renders, grouped by sustained GPU detection.

| Source | Processes | Renders | Gaps | GPU / quarter flags | Residual with GPU flag | Residual without |
| --- | --- | --- | --- | --- | --- | --- |
| M5.15 | 8 | 1365 | 956 | 1 / 1 | +424 | +5 |
| M5.16 | 8 | 1361 | 913 | 1 / 1 | +394 | −36 |
| M5.17 A | 16 | 2745 | 1830 | 3 / 3 | +472 | −21 |
| M5.17 B | 16 | 2740 | 1877 | 4 / 2 | +350 | +11 |
| Combined | 48 | 8211 | 5576 | 9 / 7 | +424 | −1 |

All 5576 armed and 2635 unarmed render identities and 5576 gaps
reconciled exactly. No negative lead or residual occurred. Armed
residual changes ranged from +264 to +634 µs versus −242 to +96 µs
in the other 39. The table gives signed mean changes in µs for the
nine GPU cases. Swap and its three components use all renders.
Spacing sums the preceding armed swap, extra render count effect,
intervening duration effect and remaining time. Rounding is independent.

| Position | Swap | Lead | Execution | Residual | Spacing | Previous | Count | Duration | Remaining |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 15/31 | 446 | 7 | 21 | 418 | 3035 | 470 | 2646 | 400 | −481 |
| 16/31 | 391 | 6 | 21 | 363 | 2917 | 394 | 2775 | 323 | −575 |
| 17A/6 | 426 | 6 | 21 | 399 | 3777 | 454 | 2994 | 410 | −81 |
| 17A/7 | 481 | 6 | 21 | 455 | 3211 | 497 | 2851 | 416 | −553 |
| 17A/24 | 650 | 9 | 21 | 620 | 3613 | 645 | 2930 | 593 | −555 |
| 17B/5 | 454 | 6 | 20 | 427 | 3847 | 500 | 3188 | 381 | −221 |
| 17B/8 | 410 | 4 | 21 | 385 | 2748 | 429 | 2968 | 360 | −1009 |
| 17B/22 | 381 | 6 | 18 | 357 | 2560 | 282 | 2470 | 355 | −546 |
| 17B/23 | 303 | 6 | 21 | 276 | 2793 | 311 | 2540 | 312 | −370 |

Extras increased by about 50–63 per 100 gaps. At baseline cost this
accounts for 79–108% of the net spacing increase, with shorter remaining
time offsetting some growth. Both swap duration and render count matter.
The seven quarter cases show 80–104% from count.

Residual shares of increased mean swap time were 91.2–95.5% overall,
91.0–95.6% armed and 92.1–95.4% unarmed. For quarter slowdowns the
corresponding final-quarter shares were 92.2–95.0%, 92.4–95.4% and
92.8–94.7%. All three series passed in 9/9 and 7/7 at both uncertainty
extremes (process error 11.060–13.352 µs, applied twice). Lowest
conservative shares across series were 81.8% and 83.3%. Every omission
left 8/8 or 6/6 supporting processes. The groups overlap.

### Onsets and contrary evidence

Times in ms from measurement start. Swap and residual detected identical
submissions. The final columns give all-render mean residual changes
in µs between complete adjacent 100 ms windows centered as a pair on
each indicated onset.

| Position | GPU start | Swap and residual | Spacing | At GPU | At swap | At spacing |
| --- | --- | --- | --- | --- | --- | --- |
| 15/31 | 743.37 | 729.72 | 736.20 | 371 | 349 | 368 |
| 16/31 | 664.82 | 647.59 | 647.59 | 335 | 292 | 292 |
| 17A/6 | 812.37 | 795.57 | 501.90 | 430 | 362 | −13 |
| 17A/7 | 691.01 | 660.94 | 552.22 | 427 | 313 | −18 |
| 17A/24 | 712.20 | 683.22 | 505.41 | 369 | 332 | 54 |
| 17B/5 | 899.07 | 843.91 | 529.90 | 339 | 255 | −28 |
| 17B/8 | 661.39 | 644.00 | 627.13 | 404 | 341 | 290 |
| 17B/22 | 914.48 | 881.10 | 650.86 | incomplete | 286 | 39 |
| 17B/23 | 778.18 | 761.99 | 706.90 | 386 | 386 | 300 |

B5 and B22 lacked quarter flags. B22 lacked full post-onset coverage
for both GPU timestamps. Its telemetry transition overlapped the GPU
onset and followed the residual onset. Both sampled quarter cases had
P5 brackets after both onsets. Group starts preceded GPU detection by
14–55 ms and cannot establish temporal cause. Spacing also triggered
in 28/39 processes without GPU, swap or residual flags (6/7, 4/7,
10/13 and 8/12 respectively). Spacing alone remains nonspecific.

### Offline verification

Two replays were byte-identical. Detailed events, distributions, signed
changes, telemetry brackets and omission counts remain under ignored
`build/m518/` (6.7 MiB). Analysis SHA-256
`7943bbb8c24446cc37c957be266f5e57724d178d36e5b9fc2d086908041fe49e`.
Passed 159 qualification and five desktop tests, Ruff lint and format
checks, documentation, storage, whitespace and `task check`. No new
launches, polling, builds or native runs.

## M5.17 GPU state and late slowdowns — 2026-12-22

**Retain C. M5.1 remains failed.** [M5.17](m5.17.md) is inconclusive.
Only two sampled slowdowns met the quarter rule, below the minimum
of three. Both observed P5 brackets followed both timing onsets.
Two more measurement transitions occurred without quarter flags.
Reassess P5 as an indicator. Investigate GPU execution and submission
timing separately from presentation, queueing and synchronization under
separate approval. No extra runs, normalization or acceptance changes.

### Historical preflight

Replayed all 64 processes before capture. M5.15 positions 15 and 29–32
and M5.16 positions 23, 24, 31 and 32 reproduced the nine flags.
Both F cases were position 31. The first qualifying submissions were
743.35 and 664.79 ms, with calibrated starts at 743.37 and 664.82 ms.
None of the 14 unaffected F processes qualified. Other modes lack
GPU durations. Swap onsets occurred in all nine cases and also at
711.1 ms in unflagged M5.16 position 16. Spacing detected all nine
and 21/27 and 17/28 unaffected processes respectively. It has poor
specificity. These thresholds were exploratory on historical data.

First → last 100 ms bin, medians of process medians. Each affected
GPU series contains one F process. Full distributions and events
are in the local history.

| Experiment | Late | Swap ms | GPU µs |
| --- | --- | --- | --- |
| M5.15 | 5 | 4.916 → 5.414 | 10.50 → 31.26 |
| M5.15 | other 27 | 4.913 → 4.925 | 10.30 → 10.24 |
| M5.16 | 4 | 4.962 → 5.396 | 10.46 → 31.84 |
| M5.16 | other 28 | 4.933 → 4.899 | 10.27 → 10.27 |

### Sampling interference

All 32 isolated F launches completed once with valid correctness,
identity and calibration checks and empty stderr logs. The one idle
lasted 120.000087233 seconds. B minus A medians over 16 adjacent
pairs, split by session and order. The final column spans all 16
leave-one-out medians. Frequency uses a difference of proportions.

| Measure | Combined | S1 | S2 | AB | BA | Omission range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Frames % | +2.16 | +1.69 | +3.52 | +2.20 | +0.50 | +1.69 to +2.63 |
| Extras per 100 gaps | −3.87 | −3.87 | −3.85 | −3.87 | −1.96 | −4.96 to −2.78 |
| CPU render µs | +0.80 | +0.89 | +0.79 | −0.30 | +1.56 | +0.13 to +1.48 |
| GPU µs | +0.032 | −0.016 | +0.064 | +0.048 | −0.016 | +0.032 to +0.032 |
| Submission to swap µs | −37.19 | −33.74 | −37.19 | −37.19 | −34.77 | −40.81 to −33.57 |
| Publication µs | +158.42 | +273.66 | +85.38 | +80.09 | +201.36 | +86.12 to +230.72 |
| First composition ms | +0.81 | +1.73 | +0.37 | +0.62 | +2.99 | +0.74 to +0.87 |
| First swap ms | +0.95 | +1.83 | +0.28 | +0.64 | +2.87 | +0.70 to +1.20 |
| Forward ms | −5.94 | −3.58 | −11.61 | −9.56 | −1.54 | −7.49 to −4.39 |
| Reverse ms | +0.28 | +2.41 | −1.45 | −1.23 | +2.33 | −0.004 to +0.57 |
| Motion start ms | +0.13 | +4.68 | −11.47 | −14.54 | +8.24 | −2.76 to +3.01 |
| Late percentage points | −6.25 | −12.50 | 0 | 0 | −12.50 | −6.67 to 0 |

Ten pairs gained frames and eleven reduced extras. Neither met 14/16
or the session margins. Both directions survived every omission.
A had 3/16 flags and B had 2/16. Only pair 3 disagreed (1.6 A only).
Pairs 4 and 12 flagged both. This gives little evidence of material
suppression and cannot establish equivalence. Pre-run P5 counts were
9 A and 8 B. Post-run P5 was equally common at 8/16 each, including
many unflagged processes. Two flagged processes ended at P8.

### State and clock evidence

All 16 observers collected 50/50 measurement samples each with zero
missed periods across 5,517 collections. Maximum measurement gap
20.457 ms. The local analysis preserves all 88 observed changes,
including startup and exit, with brackets, phase labels, timing
comparisons and available 100 ms windows. Calibration allowances
were 12.505–13.352 µs. Collection brackets describe reported readings.
Device reporting lag is unknown. No exact hardware change time follows.

Every traversal and warmup sample showed P0 at 1665/9001 MHz
(graphics/memory). The following four B launches changed to P5
with memory at 810 MHz during measurement and remained P5 through
settlement. The other twelve stayed at P0 and the same clocks through
settlement. Process 2.1 had no changes anywhere.

| Launch | Observed bracket ms | Graphics MHz | Relative to GPU / swap / spacing onset | Late |
| --- | --- | ---: | --- | --- |
| 1.5 | 921.1–941.1 | 450 | after / after / after | no |
| 1.8 | 722.1–742.1 | 435 | after / after / after | yes |
| 1.8 | 962.1–982.1 | 405 | after / after / after, still P5 | yes |
| 2.6 | 909.9–930.0 | 450 | overlaps / after / after | no |
| 2.7 | 912.0–932.0 | 435 | after / after / after | yes |

Only the first 1.8 change had complete render windows on both sides
during measurement. GPU medians were already high at 30.94 → 31.87 µs.
Swap rose 5.269 → 5.375 ms, CPU render 39.06 → 45.45 µs,
publication 5.311 → 5.442 ms and spacing 11.062 → 11.582 ms.
Frames fell 10 → 9 and extras rose 80 → 100 per 100 gaps.
The other brackets lack 100 ms of subsequent render coverage.
In 2.7 the preceding window already measured 31.52 µs GPU and
5.430 ms swap. In 1.5 and 2.6 it measured 10.56 and 10.82 µs GPU
and 4.979 and 4.911 ms swap respectively.

In all seven processes with a sustained GPU increase the swap detector
also fired, 16–55 ms earlier by group start. Five met both quarter
thresholds. The two later increases in 1.5 and 2.6 raised final-bin
latency without meeting both quarter thresholds. Across the seven,
first-to-last bin GPU medians increased about 20–21 µs while swap
medians increased 342–626 µs. GPU duration alone cannot explain that
difference. Group onset can lead individual changes. Spacing fired
25 times. No causal ordering can be inferred.

### Individual measurements

Session.position and condition, tick frames, extras per 100 gaps,
measurement medians in µs, onset times in ms from measurement start,
post-run P-state number and quarter flag. A dash denotes no detection.

| Launch | Frames | Extras | CPU / GPU / swap / publication | GPU / swap / spacing | P | Late |
| --- | ---: | ---: | --- | --- | ---: | --- |
| 1.1 A | 118 | 47.5 | 41.40 / 10.37 / 4961.06 / 4962.20 | — / — / 509.1 | 0 | no |
| 1.2 B | 120 | 42.5 | 44.28 / 10.34 / 4912.70 / 5192.92 | — / — / — | 5 | no |
| 1.3 B | 115 | 50.4 | 42.48 / 10.37 / 4938.77 / 4949.04 | — / — / 526.8 | 5 | no |
| 1.4 A | 118 | 44.1 | 40.83 / 10.43 / 4915.09 / 1016.32 | — / — / 562.5 | 5 | no |
| 1.5 B | 117 | 47.0 | 40.58 / 10.53 / 4950.42 / 1889.11 | 899.1 / 843.9 / 529.9 | 5 | no |
| 1.6 A | 114 | 52.6 | 38.63 / 10.59 / 5022.06 / 1900.05 | 812.4 / 795.6 / 501.9 | 5 | yes |
| 1.7 A | 108 | 58.3 | 42.39 / 10.66 / 5012.68 / 5277.79 | 691.0 / 660.9 / 552.2 | 5 | yes |
| 1.8 B | 108 | 55.6 | 41.67 / 10.78 / 5029.56 / 5161.46 | 661.4 / 644.0 / 627.1 | 8 | yes |
| 1.9 B | 120 | 42.5 | 41.31 / 10.40 / 4917.65 / 5148.63 | — / — / 692.1 | 0 | no |
| 1.10 A | 122 | 37.7 | 39.43 / 10.43 / 4936.78 / 1498.99 | — / — / 570.8 | 0 | no |
| 1.11 A | 108 | 53.7 | 43.64 / 10.34 / 4991.64 / 777.65 | — / — / 503.2 | 0 | no |
| 1.12 B | 121 | 41.3 | 41.63 / 10.37 / 4937.01 / 1795.67 | — / — / 504.2 | 0 | no |
| 1.13 A | 118 | 44.1 | 40.97 / 10.37 / 4906.69 / 5273.37 | — / — / 592.9 | 5 | no |
| 1.14 B | 120 | 42.5 | 41.10 / 10.43 / 4934.64 / 5132.16 | — / — / 602.0 | 5 | no |
| 1.15 B | 124 | 37.1 | 40.80 / 10.37 / 4881.89 / 5235.81 | — / — / — | 5 | no |
| 1.16 A | 119 | 43.7 | 41.17 / 10.37 / 4932.30 / 4919.22 | — / — / 602.7 | 5 | no |
| 2.1 B | 113 | 52.2 | 41.27 / 10.50 / 4966.32 / 5120.39 | — / — / 518.3 | 0 | no |
| 2.2 A | 116 | 49.1 | 41.16 / 10.40 / 4956.27 / 5034.27 | — / — / — | 5 | no |
| 2.3 A | 111 | 53.2 | 44.69 / 10.40 / 4960.93 / 1786.99 | — / — / 610.4 | 5 | no |
| 2.4 B | 114 | 51.8 | 37.86 / 10.43 / 4990.67 / 4964.73 | — / — / 595.5 | 5 | no |
| 2.5 A | 120 | 40.8 | 39.75 / 10.40 / 4949.57 / 1434.20 | — / — / 735.8 | 5 | no |
| 2.6 B | 117 | 44.4 | 42.16 / 10.56 / 4916.01 / 1877.78 | 914.5 / 881.1 / 650.9 | 5 | no |
| 2.7 B | 113 | 51.3 | 40.72 / 10.43 / 4969.92 / 5336.37 | 778.2 / 762.0 / 706.9 | 5 | yes |
| 2.8 A | 103 | 64.1 | 39.25 / 10.56 / 5027.51 / 5251.74 | 712.2 / 683.2 / 505.4 | 8 | yes |
| 2.9 A | 113 | 53.1 | 42.77 / 10.34 / 4963.08 / 5029.48 | — / — / — | 0 | no |
| 2.10 B | 120 | 40.8 | 41.44 / 10.40 / 4897.50 / 4958.93 | — / — / 514.0 | 0 | no |
| 2.11 B | 119 | 42.0 | 41.99 / 10.40 / 4949.32 / 1650.75 | — / — / — | 0 | no |
| 2.12 A | 124 | 40.3 | 42.24 / 10.34 / 4925.56 / 5078.02 | — / — / 526.2 | 0 | no |
| 2.13 B | 120 | 45.0 | 41.31 / 10.40 / 4917.20 / 5047.68 | — / — / — | 0 | no |
| 2.14 A | 115 | 51.3 | 37.43 / 10.27 / 4987.94 / 2004.39 | — / — / 500.4 | 0 | no |
| 2.15 A | 103 | 69.9 | 37.63 / 10.27 / 5029.77 / 4975.54 | — / — / — | 0 | no |
| 2.16 B | 116 | 48.3 | 40.14 / 10.30 / 4988.96 / 1581.88 | — / — / 528.1 | 0 | no |

### Local evidence

The isolated manifest binds 32 viewer records, 64 snapshots, 16
observer files and one interval under ignored `build/m517/`.
Reused the [M5.16 binary and GPU identities](#m516-isolated-timing-stability--2026-12-22).
M5.13–16 historical checksums were unchanged. Two offline replays
produced byte-identical analysis.

- Manifest SHA-256 `858f039b0c78560c1a3ce44cae4b0c0487273743601a02e9398639411449d116`
- Analysis SHA-256 `44f895b7c14ed8622d66975fcd8e52f75f78390c8c2ae934439f853bf55e4210`

Passed 153 qualification tests, five desktop tests and Ruff lint and
format checks across both suites. Documentation, storage, whitespace
and all 99 tests in `task check` passed.

## M5.16 isolated timing stability — 2026-12-22

**Retain C. M5.1 remains failed.** Short sessions did not prevent late
slowdowns. Investigate execution conditions and power-state transitions
under separate approval before pursuing native timing or probe changes.
All 32 [approved launches](m5.16.md) completed once with clean logs
and valid correctness and calibration evidence. No native work.

### Stability

The gaps between eight-launch sessions measured 120.000108225,
120.000066341 and 120.000138573 seconds. Frame medians spanned 6 frames
or 5.15% of the overall median of 116.5. Rate medians spanned 6.50 extras
per 100 gaps. Both exceeded the stability limits. No session lost 5%
of median frames between blocks. Only session 3 added at least five
extras per 100 gaps. The drift check passed.

Four processes slowed down (3.7 B, 3.8 O, 4.7 F, 4.8 S). All four
ended in P5 and all 28 others ended in P0. Two of 30 starting in P0
and both starting in P5 slowed down. In M5.15 the corresponding counts
were 5/5 post-P5, 0/27 post-P0, 3/4 pre-P5 and 2/28 pre-P0. Historical
preflight found exactly 1.15 and 2.13–2.16. Only global launches 31
and 32 repeated the pattern. Keep post-P5 as an observational indicator.
Snapshots cannot locate a transition within motion or establish cause.
The change from five to four cases cannot be attributed to idle placement.

Session columns give medians and second minus first block changes.
Mode columns give minimum / median / maximum frames. Keep the 147-frame
O result in session 3 along with all other observations.

| Session | Frames | Rate | Block Δ frames % | Block Δ rate | O | B | S | F |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 114.5 | 47.58 | -0.43 | 3.62 | 112 / 115.5 / 119 | 111 / 113.5 / 116 | 115 / 117 / 119 | 110 / 112 / 114 |
| 2 | 113.5 | 48.02 | 3.17 | -4.78 | 114 / 118 / 122 | 107 / 110 / 113 | 111 / 116 / 121 | 107 / 111 / 115 |
| 3 | 119.5 | 42.68 | -2.07 | 5.03 | 110 / 128.5 / 147 | 117 / 117 / 117 | 120 / 121.5 / 123 | 119 / 119.5 / 120 |
| 4 | 118.0 | 41.53 | -2.12 | 4.39 | 118 / 121 / 124 | 118 / 120 / 122 | 107 / 109 / 111 | 109 / 114 / 119 |

### Probe effects

Pairs are left minus right. Triples show the two balanced replicates and
combined medians. Rate is extras per 100 gaps. Order splits show left
first / right first. Omission ranges cover all eight block omissions.

| Pair | Frames % | Rate | Render µs | Order % | Omission range % |
| --- | --- | --- | --- | --- | --- |
| BO | -6.43 / -0.81 / -3.88 | +6.80 / +3.97 / +5.57 | +9.30 / +8.98 / +9.28 | +1.79 / -7.05 | -6.14 / -1.61 |
| FB | -0.45 / +1.28 / +0.42 | +3.72 / -2.24 / -0.82 | -0.20 / -1.84 / -0.82 | +1.74 / -1.31 | +0.00 / +0.85 |
| FO | -5.94 / -5.62 / -5.94 | +11.01 / +10.75 / +11.01 | +9.29 / +8.83 / +9.22 | -5.94 / -3.36 | -6.14 / -5.74 |
| FS | -4.22 / +0.93 / -0.43 | +6.97 / -1.18 / +0.13 | -0.19 / -0.41 / -0.26 | -0.69 / -0.43 | -0.87 / +0.00 |
| SB | +3.17 / -1.68 / +0.85 | -1.78 / -0.27 / -1.78 | 0.00 / -0.91 / -0.42 | +3.85 / -3.40 | -0.86 / +2.56 |
| SO | +1.34 / -9.82 / -2.97 | -1.52 / +17.44 / +4.66 | +8.74 / +9.24 / +9.16 | +4.41 / -11.36 | -5.93 / +0.00 |

None met the seven-of-eight cadence rule. F versus O lost frames and
added extras in only five blocks despite both replicate medians crossing
both margins and consistently negative frame medians under omission.
B versus O reversed frame direction by order. No opposite replicate
medians both reached the diagnostic margins. Boundary CPU cost repeated
in all eight blocks (B versus O +5.71 to +17.43 µs). Setup and recording
showed no consistent added render CPU cost. Equivalence remains unproven.

### Launch comparisons

Current and M5.15 observations at matching global positions are separate.
Quarter values run earliest to latest. Swap is median submission to swap.
P columns give current GPU performance state numbers.

| Launch | Frames | Rate | Quarter frames | Quarter swap ms | P pre/post | M5.15 launch | Frames | Rate | Quarter frames | Quarter swap ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1.1 O | 119 | 42.86 | 28 30 30 31 | 4.92 4.91 4.90 4.96 | 0/0 | 1.1 | 121 | 42.15 | 31 30 29 31 | 4.94 4.95 4.92 4.94 |
| 1.2 B | 111 | 47.75 | 26 28 28 29 | 4.93 4.99 4.91 4.94 | 0/0 | 1.2 | 115 | 48.7 | 24 28 31 32 | 5.13 4.95 4.92 4.91 |
| 1.3 F | 110 | 58.18 | 28 28 27 27 | 4.99 4.96 5.04 4.98 | 0/0 | 1.3 | 124 | 37.9 | 28 33 33 30 | 4.97 4.94 4.91 4.91 |
| 1.4 S | 119 | 41.18 | 29 30 30 30 | 4.89 4.93 4.89 4.86 | 0/0 | 1.4 | 114 | 46.49 | 28 28 28 30 | 4.92 4.98 5.01 4.93 |
| 1.5 B | 116 | 47.41 | 28 28 28 32 | 4.97 4.93 4.98 4.97 | 0/0 | 1.5 | 124 | 35.48 | 32 30 32 30 | 4.87 4.96 4.90 4.95 |
| 1.6 S | 115 | 50.43 | 29 30 29 27 | 4.95 4.91 4.95 4.99 | 0/0 | 1.6 | 119 | 44.54 | 28 31 30 30 | 5.01 4.90 4.95 4.92 |
| 1.7 O | 112 | 51.79 | 26 29 30 27 | 5.02 4.96 4.93 4.94 | 0/0 | 1.7 | 122 | 39.34 | 31 28 32 31 | 4.95 4.94 4.94 4.96 |
| 1.8 F | 114 | 47.37 | 31 28 28 27 | 4.94 4.93 4.98 4.91 | 0/0 | 1.8 | 123 | 39.02 | 30 34 31 28 | 4.89 4.89 4.91 4.95 |
| 2.1 S | 121 | 43.8 | 29 29 34 29 | 5.02 4.97 4.95 4.98 | 0/0 | 1.9 | 112 | 53.57 | 28 27 30 27 | 4.92 5.00 4.94 4.93 |
| 2.2 F | 107 | 63.55 | 24 24 29 30 | 5.08 5.03 5.00 4.95 | 0/0 | 1.10 | 118 | 44.92 | 26 31 29 32 | 4.99 4.83 4.90 4.84 |
| 2.3 B | 107 | 56.07 | 27 26 28 26 | 4.95 5.03 4.97 4.98 | 0/0 | 1.11 | 124 | 34.68 | 31 32 31 30 | 4.92 4.92 4.86 4.89 |
| 2.4 O | 114 | 47.37 | 28 29 29 28 | 4.99 4.96 4.98 4.85 | 0/0 | 1.12 | 125 | 36.0 | 33 31 29 32 | 4.90 4.89 4.93 4.92 |
| 2.5 F | 115 | 45.22 | 28 32 28 27 | 4.96 4.92 5.01 4.97 | 0/0 | 1.13 | 121 | 39.67 | 32 29 30 30 | 4.93 4.92 4.96 4.95 |
| 2.6 O | 122 | 38.52 | 30 31 31 30 | 4.97 4.92 4.90 4.87 | 0/0 | 1.14 | 124 | 37.1 | 32 31 31 30 | 4.94 4.90 4.97 4.96 |
| 2.7 S | 111 | 52.25 | 26 28 28 29 | 5.06 4.95 5.00 4.99 | 0/0 | 1.15 | 111 | 52.25 | 31 30 28 22 | 4.95 4.87 4.97 5.40 |
| 2.8 B | 113 | 48.67 | 29 28 28 28 | 4.94 4.96 4.94 4.99 | 0/0 | 1.16 | 115 | 47.83 | 31 27 28 29 | 4.85 5.00 4.88 4.91 |
| 3.1 F | 119 | 43.7 | 33 31 27 28 | 4.90 4.88 4.96 4.98 | 0/0 | 2.1 | 116 | 47.41 | 31 28 30 27 | 4.84 4.93 4.94 4.98 |
| 3.2 O | 147 | 11.56 | 37 36 38 36 | 4.88 4.87 4.88 4.88 | 0/0 | 2.2 | 118 | 42.37 | 30 31 27 30 | 4.94 4.93 4.99 4.96 |
| 3.3 S | 123 | 35.77 | 30 31 30 32 | 4.91 4.87 4.89 4.86 | 0/0 | 2.3 | 123 | 38.21 | 30 30 33 30 | 4.96 4.96 4.93 4.94 |
| 3.4 B | 117 | 45.3 | 28 33 27 29 | 4.96 4.88 4.90 4.96 | 0/0 | 2.4 | 115 | 46.96 | 29 29 27 30 | 4.92 4.95 4.93 4.90 |
| 3.5 S | 120 | 38.33 | 29 30 31 30 | 4.97 4.95 4.80 4.82 | 0/0 | 2.5 | 123 | 37.4 | 31 31 30 31 | 4.87 4.84 4.96 4.93 |
| 3.6 F | 120 | 41.67 | 30 29 30 31 | 4.87 4.91 4.87 4.80 | 0/0 | 2.6 | 122 | 40.16 | 27 31 32 32 | 4.95 4.89 4.87 4.84 |
| 3.7 B | 117 | 47.86 | 33 33 29 22 | 4.93 4.83 4.93 5.37 | 0/5 | 2.7 | 118 | 45.76 | 27 28 30 33 | 4.96 4.98 4.92 4.85 |
| 3.8 O | 110 | 50.91 | 30 30 29 21 | 4.97 4.92 4.93 5.30 | 5/5 | 2.8 | 113 | 51.33 | 28 26 30 29 | 4.97 5.00 4.98 4.93 |
| 4.1 B | 118 | 42.37 | 29 29 31 29 | 4.93 4.93 4.91 4.94 | 0/0 | 2.9 | 119 | 45.38 | 29 28 33 29 | 4.93 4.99 4.95 5.00 |
| 4.2 S | 111 | 51.35 | 29 26 27 29 | 4.93 4.99 4.95 4.90 | 0/0 | 2.10 | 122 | 40.16 | 31 29 33 29 | 4.93 4.90 4.83 4.93 |
| 4.3 O | 118 | 40.68 | 29 28 30 31 | 4.97 4.92 4.92 4.90 | 0/0 | 2.11 | 117 | 46.15 | 31 27 28 31 | 4.93 4.97 5.00 4.95 |
| 4.4 F | 119 | 39.5 | 30 29 30 30 | 4.89 4.81 4.90 4.92 | 0/0 | 2.12 | 122 | 39.34 | 31 32 29 30 | 4.97 4.90 4.92 4.90 |
| 4.5 O | 124 | 31.45 | 31 33 32 28 | 4.90 4.88 4.88 4.91 | 0/0 | 2.13 | 100 | 70.0 | 26 28 25 21 | 4.99 4.96 5.07 5.45 |
| 4.6 B | 122 | 37.7 | 30 31 29 32 | 4.89 4.85 4.92 4.94 | 0/0 | 2.14 | 102 | 64.71 | 28 26 27 21 | 4.97 4.99 4.98 5.42 |
| 4.7 F | 109 | 54.13 | 27 31 30 21 | 4.94 4.94 5.00 5.38 | 0/5 | 2.15 | 110 | 57.27 | 30 29 29 22 | 4.89 4.97 4.96 5.36 |
| 4.8 S | 107 | 59.81 | 26 32 27 22 | 4.97 4.90 5.10 5.31 | 5/5 | 2.16 | 108 | 55.56 | 29 31 27 21 | 4.91 4.92 5.00 5.38 |

### Timing and environment

First composition ranged from 28.92 to 44.47 ms and swap from 33.99 to
49.53 ms. Forward and reverse traversals took 974–1004 and 964–1000 ms.
Measurement began at 2237–2283 ms. Process median publication latency
ranged from 0.91 to 6.06 ms. No stale frames, preparations, paints or
uploads occurred during resident scrolling. CPU, GPU and prepared
residency stayed at 21,300,480, 17,040,384 and 97,362 bytes.

S and F setup took 46.70–56.30 µs and calibration took 63.16–87.48 µs.
Selected deviations ranged from 1536 to 2176 ns with signed drift from
−11,085 to −9439 ns. F process median GPU durations were 10.30–10.69 µs.

Across snapshots graphics clocks ranged from 345 to 1665 MHz, memory
from 405 to 9001 MHz, temperature from 44.11 to 54.91 °C and utilization
from 0 to 6%. Retained the suspicious 593.21 W pre-launch reading at
the start of every session. Post-launch power ranged from 23.68 to
30.95 W. Pre-launch one-minute load was 0.53–2.02, CPU busy 2.54–5.86%
and CPU some-pressure total changes 6800–13330 µs. Across 32 processes
frame Spearman correlations were −0.837 with median swap latency,
+0.411 with post graphics clock, +0.106 with post temperature and
+0.293 with CPU busy. No clock adjustment or normalization.

### Evidence and checks

Retained 19 MiB locally under ignored `build/m516/`. The manifest covers
all 32 launches, 64 snapshots and three measured intervals. Both offline
replays produced byte-identical analysis. The M5.13 report, M5.14 analysis
and M5.15 manifest and analysis retained their [recorded SHA-256 values](#m515-query-overhead-and-drift--2026-12-22).
Reused the M5.15 Qt 6.12.0 Release viewer and experiment v2 in place on
RTX 4080 Laptop GPU `GPU-dd28c665-ec8d-dd59-bf73-730dcee441a6`.

- Viewer `a515fd2528c7aacd1e1a2392c60e808ad3eb3619f3a72d0f4736a53bf9aa1a33`
- M5.11 module `57d0f1ad18439c01407c314bc9123c40a5134a40b7ae59bd5875ea457f8a91e1`
- Qt Core `26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05`
- Manifest `62aaca2b494c3123493d981ecbe3853fe14dc33d80fdb1b9e6ca0fe059db47bd`
- Analysis `1e547cc63362e5d2c95ea6ca1b3975b43f00fa0590216c128629b93aeeea8c62`

Passed 145 qualification and five desktop Python tests, Ruff lint and
format checks, documentation, storage, whitespace and `task check`.

## M5.15 query overhead and drift — 2026-12-22

**Retain C. M5.1 remains failed.** All 32 [approved launches](m5.15.md)
completed once in order with clean logs and valid instrumentation and
correctness evidence. The measured idle interval was 120.000201150 s.
No comparison met the cadence rule. Establish more repeatable isolated
conditions before changing the probe or seeking native approval.
Keep all four controls. Session reversals and changes in GPU state
prevent an equivalence claim or a causal explanation of M5.13 versus
M5.14. No native runs or shipping changes.

### Matched results

Signed left minus right. Entries show session one / session two / combined
medians. Frame percentages use the right mode's frame count. Rate is
extra renders per 100 measured gaps. CPU is the difference of process
median render start to submission in µs.

| Pair | Frames % | Rate | CPU µs |
|---|---:|---:|---:|
| B − O | -2.88 / +1.85 / +0.42 | +2.61 / -3.03 / -1.05 | +9.90 / +7.34 / +9.59 |
| S − B | -3.76 / +5.06 / +0.83 | +6.74 / -8.55 / -3.71 | -0.62 / +1.35 / +0.40 |
| F − S | +7.06 / -0.41 / +2.61 | -8.62 / +2.24 / -3.17 | -0.64 / -0.25 / -0.38 |
| F − B | +2.21 / +2.96 / +2.96 | -2.31 / -5.82 / -5.82 | -0.80 / +1.09 / -0.38 |
| F − O | -0.80 / +6.12 / +1.65 | +1.13 / -8.99 / -2.28 | +9.44 / +8.48 / +8.84 |
| S − O | -8.09 / +6.14 / +0.89 | +10.17 / -9.96 / +0.09 | +10.04 / +8.69 / +9.11 |

B added 4.48–12.15 µs of render CPU time in every block versus O.
Median sync end to submission also rose by 9.75 µs. Neither setup
nor recording added consistent render CPU time. S lost frames to B in
all four first-session blocks and gained in all four second-session
blocks. F gained against S in the first four, then lost twice, tied
once and gained once. Even F versus O changed sign by session and
relative order. B versus O and S versus O also reversed by order.

Each cell below gives frame percentage / rate difference. The last
two columns give median frame percentages by left-first / right-first
order and the range across all eight single omissions. The retained
analysis gives each omission, session order split and timing distribution.

| Pair | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | Order | Omit |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| B − O | -5.0 / +6.5 | +1.6 / -3.9 | -0.8 / -1.3 | -7.3 / +10.7 | -2.5 / +4.6 | +4.4 / -5.6 | +1.7 / -0.8 | +2.0 / -5.3 | +1.67 / -3.75 | -0.80 to +1.64 |
| F − B | +7.8 / -10.8 | -0.8 / +3.5 | -4.8 / +10.2 | +5.2 / -8.2 | +0.9 / +0.5 | +3.4 / -5.6 | +2.5 / -6.0 | +7.8 / -7.4 | +2.13 / +5.17 | +2.52 to +3.39 |
| F − O | +2.5 / -4.2 | +0.8 / -0.3 | -5.6 / +8.9 | -2.4 / +2.6 | -1.7 / +5.0 | +8.0 / -11.2 | +4.3 / -6.8 | +10.0 / -12.7 | -2.06 / +3.38 | +0.82 to +2.48 |
| F − S | +8.8 / -8.6 | +3.4 / -5.5 | +5.4 / -8.7 | +9.0 / -12.6 | -5.7 / +9.2 | -0.8 / +2.8 | +0.0 / -0.8 | +1.9 / +1.7 | +5.31 / +1.68 | +1.85 to +3.36 |
| S − B | -0.9 / -2.2 | -4.0 / +9.1 | -9.7 / +18.9 | -3.5 / +4.4 | +7.0 / -8.7 | +4.2 / -8.4 | +2.5 / -5.2 | +5.9 / -9.2 | +0.38 / +0.83 | -0.87 to +2.52 |
| S − O | -5.8 / +4.3 | -2.5 / +5.2 | -10.4 / +17.6 | -10.5 / +15.2 | +4.2 / -4.2 | +8.8 / -13.9 | +4.3 / -6.0 | +8.0 / -14.4 | +0.91 / -0.77 | -2.46 to +4.24 |

### Processes and environment

Initial composition / first swap, forward / reverse traversal, time to
measurement and median submission to swap are in ms. Render CPU is in µs.
Busy is host CPU percentage between snapshots. Temperature is post-run °C.

| Session.launch | Frames | Rate | Initial | Traversal | To measure | Swap | Render | Busy | °C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.1 O | 121 | 42.1 | 34.7 / 39.9 | 985 / 970 | 2245 | 4.94 | 31.1 | 3.02 | 44.6 |
| 1.2 B | 115 | 48.7 | 37.5 / 42.8 | 982 / 981 | 2257 | 4.95 | 43.3 | 2.78 | 46.0 |
| 1.3 F | 124 | 37.9 | 36.3 / 41.4 | 989 / 974 | 2255 | 4.93 | 41.5 | 2.90 | 47.1 |
| 1.4 S | 114 | 46.5 | 37.4 / 42.7 | 991 / 978 | 2262 | 4.98 | 41.9 | 2.78 | 48.1 |
| 1.5 B | 124 | 35.5 | 35.4 / 40.8 | 981 / 984 | 2257 | 4.93 | 40.9 | 2.97 | 48.9 |
| 1.6 S | 119 | 44.5 | 37.2 / 42.3 | 989 / 986 | 2268 | 4.95 | 41.6 | 2.79 | 49.8 |
| 1.7 O | 122 | 39.3 | 42.6 / 47.8 | 996 / 976 | 2271 | 4.95 | 31.0 | 2.78 | 50.5 |
| 1.8 F | 123 | 39.0 | 31.8 / 36.9 | 982 / 974 | 2244 | 4.91 | 40.0 | 2.71 | 51.2 |
| 1.9 S | 112 | 53.6 | 34.4 / 39.6 | 992 / 980 | 2262 | 4.94 | 41.1 | 2.76 | 51.7 |
| 1.10 F | 118 | 44.9 | 31.6 / 36.7 | 987 / 987 | 2262 | 4.89 | 40.3 | 2.82 | 52.1 |
| 1.11 B | 124 | 34.7 | 32.4 / 38.1 | 981 / 976 | 2246 | 4.91 | 41.0 | 2.85 | 52.6 |
| 1.12 O | 125 | 36.0 | 39.2 / 44.4 | 996 / 972 | 2263 | 4.91 | 31.6 | 2.69 | 53.0 |
| 1.13 F | 121 | 39.7 | 33.5 / 38.6 | 976 / 973 | 2239 | 4.95 | 41.5 | 2.73 | 53.4 |
| 1.14 O | 124 | 37.1 | 33.8 / 38.9 | 973 / 997 | 2259 | 4.94 | 31.7 | 2.72 | 53.7 |
| 1.15 S | 111 | 52.3 | 38.9 / 44.6 | 993 / 989 | 2277 | 5.02 | 39.6 | 2.78 | 53.4 |
| 1.16 B | 115 | 47.8 | 41.0 / 46.4 | 993 / 984 | 2273 | 4.94 | 41.6 | 2.91 | 54.4 |
| 2.1 F | 116 | 47.4 | 38.1 / 43.4 | 983 / 985 | 2262 | 4.92 | 40.4 | 2.98 | 45.8 |
| 2.2 O | 118 | 42.4 | 35.0 / 40.1 | 988 / 982 | 2260 | 4.96 | 32.0 | 2.78 | 47.1 |
| 2.3 S | 123 | 38.2 | 35.0 / 40.1 | 990 / 983 | 2264 | 4.94 | 41.7 | 2.76 | 48.3 |
| 2.4 B | 115 | 47.0 | 31.9 / 36.9 | 978 / 978 | 2243 | 4.92 | 41.8 | 2.72 | 49.3 |
| 2.5 S | 123 | 37.4 | 39.4 / 44.5 | 984 / 987 | 2267 | 4.90 | 40.5 | 2.89 | 50.1 |
| 2.6 F | 122 | 40.2 | 36.7 / 41.8 | 984 / 985 | 2262 | 4.90 | 40.3 | 2.76 | 50.8 |
| 2.7 B | 118 | 45.8 | 39.8 / 44.8 | 997 / 987 | 2280 | 4.94 | 39.1 | 2.72 | 51.5 |
| 2.8 O | 113 | 51.3 | 35.7 / 41.1 | 983 / 983 | 2258 | 4.98 | 31.7 | 2.75 | 52.1 |
| 2.9 B | 119 | 45.4 | 39.2 / 44.4 | 986 / 989 | 2270 | 4.96 | 37.8 | 2.81 | 52.5 |
| 2.10 S | 122 | 40.2 | 37.1 / 42.5 | 985 / 979 | 2257 | 4.90 | 41.7 | 2.79 | 53.0 |
| 2.11 O | 117 | 46.2 | 39.3 / 44.6 | 983 / 971 | 2249 | 4.95 | 33.3 | 2.78 | 53.4 |
| 2.12 F | 122 | 39.3 | 34.7 / 40.0 | 989 / 987 | 2267 | 4.92 | 43.4 | 2.73 | 53.8 |
| 2.13 O | 100 | 70.0 | 36.2 / 41.4 | 984 / 980 | 2256 | 5.09 | 32.7 | 2.82 | 53.6 |
| 2.14 B | 102 | 64.7 | 34.8 / 39.9 | 983 / 989 | 2262 | 5.05 | 40.0 | 2.78 | 53.9 |
| 2.15 F | 110 | 57.3 | 37.2 / 42.4 | 988 / 976 | 2257 | 5.00 | 41.0 | 2.79 | 54.2 |
| 2.16 S | 108 | 55.6 | 39.6 / 44.8 | 995 / 992 | 2282 | 4.98 | 41.3 | 2.72 | 54.4 |

First to second half medians changed from 121.5 to 119.5 frames and
40.75 to 42.29 extras per 100 gaps in session one, 118 to 113.5 and
44.07 to 50.85 in session two. Post-run temperature rose by 4.68 and
4.05 °C respectively. The last block spanned only 100–110 frames across
all modes. All four post-run snapshots showed P5 and 375 MHz graphics.
Across 64 snapshots graphics ranged from 345 to 1665 MHz, memory from
810 to 9001 MHz and GPU utilization from 0 to 6%. Collection took
14–1776 ms. Both session-opening samples reported an anomalous
593.21 W. Preserve those readings but treat power associations cautiously.

Process Spearman correlations with frames (n = 16 / 16 / 32) were
+0.48 / +0.72 / +0.64 for post-run graphics clock,
−0.61 / −0.80 / −0.69 for median swap latency and
−0.36 / +0.29 / −0.16 for forward traversal. Combined correlations
were −0.20 for reverse traversal, +0.01 for host busy percentage,
−0.01 for CPU pressure growth (some), −0.18 for initial one-minute
load and −0.28 for post-run temperature. Snapshots cannot establish
clocks during rendering. The analysis retains every snapshot, delta,
phase, sample count and pairwise association, including undefined
values for constant metrics.

### Timing and historical context

Nearest-rank process timing distributions in ms. GPU is the median
measured render duration per F process. Setup sums configuration and
initialization. Calibration sums both sample groups.

| Timing | n | Median | p95 | p99 | Max |
|---|---:|---:|---:|---:|---:|
| Composition | 32 | 36.310 | 40.966 | 42.637 | 42.637 |
| First swap | 32 | 41.393 | 46.410 | 47.778 | 47.778 |
| Forward | 32 | 984.987 | 996.014 | 997.167 | 997.167 |
| Reverse | 32 | 981.719 | 991.782 | 996.685 | 996.685 |
| To measurement | 32 | 2261.627 | 2280.138 | 2282.368 | 2282.368 |
| S setup | 8 | 0.050806 | 0.058335 | 0.058335 | 0.058335 |
| F setup | 8 | 0.050095 | 0.054447 | 0.054447 | 0.054447 |
| S calibration | 8 | 0.085296 | 0.104065 | 0.104065 | 0.104065 |
| F calibration | 8 | 0.081733 | 0.096306 | 0.096306 | 0.096306 |
| GPU | 8 | 0.010336 | 0.010688 | 0.010688 | 0.010688 |

S and F used KHR calibration with 64 valid bits at 1 ns per tick.
Maximum selected deviation was 2,752 ns and maximum absolute drift
10,074 ns. Historical 125% replay gave ordinary process medians of
32 / 37 ms for composition / swap, 979 / 965 ms forward / reverse
and 2238 ms to measurement in M5.13 (four processes). M5.14 (18)
gave 71 / 80, 1910 / 1932 and 4237 ms. The prolonged M5.14 traversal
slowdown did not recur. Historical environmental snapshots are unavailable.

### Reproduction evidence

Retained 19 MiB under ignored `build/m515/`. The RTX 4080 Laptop GPU
UUID was `GPU-dd28c665-ec8d-dd59-bf73-730dcee441a6`. SHA-256 identities
for Qt 6.12.0 Release and evidence follow. The manifest covers all
32 captures, 64 snapshots and the idle record.

- Viewer `a515fd2528c7aacd1e1a2392c60e808ad3eb3619f3a72d0f4736a53bf9aa1a33`
- M5.11 module `57d0f1ad18439c01407c314bc9123c40a5134a40b7ae59bd5875ea457f8a91e1`
- Qt Core `26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05`
- Manifest `c52e52909bc5b1d4add21cb925f9e58bcc6d1b957eadfef40c709a7d8535ac57`
- Byte-identical analysis across two replays `3a221835034d9c7508aff38a93c873c3b9a220b38c2fd95c61e3c3f6c71fc609`
- Unchanged M5.13 report `e46a929c619ffb05e238c40d9114c6c7eeff42e9d17d2cd7421053750e552f13`
- Unchanged M5.14 analysis `1682ab3e926a8b9624162cd2ae8eb79386e93adb2be628af9c2d96d7ea81de77`

Passed 138 qualification and five desktop Python tests, Ruff lint and
format checks, documentation, storage, whitespace and `task check`.

## M5.14 probe overhead — 2026-12-21

**Retain C. M5.1 remains failed.** All 18 [approved isolated processes](m5.14.md)
completed once, in order, with clean logs and valid RTX 4080 Laptop GPU
evidence. No native launches. F gained frames against O in five blocks
and tied in one. F also gained against B in five. Both meet the diagnostic
rule in the opposite direction to the historical loss against O.
B lost against O in four blocks, short of five. No extra-render rate
difference qualified.

Repeat the balanced isolated comparison under separate approval before
native use. Include a split between query recording and setup/calibration
to investigate F − B. Keep both controls. The effect changes markedly
with launch order and the session includes a broad slowdown across modes.
These results establish neither equivalence nor a causal speedup.

### Processes

Measurement only. Every frame had one attributable gap. Rate is extra
renders per 100 gaps. Runs show longest uninterrupted / alternating
lengths in gaps. First four processes were mixed. All remaining processes
alternated persistently, leaving the rate unable to distinguish them.
Spacing, render start to submission, publication and GPU are medians in
µs. F used KHR calibration with 64 valid bits at 1 ns per tick. Last
column gives selected deviations before/after and signed drift in ns.

| Launch | Frames | Extra | Rate | Transitions | Runs | Spacing | Render | Publication | GPU | Deviations and drift |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 O | 112 | 59 | 52.68 | 37 | 10 / 12 | 10650.26 | 35.0 | 1735.49 | — | — |
| 2 B | 121 | 49 | 40.5 | 57 | 8 / 5 | 6727.86 | 40.89 | 5080.08 | — | — |
| 3 F | 127 | 43 | 33.86 | 66 | 6 / 4 | 6684.58 | 41.12 | 920.74 | 10.46 | [1536, 1920] -12198 |
| 4 F | 118 | 51 | 43.22 | 53 | 7 / 5 | 7022.0 | 41.85 | 5115.2 | 10.4 | [1568, 2112] -12037 |
| 5 B | 30 | 30 | 100.0 | 0 | 0 / 30 | 33534.35 | 121.25 | 15536.41 | — | — |
| 6 O | 70 | 70 | 100.0 | 0 | 0 / 70 | 13891.15 | 49.92 | 6510.96 | — | — |
| 7 B | 24 | 24 | 100.0 | 0 | 0 / 24 | 41706.82 | 134.41 | 20279.83 | — | — |
| 8 F | 29 | 29 | 100.0 | 0 | 0 / 29 | 37503.95 | 132.93 | 18047.73 | 52.9 | [2272, 3168] -12098 |
| 9 O | 27 | 27 | 100.0 | 0 | 0 / 27 | 37014.88 | 104.52 | 10486.9 | — | — |
| 10 O | 31 | 31 | 100.0 | 0 | 0 / 31 | 39843.73 | 114.17 | 9603.8 | — | — |
| 11 F | 31 | 31 | 100.0 | 0 | 0 / 31 | 28251.28 | 130.01 | 12756.4 | 55.46 | [2400, 3232] -12567 |
| 12 B | 38 | 38 | 100.0 | 0 | 0 / 38 | 20630.08 | 116.3 | 9573.11 | — | — |
| 13 F | 45 | 45 | 100.0 | 0 | 0 / 45 | 19913.83 | 92.1 | 8927.04 | 56.48 | [3232, 3168] -13183 |
| 14 O | 38 | 38 | 100.0 | 0 | 0 / 38 | 26005.97 | 129.04 | 10742.61 | — | — |
| 15 B | 14 | 14 | 100.0 | 0 | 0 / 14 | 60791.32 | 169.39 | 13002.69 | — | — |
| 16 B | 17 | 17 | 100.0 | 0 | 0 / 17 | 61074.55 | 172.7 | 3945.04 | — | — |
| 17 O | 38 | 38 | 100.0 | 0 | 0 / 38 | 20558.67 | 92.32 | 9383.3 | — | — |
| 18 F | 41 | 41 | 100.0 | 0 | 0 / 41 | 20116.32 | 102.57 | 8847.02 | 60.26 | [2368, 3200] -13067 |

Traversal preparations/paints/uploads were 6/20/16 throughout. Sustained
increments and stale counts were zero. CPU/GPU resident bytes stayed at
21,300,480/17,040,384 and prepared at 97,362. All F queries and B/F
boundary associations were complete, including unarmed renders.

Historical M5.13 at 125% replayed separately. In FOOF order the four
mixed processes yielded 116, 147, 124 and 116 frames. Measured extras
were 60, 9, 42 and 52 (51.72, 6.12, 33.87 and 44.83 per 100 gaps).
The earlier 74, 10, 49 and 71 counted gaps across the entire motion.

### Paired results

BO, FB and FO subtract the second mode from the first. Blocks follow
OBF, FBO, BFO, OFB, FOB, BOF. Percent uses the second mode's frame count
as denominator. Order columns split by which mode launched earlier.
Omissions exclude blocks 1 through 6 in turn. Render50 is the difference
in process median render start to submission in µs.

| Pair and metric | Blocks | Median | First earlier, second earlier | Omission medians |
|---|---|---:|---|---|
| BO percent | 8.04, -57.14, -11.11, 22.58, -63.16, -55.26 | -33.19 | -55.26, 8.04 | -55.26, -11.11, -55.26, -55.26, -11.11, -11.11 |
| BO rate | -12.18, 0.0, 0.0, 0.0, 0.0, 0.0 | 0.0 | 0.0, 0.0 | 0.0, 0.0, 0.0, 0.0, 0.0, 0.0 |
| BO render50 | 5.89, 71.32, 29.89, 2.13, 40.35, 80.38 | 35.12 | 71.32, 5.89 | 40.35, 29.89, 40.35, 40.35, 29.89, 29.89 |
| FB percent | 4.96, 293.33, 20.83, -18.42, 221.43, 141.18 | 81.0 | 221.43, 20.83 | 141.18, 20.83, 141.18, 141.18, 20.83, 20.83 |
| FB rate | -6.64, -56.78, 0.0, 0.0, 0.0, 0.0 | 0.0 | 0.0, 0.0 | 0.0, 0.0, 0.0, 0.0, 0.0, 0.0 |
| FB render50 | 0.23, -79.39, -1.48, 13.71, -77.29, -70.14 | -35.81 | -77.29, -1.48 | -70.14, -1.48, -70.14, -70.14, -1.48, -1.48 |
| FO percent | 13.39, 68.57, 7.41, 0.0, 18.42, 7.89 | 10.64 | 18.42, 7.89 | 7.89, 7.89, 13.39, 13.39, 7.89, 13.39 |
| FO rate | -18.82, -56.78, 0.0, 0.0, 0.0, 0.0 | 0.0 | 0.0, 0.0 | 0.0, 0.0, 0.0, 0.0, 0.0, 0.0 |
| FO render50 | 6.12, -8.07, 28.41, 15.85, -36.94, 10.24 | 8.18 | -8.07, 10.24 | 10.24, 10.24, 6.12, 6.12, 10.24, 6.12 |

B increased median render time in every block. Its median increase
was 71.32 µs when B preceded O and 5.89 µs otherwise. F − O increased
in four blocks. CPU timing is sensitive to the changing workload cadence.
In particular, submission to swap varied on a millisecond scale.

Median paired changes in process medians, µs. The detailed analysis
retains p50, p95, p99 and maxima in ns by process and window with
individual matched differences, order splits and omissions for shared
measurement timings.

| Pair | Sync end to submission | Render to submission | Submission to swap | Sync start to swap | Publication | Spacing |
|---|---:|---:|---:|---:|---:|---:|
| BO | 31.54 | 35.12 | 8194.56 | 8276.69 | 2802.33 | 12167.57 |
| FB | −46.99 | −35.81 | −6509.68 | −6578.70 | −3153.87 | −15357.61 |
| FO | 7.22 | 8.18 | −1146.36 | −1174.77 | −675.52 | −5028.91 |

### Evidence and checks

Ignored build/m514 retains 8.4 MiB locally. The manifest includes ordered
capture digests. Both replays were byte-identical. The M5.13 external
report and delay5/6 hashes matched the [previous record](#reproduction-and-checks).

| Artifact | SHA-256 |
|---|---|
| Qt 6.12.0 Release viewer | `e9586f5acb9857e76798af4af1c3fbf706cb308d628df93e8576f93ea47dde30` |
| M5.11 module | `57d0f1ad18439c01407c314bc9123c40a5134a40b7ae59bd5875ea457f8a91e1` |
| Qt Core | `26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05` |
| isolated/manifest.json | `e20f6982aaf67ae7bc5e69c00bdd671db6457c186ddf28961d0e1b59261779cb` |
| analysis.json | `1682ab3e926a8b9624162cd2ae8eb79386e93adb2be628af9c2d96d7ea81de77` |

Passed 10 focused tests, 126 qualification tests including those 10,
five desktop tests and Ruff lint and formatting across both directories.
Documentation, storage, whitespace and `task check` (99 tests) passed.

## M5.13 uninterrupted delays and GPU timing — 2026-12-21

**Retain C. Revise the probe before native use. M5.1 remains failed.**
[Method and scope](m5.13.md). No viewer ran on Wayland.

### Retained analysis

All 50 processes replayed twice. In each of 46 uninterrupted processes
the remaining W-to-P delay was the first half-period increase for most
skips, accounting for 1,316 of 1,356 skip intervals. This locates a timing
change without assigning GPU, compositor or display responsibility.
Counts below describe uninterrupted processes only. Two columns separate
passing and failing two-refresh gaps. Residual counts skip intervals first
attributed to the change in P − W.

| Session / policy | Passes | One | Two pass | Two fail | ≥3 | Refreshes lost | Residual | Within 1.1T / 2T |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical C | 3/8 | 9067 | 131 | 124 | 5 | 265 | 253 | 9067 / 9198 |
| 01 C | 4/9 | 10268 | 135 | 122 | 3 | 263 | 250 | 10268 / 10403 |
| 01 D | 7/10 | 11546 | 127 | 96 | 0 | 223 | 218 | 11546 / 11673 |
| 02 C | 3/9 | 10205 | 139 | 139 | 10 | 298 | 280 | 10205 / 10344 |
| 02 D | 1/10 | 11333 | 163 | 153 | 9 | 334 | 315 | 11333 / 11496 |

From 01 to 02, C misses beyond two periods rose by 24, comprising 22
residual and two spacing increases. D rose by 66, comprising 63 residual
and three spacing increases. Swap progression led none. The mixed C
counterexamples reverse the pattern. Spacing led 799/804 historical,
274/282 original and 596/598 repeat skips. The repeat mixed process
had no ordinary intervals and hence no matched control.

Lag four shows median process percentages of another skip after a skip
versus after an ordinary interval. Windows show lost refreshes per second.
Matched columns give skip and unique ordinary counts, followed by median
of process median changes in remaining delay, in µs.

| Session / policy | Lag four % | Windows | Matched | Δ(P − W) µs |
|---|---|---|---|---|
| Historical C | 9.35 / 2.86 | 6, 64, 65, 62, 68 | 259 / 8274 | 4084 / −7 |
| 01 C | 5.41 / 2.19 | 2, 54, 62, 73, 72 | 259 / 9562 | 4086 / 1 |
| 01 D | 8.35 / 1.79 | 3, 47, 51, 61, 61 | 221 / 10892 | 4097 / 0 |
| 02 C | 8.33 / 2.19 | 6, 65, 82, 78, 67 | 288 / 9169 | 4071 / −14 |
| 02 D | 8.29 / 2.47 | 10, 69, 83, 87, 85 | 322 / 10948 | 4101 / 1 |

41/46 processes lost refreshes in all four later windows. Recovery was
usually immediate, with 1,355/1,356 next intervals ordinary. Lag four
was intermittent. For 01 C the median at lag nine was higher at 10.71%.
In publication-02 C measurement 0, skip 294 and ordinary 8 both had one
outstanding submission and phase bin 2. Remaining delay increased by
4,071,286 and 268,917 ns respectively. Skip 294 lacked late submission,
late swap, long spacing and a skip four back. Ordinary 304 had both late
signals, 295 had long spacing and 298 followed a skip four back.

### Isolated hardware

The first eight-process engineering run (isolated) returned suspicious
96 ns median marker distances at 100%. Discard its timing interpretation.
After adding Qt external command boundaries, repeated all eight processes
(external) on NVIDIA GeForce RTX 4080 Laptop GPU. Both sets replayed with
their respective viewers. The corrected runs below had clean logs,
mixed cadence, zero stale results and zero additional sustained preparations,
paints or uploads. CPU is median measured renderStart to submission in µs.
GPU is median across all renders in µs. Deviations are selected before/after ns.

| Scale | Probe | Measured frames | All renders | Extra | CPU | GPU | Deviations |
|---|---|---:|---:|---:|---:|---:|---|
| 100% | off | 155 | 451 | 7 | 21.283 | — | — |
| 100% | on | 165 | 456 | 2 | 34.187 | 8.576 | 1536 / 2080 |
| 100% | on | 166 | 458 | 1 | 36.222 | 8.640 | 1568 / 2208 |
| 100% | off | 157 | 450 | 11 | 22.665 | — | — |
| 125% | on | 116 | 468 | 74 | 37.366 | 10.240 | 1568 / 1888 |
| 125% | off | 147 | 442 | 10 | 32.234 | — | — |
| 125% | off | 124 | 453 | 49 | 32.657 | — | — |
| 125% | on | 116 | 460 | 71 | 43.660 | 10.336 | 1536 / 2176 |

All 1,842 enabled renders matched serial and tick with both queries
available. KHR device and CLOCK_MONOTONIC calibration succeeded with
64 valid bits and 1 ns/tick. Absolute drift ranged from 9,218 to 9,414 ns.
Traversal preparations/paints/uploads stayed 6/8/6 and 6/20/16 at 100%
and 125%. CPU/GPU resident bytes stayed 8,520,192/6,390,144 and
21,300,480/17,040,384 respectively. Prepared stayed 97,362.

CPU medians increased in every pair. Enabled runs gained 10 and 9 frames
at 100% but lost 31 and 8 at 125%, with 64 and 22 more extra renders.
Two pairs per scale cannot isolate causality. Before requesting native
use, compare external command boundaries alone against full markers at
125% under separate approval. Xvfb demonstrates clock feasibility only.

### Reproduction and checks

SHA-256 values below cover the corrected probe. The unchanged
[M5.11 module and Qt Core](#m511-cd-readiness--2026-12-21) passed pinned
binary checks. The new analysis embeds all three session report hashes.
Detailed evidence remains under ignored build/m513.

| Evidence | SHA-256 |
|---|---|
| delay5.json and delay6.json | `814b715234a4c51d6fb740e67badb4548ad20f3aec7807d2ec5497c6f0006c1b` |
| Release viewer | `55c5cf993bf6c317d7ec5d4c42ca5edafd6586dd7850418cf2613724af34339d` |
| external/report.json | `e46a929c619ffb05e238c40d9114c6c7eeff42e9d17d2cd7421053750e552f13` |
| M5.11 unchanged | `4dbc7ab17bd8580a99b188f51689f6711c7b1130ee7a44faf6aa670d873ced7a` |
| M5.12 unchanged | `82db158e5e0728f873e7b6186f3838555dd0a7b28a70178521556754e81d39e8` |

Passed 12 focused tests, 116 qualification tests including those 12,
five desktop tests and Ruff lint and formatting across both directories.
Documentation, storage, whitespace and `task check` (99 tests) passed.

## M5.12 native repeat — 2026-12-21

**Retain C. M5.1 remains failed.** In the separately authorized
[repeat](m5.12.md#stage-2--one-authorized-session), D lost both median
paired comparisons and passed one process against three for C. D gained
a pass in pair 3 and lost passes in 0, 4 and 6. All nine D failures missed
the two-period limit despite uninterrupted cadence. Do not advance D
to production design. Cadence prevention remains unresolved.

### Execution and replay

Publication-02 completed once in about 251 seconds. The DC preflights
verified feedback association for 1,201 D and 1,170 C commits. CD then
DC warmups and five DC/CD measurement blocks followed. Strictly increasing
origins confirmed the reversed order of all 26 fresh processes. The
[pinned binaries](#m511-cd-readiness--2026-12-21), reference workload,
focused eDP-1 display, workspace 6 and Wayland Vulkan GPU checks passed.
No interruption, retry, discarded or missing feedback, overflow, stall
over 100 ms or correctness regression occurred. Historical reader-01
measurements remain separate.

Both independent analyses replayed both native sessions and matched
byte for byte. Local storage totals 90 MiB for the new capture under
build/m52 and 34 MiB for build/m512.

| Evidence | SHA-256 |
|---|---|
| publication-02/report.json | `8a0935b54a07c4fa02da8478b5dfac82407920b188def3cac1bd441e4883ffdd` |
| comparison-1.json and comparison-2.json | `82db158e5e0728f873e7b6186f3838555dd0a7b28a70178521556754e81d39e8` |

### Presentation

Fractions describe pooled intervals. Use matched processes within
sessions to assess reproducibility.

| Session | Policy | Passes | Within 1.1 | Within two | Misses 1.1 / two | Skips |
|---|---|---:|---:|---:|---:|---:|
| 01 | C | 4/10 | 95.258% | 97.647% | 542 / 269 | 561 |
| 01 | D | 7/10 | 98.105% | 99.184% | 223 / 96 | 223 |
| 02 | C | 3/10 | 92.012% | 96.258% | 886 / 415 | 898 |
| 02 | D | 1/10 | 97.212% | 98.610% | 325 / 162 | 334 |

Differences are D minus C in percentage points, ordered by the 1.1
and two-period limits. Both median signs reversed between launch
orders in the repeat. Neither order won consistently across thresholds.

| Set | Pairs | Passes C / D | Median differences | Aggregate differences |
|---|---:|---:|---:|---:|
| 01 | 10 | 4 / 7 | +0.9065 / +0.3843 | +2.8471 / +1.5378 |
| 02 | 10 | 3 / 1 | −0.0021 / −0.0904 | +5.2007 / +2.3522 |
| 02 CD | 5 | 0 / 1 | −0.1749 / +0.0790 | +10.7199 / +4.9855 |
| 02 DC | 5 | 3 / 0 | +0.1706 / −0.3413 | +0.2126 / −0.0311 |
| 02 without pair 7 | 9 | 3 / 1 | −0.1749 / −0.2597 | −0.0773 / +0.0185 |
| Both | 20 | 7 / 8 | +0.3135 / +0.3404 | +4.0016 / +1.9359 |
| Both without 02 pair 7 | 19 | 7 / 8 | +0.1706 / +0.3332 | +1.4542 / +0.8149 |
| Both uninterrupted | 18 | 7 / 7 | +0.1286 / +0.2061 | +0.2639 / +0.1984 |

The combined aggregate advantage survived every single omission. Within
the repeat only removal of pair 7 reversed the fast aggregate gain.
That pair contributed 570 of 564 net saved refreshes (600 C versus 30 D).
The other nine pairs together cost D six skips. Both policies failed
pair 7. Pooling sessions would hide the failed replication.

### Cadence, freshness and work

Repeat C had nine uninterrupted runs and one mixed run. D had ten
uninterrupted runs. Neither had a persistently alternating process.
In pair 7, C switched at tick 9 after eight ordinary gaps. An eligible
publication raised a request before submission and preceded the second
delivery. All 835 second deliveries and extra renders came from this
run. D had zero of either. Only two mixed C onsets across both sessions
limit evidence of prevention.

All 49,563 synchronizations passed validation. Traversal preparations,
paints and uploads matched at 6/20/16 with zero resident work. Early
requests, layouts, assignments and suppressions each matched changed
ticks (15,666 C and 16,467 D). C handled 8,762 eligible publications
immediately. All ten D measurements exercised coalescing. Of 9,974
opportunities, 9,065 deferred and 909 replaced pending publications.
Early requests consumed 9,055 and stops resolved ten. Neither policy
had a timer fallback.

| Policy | Composed samples | Median ms | p95 ms | p99 ms | Max ms |
|---|---:|---:|---:|---:|---:|
| C | 819 | 2.881 | 3.912 | 5.736 | 6.945 |
| D | 909 | 2.871 | 3.654 | 6.490 | 7.789 |

D improved median and p95 delay but increased p99 and maximum in this
sample. Different eligible populations limit interpretation. Exact
composition, alignment and settlement held. No pending publication
remained. The failed pacing replication determines the recommendation.

## M5.12 publication reproducibility — 2026-12-21

[Stage 1](m5.12.md) only. The runner is prepared for a separate decision
on publication-02. No native process ran. **M5.1 remains failed.**
No new conclusion about reproducibility or cadence prevention is possible.

### Isolated smoke

All four supervised publication-dc-smoke-01 processes exited cleanly on
Xvfb/xcb Vulkan with the RTX 4080 Laptop GPU. Replay verified the reversed
order and matched the saved report. Second deliveries equalled extra
renders in each row. No timer fallback occurred.

| Scale | Policy | Syncs | Changes | Eligible | Deferred / replaced | Taken / stopped | Extra | Cadence |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 100% | D | 432 | 174 | 324 | 162 / 162 | 157 / 5 | 11 | Mixed |
| 100% | C | 447 | 186 | 344 | 0 / 0 | 0 / 0 | 13 | Mixed |
| 125% | D | 440 | 97 | 0 | 0 / 0 | 0 / 0 | 96 | Persistently alternating |
| 125% | C | 375 | 64 | 0 | 0 / 0 | 0 / 0 | 63 | Persistently alternating |

D exercised coalescing at 100%. Both 125% processes alternated from the
start and offered no eligible publications. Fresh 125% intervention
coverage remains unproven. The separate retained M5.11 Qt 6.12.0 Vulkan
125% reference replay verified 89 deferrals and 89 replacements.
All four new processes passed alignment, composition and settlement
checks with zero resident work. Traversal preparations, paints and
uploads matched at 6/8/6 and 6/20/16 respectively.

### Retained baseline

Replayed all 80 matrix captures and the complete reader-01 and
publication-01 sessions. The original M5.11 analysis checksum matched.
All 26 publication-01 origins followed the prescribed order. Only its
ten measured pairs enter these differences in percentage points (D minus C).

| Pairs | Pass gain | Median 1.1 | Median two | Aggregate 1.1 | Aggregate two |
|---|---:|---:|---:|---:|---:|
| All ten | 3 | 0.906 | 0.384 | 2.847 | 1.538 |
| CD | 2 | 1.039 | 0.348 | 5.184 | 2.738 |
| DC | 1 | 0.774 | 0.421 | 0.596 | 0.383 |
| Nine uninterrupted | 2 | 0.774 | 0.348 | 0.601 | 0.376 |

Both aggregate gains survived every individual omission. Pair 4 had
the largest cadence and skip differences. Pair 7 lost both fractions,
and pair 6 lost a pass. D still failed three times. There was only
one mixed C onset. Historical reader-01 is excluded from these estimates.

### Checks and identities

Passed 104 qualification tests including eight new tests, five desktop
tests, Ruff lint and format, documentation, storage, whitespace and
`task check`. The complete two-session path has synthetic coverage only.
The unchanged Release binaries matched the [M5.11 SHA-256 values](#m511-cd-readiness--2026-12-21)
for viewer, module and Qt Core. Retained matrix and reader reports also
matched that record. New captures occupy 1.9 MiB under build/m52 and
analyses occupy 33 MiB under build/m512.

| Evidence | SHA-256 |
|---|---|
| Smoke report | `3031bdfaf46e012eb800c39558b63e3a1b200036c3df596f77ca702657477ad2` |
| publication-01 report | `a38c8ffd0d9c698f91b622ed842790ece487081f212aaa032d6db41debf32ffb` |
| original.json | `4dbc7ab17bd8580a99b188f51689f6711c7b1130ee7a44faf6aa670d873ced7a` |
| baseline.json | `8e425e25370a70bac04166d32bf0ceb8333f7f0507e8259a55aa3c85a58ed604` |

## M5.11 native C/D comparison — 2026-12-21

**Advance D for further evaluation. M5.1 remains failed.** The owner
authorized one [native comparison](m5.11.md#native-comparison). D passed
seven measurements and C passed four. D improved each compliance fraction
in seven pairs, improved both in five, split four and lost both in pair 7.
D gained four process passes and lost one (pair 6). The direction of the
aggregate gain survived exclusion of the only mixed pair. Three D runs
still failed the two-period limit. A single observed C onset gives little
evidence about how often D can prevent a transition.

### Session and replay

All 26 fresh processes completed once in about 251 seconds. The two
preflights verified surface, attachment and commit association for 601 C
and 1,162 D feedback requests. Four warmups and 20 measurements followed
without protocol tracing. The display remained focused on eDP-1 at
2560 × 1600, 125%, 240.001 Hz on normal workspace 6 with no special
workspace. Wayland Vulkan used the RTX 4080 Laptop GPU and the same
Qt 6.12.0 Release [binary identities](#m511-cd-readiness--2026-12-21).
The 100 KiB reader used 480 × 640, 720 logical pixels/s, two seconds
of warmup and five measured. No retries, missing or discarded feedback,
invalid refresh periods, stalls over 100 ms or capture overflows occurred.

Both independent replays matched build/m52/publication-01/report.json
(SHA-256 `a38c8ffd0d9c698f91b622ed842790ece487081f212aaa032d6db41debf32ffb`).
The detailed build/m511/native-cd-1.json and native-cd-2.json analyses
compared byte for byte (SHA-256
`4dbc7ab17bd8580a99b188f51689f6711c7b1130ee7a44faf6aa670d873ced7a`).

### Pacing by pair

Indices are zero-based. Even pairs ran CD and odd pairs DC. Each cell
shows C / D. Pass requires at least 95% within 1.1 periods and 99%
within two, with no stall. Fractions below are percentages.

| Pair | Pass | Intervals | Within 1.1 | Within two | Skips | Misses 1.1 | Misses two |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | no / yes | 1162 / 1186 | 96.816 / 98.904 | 98.365 / 99.494 | 37 / 13 | 37 / 13 | 19 / 6 |
| 1 | yes / yes | 1184 / 1180 | 98.733 / 98.390 | 99.155 / 99.576 | 15 / 19 | 15 / 19 | 10 / 5 |
| 2 | yes / yes | 1171 / 1183 | 97.609 / 98.648 | 99.061 / 99.408 | 28 / 16 | 28 / 16 | 11 / 7 |
| 3 | yes / yes | 1176 / 1185 | 98.044 / 98.819 | 99.490 / 99.241 | 23 / 14 | 23 / 14 | 6 / 9 |
| 4 | no / yes | 902 / 1174 | 68.736 / 97.871 | 84.035 / 99.148 | 298 / 25 | 282 / 25 | 144 / 10 |
| 5 | no / yes | 1155 / 1172 | 96.364 / 97.696 | 98.095 / 99.147 | 44 / 27 | 42 / 27 | 22 / 10 |
| 6 | yes / no | 1176 / 1177 | 98.044 / 98.131 | 99.320 / 98.980 | 23 / 22 | 23 / 22 | 8 / 12 |
| 7 | no / no | 1173 / 1171 | 97.783 / 97.523 | 98.892 / 98.719 | 26 / 29 | 26 / 29 | 13 / 15 |
| 8 | no / yes | 1184 / 1176 | 98.818 / 98.044 | 98.986 / 99.320 | 15 / 23 | 14 / 23 | 12 / 8 |
| 9 | no / no | 1147 / 1165 | 95.466 / 96.996 | 97.908 / 98.798 | 52 / 35 | 52 / 35 | 24 / 14 |

Pooled intervals provide context only. Gap ranks are median, p95, p99
and maximum in milliseconds. Historical C comes from reader-01.

| Group | Passes | Within 1.1 | Within two | Skips | Gap ranks |
|---|---:|---:|---:|---:|---|
| C | 4/10 | 95.258% | 97.647% | 561 | 4.167 / 4.169 / 8.334 / 12.502 |
| D, all uninterrupted | 7/10 | 98.105% | 99.184% | 223 | 4.167 / 4.168 / 8.333 / 8.336 |
| C uninterrupted | 4/9 | 97.530% | 98.813% | 263 | 4.167 / 4.169 / 8.334 / 12.502 |
| C mixed | 0/1 | 68.736% | 84.035% | 298 | 4.167 / 8.334 / 12.500 / 12.502 |
| Historical C | 3/10 | 90.230% | 95.409% | 1098 | 4.167 / 8.333 / 8.335 / 12.502 |
| Historical C uninterrupted | 3/8 | 97.212% | 98.617% | 265 | 4.167 / 4.169 / 8.334 / 12.502 |
| Historical C mixed | 0/2 | 48.593% | 76.279% | 833 | 8.332 / 8.335 / 12.500 / 12.502 |

Pair 4 accounted for 273 of the 338 fewer skipped refreshes. Across the
nine pairs with uninterrupted cadence on both sides, C and D skipped
263 and 198 refreshes respectively. Compliance rose from 97.530% to
98.131% and from 98.813% to 99.188%. D improved both fractions in four
of those nine pairs. Pair 8 illustrates the trade-off. D skipped eight
more refreshes while reducing two-period misses from 12 to eight.

Among uninterrupted processes, 250 of 260 C fast misses and 218 of 223
D fast misses first exceeded half a period in the signed change from swap
to presentation. Of those 250 and 218, 213 and 193 respectively had
a long next submission interval (at least 1.5 periods). D still showed
latency growth followed by longer submission spacing. All 223 D fast
misses spanned two refresh steps, including 96 beyond the exact deadline.
C had 19 spans of at least three steps across both cadence classes.
The broader delay investigation remains deferred.

### Freshness, intervention and cadence

Across 49,662 synchronizations all 26 processes passed generation,
alignment, suppression, settlement and drain checks. No publication was
lost or left pending. Traversal preparations, paints and uploads matched
at 6, 20 and 16. All three resident counts were zero. For each measured
process the changed tick count also equals early requests, layouts,
alignment assignments and suppressions. D stopped once per measurement
and had no timer fallbacks. C repainted immediately throughout.

Delay ranks in milliseconds cover eligible IDs actually composed.
Superseded IDs contribute no independent sample. Each row gives
median, p95, p99 and maximum.

| Pair | Policy | Changed | Eligible | Defer | Replace | Take | Second deliveries | Extra renders | Delay ranks |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | C | 1643 | 955 | 0 | 0 | 0 | 0 | 0 | 2.870 / 3.676 / 5.110 / 5.110 |
| 0 | D | 1667 | 994 | 899 | 95 | 898 | 0 | 0 | 2.797 / 3.506 / 6.478 / 6.478 |
| 1 | C | 1665 | 745 | 0 | 0 | 0 | 0 | 0 | 2.854 / 3.357 / 3.782 / 3.782 |
| 1 | D | 1661 | 1012 | 924 | 88 | 923 | 0 | 0 | 2.818 / 3.988 / 6.869 / 6.869 |
| 2 | C | 1652 | 673 | 0 | 0 | 0 | 0 | 0 | 2.765 / 3.445 / 7.006 / 7.006 |
| 2 | D | 1664 | 948 | 859 | 89 | 858 | 0 | 0 | 2.820 / 4.528 / 7.094 / 7.094 |
| 3 | C | 1657 | 702 | 0 | 0 | 0 | 0 | 0 | 2.642 / 3.565 / 7.075 / 7.075 |
| 3 | D | 1666 | 990 | 902 | 88 | 901 | 0 | 0 | 2.897 / 3.367 / 7.640 / 7.640 |
| 4 | C | 1382 | 569 | 0 | 0 | 0 | 273 | 273 | 2.985 / 4.271 / 5.207 / 5.207 |
| 4 | D | 1655 | 1060 | 962 | 98 | 961 | 0 | 0 | 2.873 / 3.694 / 6.514 / 6.514 |
| 5 | C | 1636 | 1026 | 0 | 0 | 0 | 0 | 0 | 2.854 / 4.484 / 7.317 / 7.317 |
| 5 | D | 1653 | 903 | 815 | 88 | 814 | 0 | 0 | 2.823 / 4.471 / 7.051 / 7.051 |
| 6 | C | 1657 | 1073 | 0 | 0 | 0 | 0 | 0 | 2.892 / 3.865 / 6.929 / 6.929 |
| 6 | D | 1658 | 990 | 905 | 85 | 904 | 0 | 0 | 2.939 / 3.502 / 6.781 / 6.781 |
| 7 | C | 1654 | 982 | 0 | 0 | 0 | 0 | 0 | 2.888 / 3.998 / 6.354 / 6.354 |
| 7 | D | 1652 | 1105 | 990 | 115 | 989 | 0 | 0 | 2.913 / 3.867 / 5.132 / 6.837 |
| 8 | C | 1665 | 888 | 0 | 0 | 0 | 0 | 0 | 2.774 / 3.492 / 4.896 / 4.896 |
| 8 | D | 1657 | 957 | 880 | 77 | 879 | 0 | 0 | 2.767 / 4.073 / 4.548 / 4.548 |
| 9 | C | 1628 | 813 | 0 | 0 | 0 | 0 | 0 | 2.718 / 5.538 / 7.034 / 7.034 |
| 9 | D | 1645 | 1016 | 916 | 100 | 915 | 0 | 0 | 2.894 / 3.719 / 7.004 / 7.300 |

C had 16,239 changes and 8,426 eligible publications. D had 16,578
changes and 9,975 eligible publications, comprising 9,052 deferrals
and 923 replacements. Early requests consumed 9,042 pending publications
and stops resolved ten. The 703 C delay samples ranked at
2.844 / 3.856 / 6.354 / 7.317 ms. The 923 D samples ranked at
2.868 / 3.771 / 6.514 / 7.640 ms. D's p95 improved while p99 increased
by 0.160 ms and the maximum by 0.323 ms. Different eligible populations
limit the comparison. No next-covered-sync freshness violation occurred.

C had 273 second deliveries and 273 extra renders (each 1.68% of changes,
19.75% in pair 4). D had zero of either, so there was no measured D
second delivery for which to estimate an intervention fraction. Nine C
and ten D measurements were uninterrupted. One C was mixed and none
were persistently alternating. Historical C had two mixed onsets at
ticks 5 and 1,243.

At C tick 1,109 in pair 4 the first delivery began 391 µs before submission.
The eligible generation 1,233 repaint returned with a newly pending update
77 µs before submission. A second delivery began 124 µs after submission,
before swap at 273 µs and before the next advance. All remaining 273 gaps
alternated. This is consistent with a target for D, without establishing
what D would have done on that same tick.

The excluded D warmup at index −1 alternated from tick 1 through all
822 gaps. It had zero eligible publications and no intervention before
any second delivery. The C preflight was mixed from tick 2. Coalescing
cannot prevent every route into alternating rendering. Further evaluation
should test reproducibility before any production decision.

## M5.11 C/D readiness — 2026-12-21

The owner approved [Stage 1](m5.11.md#cd-runner-preparation) only. **M5.1 remains failed.** The runner is ready for a separately authorized
five-minute comparison. No native process ran and publication-01 remains
unused. The sandbox blocked the first Xvfb connection. The supervisor
preserved publication-smoke-01 as interrupted. A fresh isolated session
publication-smoke-02 ran all four processes cleanly on xcb Vulkan with
the RTX 4080 Laptop GPU and the unchanged Qt 6.12.0 Release binaries.

| Scale | Policy | Changed ticks | Syncs | Eligible | Deferred / replaced | Taken / stopped / timed out | Extra renders | First extra at tick |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 100% | C | 199 | 454 | 380 | 0 / 0 | 0 / 0 / 0 | 8 | 45 |
| 100% | D | 204 | 454 | 402 | 201 / 201 | 198 / 3 / 0 | 2 | 73 |
| 125% | C | 133 | 458 | 107 | 0 / 0 | 0 / 0 / 0 | 78 | 6 |
| 125% | D | 141 | 457 | 141 | 71 / 70 | 57 / 14 / 0 | 69 | 1 |

Each changed tick had one early request, layout, alignment assignment
and suppression. No stale matrices, incorrect suppressions, lost or pending
publications or additional resident work appeared. Traversal preparations,
paints and uploads matched at 6/8/6 and 6/20/16 respectively. All four
cadences were mixed. D deferred before both second deliveries at 100%
and 14 of 69 at 125%. The first 100% transition followed deferral. The
first 125% transition had no eligible publication. Xvfb cannot establish
native benefit. The native feedback drain has synthetic coverage only.

SHA-256 identities for the reused build and evidence follow.

| Input or result | SHA-256 |
|---|---|
| Viewer | `f8b33cfbe45e6c51928d9756b47561a5fcaea4e1de1f4d95461c6ebb6e95ddd8` |
| Module | `57d0f1ad18439c01407c314bc9123c40a5134a40b7ae59bd5875ea457f8a91e1` |
| Qt Core | `26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05` |
| Smoke report | `301d684403646005491aa8793d25e2ef37d791914cc3a4ea179e6d7fa5144971` |
| Both smoke analyses | `381cbd94aa32d3570f9e5bd98ec40bfcf8c8e61a0e5587f5fa832da58449a3ff` |
| M5.11 matrix report | `eb35deae16957514b7ba9ed282f4ee04420674d9000632732a0ea351f45c4ad8` |
| M5.9 reader-01 report | `c7797ba22f3f88b52544eb75680a50800962adbb1595ee3ad6ae60ec3c1ca40a` |

Smoke replay matched and two independently generated analyses compared
byte for byte. All 80 matrix and 26 reader attempts replayed unchanged.
The historical C analysis reproduced three passes out of ten. All 96
qualification and five desktop tests passed, including ten focused C/D
tests. Ruff lint and format passed across both directories. Documentation,
storage, whitespace and `task check` (99 tests) passed.

## M5.11 publication repaint coalescing — 2026-12-21

[Approved scope, method and reproduction](m5.11.md). **M5.1 remains failed.**
No native session or runner preparation, production changes or fresh
qualification. The disposable builds used checkout
`ade5e15a622eaa9f5cf0019e49555971ef68a30e` plus the local qualification
hooks. SHA-256 identities follow.

| Release SDK | Viewer | libQMarkdown.so |
|---|---|---|
| 6.8.0 | `4b95e8cd1ad5da47428705c621fa26ddee3ce4937a05256749f8d6bd9411fbc8` | `5397fc075b3f84480d2a8481ac613ebb68d4366b3107e720b92edac73ee314b7` |
| 6.12.0 | `f8b33cfbe45e6c51928d9756b47561a5fcaea4e1de1f4d95461c6ebb6e95ddd8` | `57d0f1ad18439c01407c314bc9123c40a5134a40b7ae59bd5875ea457f8a91e1` |

Both SDKs passed the focused surface lifecycle cases and all ten affected
CTest entries each. The initial destruction assertion depended on reader
teardown order. A detached surface verified cancellation directly. The
strengthened fallback case seeded a covered request and disconnected the
animation callback. Each SDK delivered the precise timeout, issued a flush
and painted the latest publication. Both surface suites passed again.

All nine focused Python tests, 86 qualification tests in total and five
desktop tests passed. Ruff lint and format passed in both directories.
M5.9 run1 replay matched the retained report. Documentation links, storage,
whitespace and `task check` (99 tests) passed.

### Isolated comparison

All 64 instrumented and 16 ordinary A–D processes completed on Xvfb/xcb.
The sandbox blocked the initial smoke display. A separate smoke process
and the matrix used isolated Xvfb outside the sandbox. The initial analysis
and independent replay of build/m511/matrix/report.json matched byte for
byte with SHA-256
`eb35deae16957514b7ba9ed282f4ee04420674d9000632732a0ea351f45c4ad8`.
The two Release trees, test logs and captures occupy about 114 MiB locally.

Each row covers 16 processes. Opportunities count eligible publications,
including prefetch replacements. Delay in milliseconds covers eligible
IDs actually composed. Cadence counts are uninterrupted, mixed and
persistently alternating, in that order. Second deliveries and extra
renders had equal totals in each row.

| Policy and trajectory | Changed ticks | Syncs | Opportunities | Second deliveries | Extra renders | Cadence | Delay median / p95 / max (ms) |
|---|---:|---:|---:|---:|---:|---|---|
| C reference | 2,572 | 6,912 | 4,335 | 387 | 387 | 6 / 6 / 4 | 5.105 / 5.902 / 7.196 |
| D reference | 2,515 | 6,861 | 4,236 | 381 | 381 | 8 / 4 / 4 | 5.299 / 6.049 / 7.526 |
| C repeated | 1,852 | 6,647 | 2,954 | 291 | 291 | 7 / 9 / 0 | 5.119 / 5.868 / 7.296 |
| D repeated | 1,857 | 6,645 | 3,009 | 274 | 274 | 7 / 9 / 0 | 5.293 / 6.044 / 11.105 |

D created 3,624 pending repaints, replaced them 3,621 times and consumed
3,451 through early updates. Stops flushed the other 173. The timer fired
0/3,624 times during the matrix. The focused tests exercised timeout
delivery on both SDKs. Vulkan at 150% and 200% had no eligible publications
on either SDK or trajectory, leaving the effect inconclusive in those
16 processes. All 48 other instrumented processes had opportunities.

Across 27,065 synchronizations replay found zero stale matrices, incorrect
suppressions, missed latest publications or unresolved repaints. Final
content settled in all cases. Each changed tick issued one layout and one
early request. Traversal counters matched across all 32 pairs. Resident
preparations, paints and uploads were zero.

**D passes isolated acceptance and is ready for a separately approved
comparison.** The evidence does not establish that D prevents alternating
rendering. In reference motion, the first extra render followed an ordinary
interval in five mixed C and three mixed D runs. Each had an eligible
publication before the second delivery. C requested an immediate repaint
in all five. D deferred in all three and still saw the second delivery.
One further mixed process per policy had a gap on the first tick.
The four persistently alternating reference processes per policy provided
no opportunity to intervene. Counts depend on how many ticks completed.
Native benefit remains unknown. Keep C as the comparator and retain the
[balanced proposal](m5.11.md#proposed-comparison-requiring-separate-approval)
for separate approval.

## M5.10 offline diagnostics — 2026-12-21

Both independent [analyses](m5.10.md) replayed alignment-01 (20),
alignment-phase-01 (40), alignment-timing-01 (30) and reader-01 (20)
against their saved reports. All 110 measurements matched the baseline,
including 76 uninterrupted, 28 persistently alternating and six mixed at
the expected ticks. C missed 500 two-period deadlines, 129 uninterrupted.
The two ignored build/m510/final_a.json and final_b.json outputs compared
byte for byte. Each SHA-256 was
`d47b84dded7713be4774ce460db4a0851a37aa5d4468974eeecc5e9ca3f66777`.

Five focused tests, 77 qualification tests and five desktop Python tests
passed. Ruff lint and format checks passed across both directories.
Documentation, storage, whitespace and `task check` passed.
C remains a candidate. M5.1 remains failed. The proposed scheduling
experiment requires separate approval.

## M5.9 native comparison — 2026-12-21

**Retain C as a candidate. M5.1 remains failed.** C preserved alignment
and doubled uninterrupted runs from four to eight. Pacing passes rose
from two to three. This single session does not establish a reliable
pacing improvement or justify shipping C.

The owner approved one [reference session](m5.9.md#native-session),
offline comparison and documentation. At dcb26aa, reader-01 completed
both traced preflights, four warmups and all 20 measurements in order
without interruption, rebuild or retry. Both replays matched the saved
report. Two independent analyses including all 90 historical measurements
matched byte for byte. Ignored evidence under build/ comprises
m52/reader-01 (68 MiB) and m59/reader-01-{a,b}.json (47 MiB each).

| Evidence | SHA-256 |
|---|---|
| report.json | `c7797ba22f3f88b52544eb75680a50800962adbb1595ee3ad6ae60ec3c1ca40a` |
| Each analysis | `714f98b794c1dd71d9422747b9daac8e9a13461c493ef05f048f5736efee604c` |

### Renderer correctness

A issued 12,331 ordinary alignment updates and no early requests.
C paired all 15,464 changed motion ticks with an early request, consumption
and suppression of the corresponding alignment update. No missed C starts,
incorrect suppressions or stale revisions occurred. Both recorded one
layout and one assigned revision per change. A had 17,865 painted, 1,205
retained and 91 absent matrix states across 19,161 syncs. C had 18,954
painted and 93 absent across 19,047 syncs. No retained C state was observed.
Every traversal took 6 preparations, 20 paints and 16 uploads. Resident
motion added zero of each.

### Cadence and presentation

Each row covers ten processes. U means uninterrupted, P persistently
alternating and M mixed. Early counts second deliveries preceding both
the next advance and publication at motion start. Pass requires ≥95%
within 1.1 periods, ≥99% within two and no stall over 100 ms in the
same process. Percentages pool intervals separately. All groups had zero
stalls. Native A/C feedback was complete with no discards.

| Session and policy | U/P/M | Early | Pass | Intervals | ≤1.1T % | ≤2T % | Skipped refreshes |
|---|---|---:|---:|---:|---:|---:|---:|
| M5.6 control | 4/6/0 | 6 | 3 | 8264 | 55.84 | 79.57 | 3722 |
| M5.6 treatment | 10/0/0 | 0 | 2 | 11710 | 97.63 | 98.72 | 280 |
| M5.7 control | 6/4/0 | 4 | 1 | 9336 | 72.46 | 86.80 | 2652 |
| M5.7 firstonly | 4/5/1 | 5 | 0 | 8720 | 63.33 | 82.90 | 3268 |
| M5.7 skipfirst | 9/0/1 | 0 | 4 | 11514 | 95.95 | 98.12 | 477 |
| M5.7 suppress | 9/0/1 | 0 | 5 | 11655 | 97.21 | 98.76 | 336 |
| M5.8 control | 2/8/0 | 7 | 2 | 7088 | 32.77 | 68.02 | 4901 |
| M5.8 earlyfirst | 10/0/0 | 0 | 2 | 11617 | 96.86 | 98.47 | 373 |
| M5.8 skipfirst | 10/0/0 | 0 | 3 | 11667 | 97.24 | 98.60 | 324 |
| M5.9 control | 4/5/1 | 5 | 2 | 8720 | 63.26 | 83.17 | 3270 |
| M5.9 every | 8/0/2 | 0 | 3 | 10891 | 90.23 | 95.41 | 1098 |

The five early A starts were precisely the persistent runs. A8 switched
from one to two render frames per change at tick 1424, C0 at tick 5 and
C2 at tick 1243. All three stayed alternating through the end. At each
transition publication preceded the second delivery, which still came
before the next advance. Covering the start did not prevent later changes.
M5.8 earlyfirst sustained uninterrupted cadence in all ten runs and had
better pooled compliance than C, despite one fewer process passing.

Each cell gives cadence, counts within 1.1T / within 2T / total and verdict.
Every uninterrupted failure missed only the two-period target.

| Pair | A control | C every |
|---:|---|---|
| 0 | U 1161 / 1173 / 1180 PASS | M 0 / 314 / 591 FAIL |
| 1 | P 0 / 316 / 594 FAIL | U 1171 / 1183 / 1185 PASS |
| 2 | U 1149 / 1162 / 1174 FAIL | M 760 / 879 / 973 FAIL |
| 3 | U 1151 / 1165 / 1175 PASS | U 1171 / 1180 / 1185 PASS |
| 4 | U 1129 / 1151 / 1164 FAIL | U 1107 / 1127 / 1153 FAIL |
| 5 | P 0 / 314 / 593 FAIL | U 1157 / 1167 / 1177 PASS |
| 6 | P 0 / 315 / 590 FAIL | U 1107 / 1128 / 1153 FAIL |
| 7 | P 0 / 330 / 594 FAIL | U 1142 / 1155 / 1170 FAIL |
| 8 | M 926 / 997 / 1062 FAIL | U 1109 / 1130 / 1154 FAIL |
| 9 | P 0 / 329 / 594 FAIL | U 1103 / 1128 / 1150 FAIL |

### Timing and recovery

A had 1,736 two-refresh intervals within the limit, 1,404 just over
and 64 spanning at least three refreshes. C had 564, 466 and 34.
Using the [signed decomposition](m5.9.md#retained-analysis), the first
increase of at least half a period among A's 1,468 misses was submission
spacing in 1,413, swap progression in one and remaining delay in 52.
Two were distributed. For C the corresponding counts were 372, one,
127 and zero.

The two mixed C runs account for 371 of 500 misses. Submission spacing
led in 368. Of the 371, 339 had no substantial latency rise followed by
long submission spacing, 31 had a rise followed by long spacing and one
ended at the boundary. Among uninterrupted C runs, **post-swap delay**
led in 125 of 129 misses, with submission spacing leading in four.
Of the 125 latency rises, 112 were followed by long submission spacing
and 13 by shorter spacing. The other four had one long and three shorter
follow-ups. All 42 uninterrupted A misses began with post-swap delay,
35 followed by long spacing. These timestamps cannot assign GPU or
compositor responsibility.

Nearest ranks in milliseconds, rounded after classification. Gap covers
all presented intervals. The other rows cover only gaps over two periods.
S, W and P denote submission, swap and presentation.

| Policy and sample | Metric | p50 | p95 | p99 | Max |
|---|---|---:|---:|---:|---:|
| A (8720) | ΔP | 4.1670 | 8.3350 | 8.3360 | 16.6680 |
| A (1468) | ΔS | 8.3446 | 8.8294 | 12.4258 | 12.8739 |
| A (1468) | ΔS − T | 4.1779 | 4.6628 | 8.2592 | 8.7072 |
| A (1468) | Δ(W − S) | -0.0031 | 0.7615 | 3.9597 | 4.9604 |
| A (1468) | Δ(P − W) | 0.0179 | 3.8372 | 4.2649 | 7.9670 |
| A (1465) | Next ΔS | 8.3398 | 9.5835 | 12.6689 | 17.0118 |
| C (10891) | ΔP | 4.1670 | 8.3330 | 8.3350 | 12.5020 |
| C (500) | ΔS | 8.2593 | 8.8043 | 11.9581 | 12.9179 |
| C (500) | ΔS − T | 4.0926 | 4.6376 | 7.7914 | 8.7512 |
| C (500) | Δ(W − S) | 0.0069 | 1.0590 | 3.7643 | 4.4226 |
| C (500) | Δ(P − W) | 0.1025 | 4.2827 | 4.6949 | 8.3232 |
| C (499) | Next ΔS | 8.3323 | 11.9581 | 12.7726 | 12.9652 |

Documentation, storage and whitespace checks passed. `task check` passed all 99 tests.

## M5.9 A/C readiness — 2026-12-21

**M5.1 remains failed.** Recommend separate approval for the
[five-minute A/C session](m5.9.md#ac-runner-preparation). No native
process launched. The reserved reader-01 directory remains unused.
Shipping sources, viewer and disposable binaries are unchanged.

The focused synthetic checks passed. The 112 attempts in m59/run1
replayed against their existing report. The sandbox prevented the first
Xvfb display connection. The runner stopped and preserved reader-smoke-01.
A fresh isolated reader-smoke-02 session completed on Qt 6.12.0 Release,
xcb Vulkan, RTX 4080 Laptop GPU. Replay matched the report.

| Scale | Policy | Changed ticks | Motion early | Syncs | Traversal preparations / paints / uploads |
|---|---|---:|---:|---:|---|
| 100% | A | 210 | 0 | 456 | 6 / 8 / 6 |
| 100% | C | 208 | 208 | 456 | 6 / 8 / 6 |
| 125% | A | 111 | 0 | 467 | 6 / 20 / 16 |
| 125% | C | 143 | 143 | 456 | 6 / 20 / 16 |

All four recorded one layout request per changed tick, zero additional
motion preparations, paints or uploads, zero stale matrices and no incorrect
suppression. Isolated timing cannot establish native cadence or compliance.

All ten retained native sessions replayed unchanged. Two independent
reader analyses covering four smoke and 90 historical measurements matched
byte for byte (SHA-256
`7b31f5eb06f92c3bbbb27dad3694190c3c980520df325069302d69ad02cabd4b`).
M5.8 control and earlyfirst had 2/10 and 10/10 uninterrupted processes,
respectively. Both passed pacing in 2/10 processes. Pooled 1.1 / two-period
fractions were 32.77% / 68.02% and 96.86% / 98.47%. Whether every-change
invalidation improves these results remains open.

Qualification and desktop Python tests passed (72 and 5), along with Ruff
lint and formatting. `task check` passed all 99 tests. Documentation, storage
and whitespace checks passed. Ignored build/m59 uses about 736 MiB including the
existing builds and matrix. The two smoke directories use about 1.8 MiB.

## M5.9 reader invalidation — 2026-12-21

**M5.1 remains failed.** [Approved scope and methods](m5.9.md).
No native capture, shipping change or fresh qualification.

### Isolated reader results

Recommend the [five-minute A/C comparison](m5.9.md#proposed-native-session-requiring-separate-approval)
for separate approval. B detected all 113 expected starts but reactivated
during continuous scrolling in 9/16 reference processes. At 125% Vulkan it
requested early on 68/144 changed ticks on Qt 6.8 and 72/141 on Qt 6.12.
Exact composition can recur within motion. C has the simpler rule and
covered every changed tick. Neither candidate establishes native pacing.

Both Release SDKs completed OpenGL (llvmpipe) and Vulkan (RTX 4080 Laptop)
on Xvfb at 100%, 125%, 150% and 200%. Each row contains 16 fresh processes.
Sync counts include startup and traversal. Requests and coalescing below
cover motion only.

| Policy | Motion | Changed ticks | Early requests | Coalesced | Stale / syncs |
|---|---|---:|---:|---:|---:|
| A | Reference | 2,492 | 0 | 0 | 0 / 6,913 |
| A | Repeated | 1,816 | 0 | 0 | 0 / 6,666 |
| B | Reference | 2,541 | 412 | 0 | 0 / 6,875 |
| B | Repeated | 1,848 | 390 | 732 | 0 / 6,654 |
| C | Reference | 2,543 | 2,543 | 0 | 0 / 6,868 |
| C | Repeated | 1,867 | 1,867 | 3,564 | 0 / 6,673 |

All 96 diagnostic and 16 ordinary A–D attempts completed with clean logs,
valid traversal and frame correlation. All diagnostic attempts had one
layout request per changed tick. Traversal preparation, paint and upload
counts matched the corresponding control. All three motion counters
remained zero. No incorrect or expired suppression, unexpected fallback,
overflow, malformed evidence, crash or hang in the matrix. The raw matrix
and byte-checked replay report are in `build/m59/run1`. Before the matrix,
the sandbox blocked Xvfb display access and the old Vulkan-only guard
rejected the first OpenGL launch. The successful run used isolated xcb
outside the sandbox and a guard exemption confined to the M5.9 build.

The isolated surface cases passed all policies with fractional changes,
reversal, hidden and custom viewports, window replacement, scaling,
selection and correction signals, navigation, keyboard focus, interrupted
flick and document replacement. Both SDKs passed all ten affected CTest
entries each. All 62 qualification and five desktop Python tests passed,
including negative request, retained matrix, missing feedback, signed
identity and threshold fixtures. Ruff lint and format, `task check` (99 tests,
documentation and storage), and whitespace checks passed. Ignored M5.9
storage including both builds, traces and detailed reports was about 733 MiB.

### Retained deadlines

All ten retained native reports replayed unchanged. Two independent runs
of `qualification/presentation.py` produced byte-identical directories
`build/m59/final1` and `final2`, each with 90 process reports and a summary
(SHA-256 of summary
`ea78199f76e206f228ec3e82ed27308d3957fa03b4910e9ea23df19375d0336d`).
All 91,571 intervals satisfied both integer timing identities. No discarded,
incomplete or ambiguous observations. Each one-step interval met 1.1 periods.

| Cadence | Processes | One | Two within | Two over | Three or more |
|---|---:|---:|---:|---:|---:|
| Uninterrupted | 64 | 72,907 | 975 | 903 | 25 |
| Persistent alternation | 23 | 0 | 7,204 | 6,052 | 351 |
| Mixed | 3 | 2,725 | 230 | 182 | 17 |

First increase of at least half a period among skipped refresh intervals,
using the ordered decomposition in the design. Each row pools only the
processes contributing to it.

| Cadence and steps | Processes | Submission spacing | Swap progression | Remaining delay | Distributed |
|---|---:|---:|---:|---:|---:|
| Uninterrupted, two within | 64 | 30 | 0 | 944 | 1 |
| Uninterrupted, two over | 64 | 20 | 0 | 882 | 1 |
| Uninterrupted, ≥3 | 16 | 2 | 0 | 23 | 0 |
| Persistent, two within | 23 | 7,197 | 3 | 0 | 4 |
| Persistent, two over | 23 | 6,048 | 1 | 0 | 3 |
| Persistent, ≥3 | 23 | 351 | 0 | 0 | 0 |
| Mixed, two within | 3 | 197 | 0 | 33 | 0 |
| Mixed, two over | 3 | 154 | 3 | 25 | 0 |
| Mixed, ≥3 | 3 | 17 | 0 | 0 | 0 |

Nearest ranks in ms for uninterrupted two-step intervals, 64 processes
per row. The reports preserve nanoseconds, signed changes, phase,
outstanding counts, GUI and render stages and the recovery interval.

| Component | Two-step result | p50 | p95 | p99 | Max |
|---|---|---:|---:|---:|---:|
| Submission spacing | Within | 4.250 | 5.887 | 6.858 | 7.524 |
| Submission spacing | Over | 4.252 | 4.727 | 6.673 | 7.562 |
| Swap progression | Within | 0.221 | 0.301 | 0.355 | 0.436 |
| Swap progression | Over | 0.222 | 0.305 | 0.366 | 0.504 |
| Remaining delay change | Within | 4.078 | 4.401 | 4.682 | 5.314 |
| Remaining delay change | Over | 4.074 | 4.425 | 4.757 | 5.402 |

The two-step boundary is 8,333,298 ns. Every passing two-step observation
was 298 ns inside. The median failing excess was 702 ns in each cadence.
The microsecond timestamp grid separates very similar events. Keep the
exact threshold and investigate the skip independently of its verdict.

In uninterrupted runs, 1,849 of 1,903 skips first showed a substantial
increase after swap. All 1,903 had one earlier measured frame outstanding
at submission, a short swap and two publication requests before delivery.
Alignment executed in 1,298 and was suppressed in 605. One outstanding
frame was also common on ordinary one-step intervals (72,830 of 72,907).
These counts describe measured submissions only.

Two skips ended the capture. For the other 1,901, a substantial latency
rise preceded 1,641 of 1,648 long next submission intervals. Another
210 rises had normal next spacing. Following presentation returned to one
step in 1,896 cases. Median next spacing was 8.144 ms for passing two-step
intervals and 8.175 ms for failing ones. A long recovery interval alone
does not identify where the original delay occurred.

### Startup and late transitions

The second delivery preceded both publication and the next advance in
all 15 historical persistent starts and seven of eight M5.8 persistent
controls, versus zero of 67 other processes. In A8 publication preceded
the second delivery, which still preceded swap completion and tick two.
Publication ordering alone cannot identify all persistent starts.

In B0, C6 and D2 the late transition followed ticks 1294, 1467 and 1464.
A publication occurred between deliveries in each case. The first gap
with an intervening render spanned two refreshes even though submission
spacing was only 3.876, 3.964 and 3.602 ms respectively. Latency rose by
4.458, 4.370 and 4.733 ms. The following submission intervals lengthened
to 8.688, 8.590 and 8.651 ms and alternation persisted.

Investigate the extra render and GUI delivery for persistent alternation.
For uninterrupted skips, correlate each surface commit and feedback ID
with a GPU completion fence, compositor latch or missed latch, and output
page flip on the same monotonic clock. The existing signals cannot
distinguish GPU readiness from compositor or display scheduling.

## M5.8 native first motion — 2026-12-21

**M5.1 remains failed.** C combined B’s uninterrupted cadence with A’s
correct first synchronization. Only C5 and C9 passed both pacing limits.
Seek separate approval to design early invalidation for production and
investigate submission timing and presentation latency independently.
Ten measurements per policy give limited confidence about recurrence.

| Policy | Uninterrupted | Persistent | Mixed | Stale syncs / total syncs | Pacing passes |
|---|---:|---:|---:|---:|---:|
| A control | 2 | 8 | 0 | 0 / 19,177 | 2 |
| B skipfirst | 10 | 0 | 0 | 10 / 19,017 | 3 |
| C earlyfirst | 10 | 0 | 0 | 0 / 18,968 | 2 |

### Capture and evidence integrity

The owner authorized [section 4](m5.8.md) once. The existing Qt 6.12.0
Release viewer with M55_UPDATES, M56_ALIGNMENT, M57_PHASE and M58_TIMING
enabled completed the specified order without interruption, rebuild or
retry. Wayland Vulkan A used the NVIDIA GeForce RTX 4080 Laptop GPU and
focused eDP-1 on workspace 6 at 2560 × 1600, 125%, 240.001 Hz. Each fresh
process used 100 KiB, 480 × 640, 720 logical px/s and 2 s warmup plus 5 s
measurement. No production change or fresh qualification took place.

Both replays reproduced the saved report for three protocol preflights,
six warmups and 30 measurements. All 39 passed traversal, authoritative
frame association, bounded event and intervention checks. All 38,876
measured frames received feedback without discard or fallback. No stalls
over 100 ms. The traces contain 1,111,684 events, 74,365 render syncs
and 54,959 tick assignments. Each C process issued exactly one early
request, A and B none. B and C suppressed only the first alignment update.
A executed every update. Across all 13 processes per policy, only B had
stale alignment, once per process.

Raw evidence remains in `build/m52/alignment-timing-01`. Independent
`build/m58/native-analysis-{1,2}.json` reports matched byte for byte.

| File | SHA-256 |
|---|---|
| viewer | `acfc952107599c7e30ead83fc7f0d5e3e07e7b03e2e095056b2ad85d982c7864` |
| libQMarkdown.so.1.18.0 | `b94a30f88eddf95ad6a8999092daa212f42c2b0bdc479774f123d946e5c3e1e2` |
| libQMarkdownPlugin.so | `81b1cebc507316830a11e4805c87de59a7e273f8fa7b509efe4c082401a99fe1` |
| libQt6Core.so.6.12.0 | `26341368e3f2017ab9e33a3faa8806ae87fd59f2f8491f4c5aa7e8c1053b8a05` |
| Each analysis | `ae5f69c43c9496b704353ba35a296a3fbdc729bdfdf2f3fe1e3dc4aa3fe6ab09` |

### First-motion ordering

Times are rounded µs from the first advance. Set and Window mark setter
and explicit update returns. Early gives entry/return. D1 and D2 are
update deliveries. Sync marks entry, Swap completion, Pub the first
publication and T2 the next advance. Ordering uses unrounded timestamps.
Every setter changed pending from false to true. It stayed true through
C’s early request and the explicit request in all policies. Delivery and
assignment saw false. A raised pending at alignment update, B and C left
it false.

| Run | Set | Early | Window | D1 | Assigned | Sync | Submitted | Swap | D2 | Pub | T2 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A0 | 4 | — | 5 | 3889 | 3894 | 4064 | 4117 | 4194 | 4145 | 4413 | 4559 |
| A1 | 5 | — | 6 | 3817 | 3828 | 3874 | 3924 | 3999 | 3942 | 4115 | 4365 |
| A2 | 4 | — | 5 | 4382 | 4397 | 4451 | 4478 | 4526 | 4468 | 4607 | 4548 |
| A3 | 2 | — | 3 | 4122 | 4129 | 4204 | 4260 | 4303 | 8253 | 4344 | 4599 |
| A4 | 5 | — | 6 | 4058 | 4068 | 4096 | 4125 | 4185 | 4113 | 4306 | 4265 |
| A5 | 4 | — | 5 | 4150 | 4156 | 4216 | 4286 | 4393 | 4316 | 4509 | 4745 |
| A6 | 3 | — | 5 | 4257 | 4263 | 4299 | 4329 | 4382 | 4316 | 4463 | 4403 |
| A7 | 4 | — | 5 | 4073 | 4079 | 4211 | 4264 | 4356 | 8320 | 4344 | 4620 |
| A8 | 2 | — | 4 | 3954 | 3972 | 4157 | 4423 | 8521 | 8450 | 4532 | 8655 |
| A9 | 2 | — | 4 | 4140 | 4146 | 4175 | 4206 | 4255 | 4197 | 4297 | 4277 |
| B0 | 2 | — | 3 | 4538 | 4542 | 4576 | 4622 | 4707 | 8720 | 4864 | 5016 |
| B1 | 6 | — | 8 | 3872 | 3875 | 3953 | 3991 | 4069 | 8190 | 4017 | 4205 |
| B2 | 2 | — | 4 | 4087 | 4092 | 4148 | 4239 | 4279 | 8278 | 4499 | 4307 |
| B3 | 3 | — | 4 | 3997 | 4001 | 4162 | 4207 | 4281 | 8176 | 4301 | 4445 |
| B4 | 6 | — | 7 | 3802 | 3806 | 3953 | 4010 | 4100 | 8173 | 4136 | 4309 |
| B5 | 6 | — | 7 | 4133 | 4137 | 4178 | 4224 | 4312 | 8462 | 4317 | 4467 |
| B6 | 2 | — | 4 | 3717 | 3722 | 3752 | 3807 | 3863 | 8029 | 4077 | 3873 |
| B7 | 2 | — | 4 | 4107 | 4114 | 4193 | 4226 | 4277 | 8273 | 4346 | 4518 |
| B8 | 2 | — | 4 | 4161 | 4166 | 4198 | 4220 | 4264 | 8400 | 4331 | 4478 |
| B9 | 2 | — | 4 | 4097 | 4104 | 4215 | 4258 | 4338 | 8323 | 4348 | 4527 |
| C0 | 7 | 7/8 | 10 | 4609 | 4614 | 4811 | 4891 | 5001 | 8448 | 4939 | 5097 |
| C1 | 2 | 2/4 | 5 | 3920 | 3925 | 3981 | 4023 | 4098 | 8331 | 4229 | 4364 |
| C2 | 3 | 3/4 | 5 | 4190 | 4198 | 4235 | 4270 | 4329 | 8474 | 4463 | 4344 |
| C3 | 3 | 3/4 | 5 | 4193 | 4209 | 4389 | 4441 | 4519 | 8415 | 4448 | 4686 |
| C4 | 5 | 5/6 | 7 | 4078 | 4094 | 4145 | 4193 | 4276 | 7964 | 4272 | 4406 |
| C5 | 3 | 3/4 | 5 | 4225 | 4231 | 4264 | 4339 | 4385 | 8539 | 4448 | 4606 |
| C6 | 3 | 3/5 | 6 | 4276 | 4282 | 4387 | 4436 | 4515 | 8294 | 4439 | 4685 |
| C7 | 5 | 5/6 | 7 | 3917 | 3925 | 4033 | 4109 | 4206 | 8083 | 4172 | 4407 |
| C8 | 3 | 3/5 | 6 | 4364 | 4372 | 4436 | 4505 | 4605 | 8457 | 4782 | 4616 |
| C9 | 4 | 4/5 | 6 | 4131 | 4135 | 4434 | 4487 | 4564 | 9717 | 4477 | 4583 |

The [retained comparison](#retained-measurements) found D2 before both
Pub and T2 in all 15 persistent runs and none of the other 45. Here that
held for seven of eight persistent controls. A8 published while pending
at 4.532 ms, after submission but before D2 at 8.450 ms. Its extra sync
started at 8.547 ms after the first swap. D2 preceded both swap completion
and T2 in all eight persistent controls and none of the 22 uninterrupted
runs. This association does not establish Qt’s internal scheduling cause.

No late transition recurred. As in M5.7 B0, C6 and D2, M5.8 C9 published
after sync ended and before submission (4.442, 4.477 and 4.487 ms).
Publication raised pending, but swap completed at 4.564 ms before D2.
Publication in this window alone was insufficient to induce alternation.

### Measurement detail

Suffixes identify zero-based rounds. For ticks 1–10 add 0…9 times one
(U) or two (P) to the first render serial. The stride never changed.
AS counts short armed swaps. IL gives long intervening swaps over all
intervening swaps. Short means below half a refresh, using nominal 240 Hz
for swaps without feedback. Y is the requested first translation in
millionths of a physical pixel. A and C painted revision 1 as requested
with zero displacement at matrix precision. B retained revision 0 at zero
translation for one sync, so Y also gives its displacement. Recovery is
in ms. No later mismatches occurred.

Presentation percentages use ≥95% within 1.1 periods and ≥99% within two,
with zero stalls required. Feedback gave 4,166,649 ns per period, hence
4,583,313.9 and 8,333,298 ns limits before display rounding. Δ counts
sequence steps 1/2/3. Space and Latency are median submission spacing
and submission-to-presentation latency in ms. Verdict covers pacing alone.

| Run | Cadence | Ticks | First | AS | IL | Y | Recovery | 1.1× % | 2× % | Δ | Space | Latency | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| A0 | P | 836 | 253 | 1 | 834/835 | 134.1 | — | 0.000 | 53.950 | 0/586/9 | 8.333 | 11.671 | FAIL |
| A1 | P | 827 | 253 | 2 | 824/826 | 175.5 | — | 0.000 | 54.266 | 0/559/27 | 8.354 | 11.599 | FAIL |
| A2 | P | 837 | 253 | 2 | 835/836 | 209.7 | — | 0.000 | 52.517 | 0/589/7 | 8.343 | 11.662 | FAIL |
| A3 | U | 1660 | 254 | 1660 | 0/0 | 207.9 | — | 98.304 | 99.067 | 1159/20/0 | 4.171 | 7.590 | PASS |
| A4 | P | 832 | 256 | 1 | 831/831 | 259.2 | — | 0.000 | 53.638 | 0/574/17 | 8.342 | 11.644 | FAIL |
| A5 | P | 826 | 253 | 1 | 825/825 | 165.6 | — | 0.000 | 51.282 | 0/556/29 | 8.357 | 11.641 | FAIL |
| A6 | P | 837 | 253 | 4 | 833/836 | 172.8 | — | 0.000 | 50.084 | 0/587/8 | 8.339 | 11.666 | FAIL |
| A7 | U | 1662 | 253 | 1662 | 0/0 | 196.2 | — | 98.561 | 99.492 | 1164/16/1 | 4.168 | 7.565 | PASS |
| A8 | P | 835 | 256 | 1 | 834/834 | 342.9 | — | 0.000 | 52.357 | 0/584/10 | 8.337 | 11.569 | FAIL |
| A9 | P | 827 | 255 | 4 | 820/826 | 184.5 | — | 0.000 | 51.195 | 0/558/28 | 8.353 | 11.644 | FAIL |
| B0 | U | 1664 | 253 | 1664 | 0/0 | 173.7 | 4.192 | 98.648 | 99.239 | 1167/16/0 | 4.168 | 7.577 | PASS |
| B1 | U | 1628 | 253 | 1628 | 0/0 | 231.3 | 4.454 | 95.554 | 97.733 | 1096/50/1 | 4.173 | 7.608 | FAIL |
| B2 | U | 1641 | 254 | 1641 | 0/0 | 221.4 | 4.256 | 96.638 | 98.448 | 1121/39/0 | 4.178 | 7.620 | FAIL |
| B3 | U | 1659 | 253 | 1659 | 0/0 | 100.8 | 4.198 | 98.132 | 99.066 | 1156/22/0 | 4.168 | 7.615 | PASS |
| B4 | U | 1658 | 253 | 1658 | 0/0 | 219.6 | 4.391 | 98.131 | 98.895 | 1155/22/0 | 4.174 | 7.618 | FAIL |
| B5 | U | 1655 | 253 | 1655 | 0/0 | 203.4 | 4.370 | 97.871 | 98.637 | 1149/25/0 | 4.165 | 7.598 | FAIL |
| B6 | U | 1632 | 253 | 1632 | 0/0 | 189.9 | 4.343 | 95.917 | 97.828 | 1104/46/1 | 4.172 | 7.660 | FAIL |
| B7 | U | 1638 | 252 | 1638 | 0/0 | 186.3 | 4.110 | 96.370 | 98.617 | 1115/42/0 | 4.171 | 7.602 | FAIL |
| B8 | U | 1641 | 253 | 1641 | 0/0 | 165.6 | 4.227 | 96.638 | 98.448 | 1121/39/0 | 4.165 | 7.575 | FAIL |
| B9 | U | 1661 | 253 | 1661 | 0/0 | 164.7 | 4.223 | 98.390 | 99.068 | 1161/19/0 | 4.169 | 7.591 | PASS |
| C0 | U | 1633 | 253 | 1633 | 0/0 | 189.9 | — | 95.920 | 97.830 | 1105/47/0 | 4.174 | 7.588 | FAIL |
| C1 | U | 1647 | 253 | 1647 | 0/0 | 198.9 | — | 97.170 | 98.628 | 1133/33/0 | 4.172 | 7.594 | FAIL |
| C2 | U | 1641 | 253 | 1641 | 0/0 | 264.6 | — | 96.638 | 98.534 | 1121/39/0 | 4.168 | 7.647 | FAIL |
| C3 | U | 1610 | 253 | 1610 | 0/0 | 155.7 | — | 94.420 | 97.254 | 1066/56/7 | 4.182 | 7.591 | FAIL |
| C4 | U | 1641 | 253 | 1641 | 0/0 | 214.2 | — | 96.724 | 98.534 | 1122/37/1 | 4.171 | 7.577 | FAIL |
| C5 | U | 1673 | 253 | 1673 | 0/0 | 206.1 | — | 99.413 | 99.581 | 1185/7/0 | 4.165 | 7.624 | PASS |
| C6 | U | 1641 | 254 | 1641 | 0/0 | 194.4 | — | 96.638 | 98.276 | 1121/39/0 | 4.176 | 7.563 | FAIL |
| C7 | U | 1649 | 253 | 1649 | 0/0 | 196.2 | — | 97.346 | 98.716 | 1137/31/0 | 4.175 | 7.617 | FAIL |
| C8 | U | 1635 | 253 | 1635 | 0/0 | 238.5 | — | 96.101 | 98.180 | 1109/45/0 | 4.172 | 7.626 | FAIL |
| C9 | U | 1657 | 253 | 1657 | 0/0 | 263.7 | — | 98.044 | 99.065 | 1153/23/0 | 4.181 | 7.568 | PASS |

All eight persistent runs failed. Among 22 uninterrupted runs, 15 failed
the two-period limit, including C3 which also missed the fast limit.
Of 713 uninterrupted two-step intervals, 366 met the exact two-period
limit and 347 exceeded it. All 11 three-step intervals missed. Persistent
runs had 2,478 passing and 2,115 failing two-step intervals plus 135
three-step misses.

Pooling uninterrupted intervals by two-period result, median submission
spacing was 4.171 ms for passes and 4.243 ms for misses. Median latency
went from 7.601 to 7.597 ms across passing pairs and from 7.597 to
11.705 ms across misses. Investigate where that extra refresh arises
between submission and presentation, retaining adjacent submission times
and exact feedback deadlines. The early update alone did not resolve it.
Production changes and fresh qualification remain separate decisions.

## M5.8 first-motion timing — 2026-12-21

**M5.1 remains failed.** [Sections 1–3](m5.8.md) and documentation are
complete. The isolated alignment gate passed. This stage ended before the separately approved native session above.

### Retained measurements

Analyzed each measurement in `alignment-01` and `alignment-phase-01`.
All 60 first setters returned with a pending update. Only the 15 persistently
alternating processes had a second delivery before both tick two's advance
and the first publication after motion began. These are observed events.
They do not establish how Qt chose to schedule a render.

| Session and policy | Persistent process indices | Late onset | Uninterrupted count |
|---|---|---|---:|
| M5.6 control | 2, 4, 5, 6, 7, 9 | None | 4 |
| M5.6 treatment | None | None | 10 |
| M5.7 A | 0, 1, 4, 5 | None | 6 |
| M5.7 B | None | 0 | 9 |
| M5.7 C | 1, 2, 3, 5, 8 | 6 | 4 |
| M5.7 D | None | 2 | 9 |

At each late transition the armed sync painted the previous generation.
After sync ended, publication raised pending from false to true before
submission. The second delivery preceded swap completion. An intervening
sync then painted the new generation before the next reader tick.
Times below are microseconds from the triggering advance, rounded.

| M5.7 | Tick | Sync end | Published | Submitted | Second delivery | Swap | Extra sync | Painted generation |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| B0 | 1294 | 3580 | 3695 | 3808 | 3858 | 3924 | 3946 | 1417 → 1418 |
| C6 | 1467 | 2560 | 2809 | 2920 | 3021 | 3191 | 3247 | 1590 → 1591 |
| D2 | 1464 | 3862 | 3926 | 4024 | 4164 | 4344 | 4398 | 1587 → 1588 |

B0 executed the recurring alignment update. C6 and D2 suppressed it.
Publication timing therefore warrants independent investigation.

The existing deadline analysis retains sequence steps, signed excess,
latency and adjacent frame context. Across processes the median submission
spacing ranged from 4.161 to 4.182 ms for uninterrupted cadence and
8.321 to 8.356 ms for persistent alternation. Corresponding median
submission-to-presentation latencies ranged from 7.543 to 7.660 ms and
11.623 to 11.726 ms. Only 15/42 uninterrupted measurements passed pacing.
All 15 persistent and three mixed measurements failed.

### Isolated verification

Built the instrumented Qt 6.12.0 Release copy in `build/m58`.
Sandboxed Xvfb connections failed in `m58-smoke-01` and `m58-compat-01`.
Fresh isolated runs outside the sandbox completed. All three Vulkan A
processes in `m58-smoke-02` passed traversal and authoritative correlation
on the NVIDIA GeForce RTX 4080 Laptop GPU.

| Policy | Ticks | Syncs | Early calls | Suppressions | Stale syncs |
|---|---:|---:|---:|---:|---:|
| A control | 25 | 296 | 0 | 0 | 0 |
| B skipfirst | 34 | 314 | 0 | 1 | 1 |
| C earlyfirst | 32 | 313 | 1 | 1 | 0 |

C entered and returned from the early call with pending true. Its first
sync painted revision 1 with the requested translation at matrix precision.
B retained revision 0 for one sync and recovered after 49.798 ms.
C still alternated under Xvfb. Isolated runs have no native presentation
feedback and cannot resolve the desktop pacing question.

All nine retained native sessions replayed unchanged. Two independent
timing analyses of both retained alignment sessions and the isolated
trio matched byte for byte in `build/m58/report-{1,2}.json`. Both
ordinary viewers rebuilt and all 16 Qt 6.8.0 and 6.12.0 OpenGL/Vulkan
A–D combinations passed in `m58-compat-02`. Both new completed sessions
also replayed. Qualification tests passed 52/52 and desktop tests 5/5.
Ruff lint and formatting passed for both directories. `task check` passed
99 tests. Documentation, artifact storage and whitespace checks passed.

## M5.7 native alignment phases — 2026-12-21

**M5.1 remains failed.** Keep the production alignment update. Investigate
first-motion invalidation and the first swap transition in M5.8, alongside
late transitions, retained-node correctness and presentation latency.

### Session and integrity

The owner separately authorized [section 5](m5.7.md) once. The existing
instrumented build at `a43ee7c` completed `alignment-phase-01` in 484.3 s
(16:56:59–17:05:03 local), without rebuild, interruption or retry. Qt 6.12.0
Release, Wayland Vulkan A, NVIDIA GeForce RTX 4080 Laptop GPU, focused eDP-1,
2560 × 1600, 125%, 240.001 Hz. Each fresh process used 100 KiB, 480 × 640,
720 logical px/s, 2 s warmup and 5 s measurement.

All four protocol preflights, eight warmups and 40 measurements exited
cleanly in the specified order. Both replays reproduced the saved report,
including traversal (60 forward and 60 reverse steps), motion boundaries,
variant, bounded events, generation and publication tracking, matrix
observations and authoritative frame joins. All 52,439 measured frames had
presentation feedback. Zero missing, discarded, fallback, overflow or stalls
over 100 ms. All 99,278 renders had sync observations. Every one of 74,115
ticks had exactly one assignment. Executed/suppressed decisions across all
13 processes per variant were A 16,534/0, B 21,256/13, C 13/15,622 and
D 0/20,677. Two independent analyses compared byte for byte equal.
Ignored storage holds the capture under `build/m52/alignment-phase-01`
and both reports under `build/m57/native-analysis-{1,2}.json`.

### Main measurements

| Policy | Uninterrupted (U) | Persistent (P) | Mixed (M) | Pacing passes |
| --- | ---: | ---: | ---: | ---: |
| M5.6 control | 4 | 6 | 0 | 3 |
| M5.6 treatment | 10 | 0 | 0 | 2 |
| A control | 6 | 4 | 0 | 1 |
| B skipfirst | 9 | 0 | 1 | 4 |
| C firstonly | 4 | 5 | 1 | 0 |
| D suppress | 9 | 0 | 1 | 5 |

A and D reproduced the M5.6 distinction in persistent alternation. D2
limits the earlier observation of complete elimination. Ten runs per
policy cannot establish a change in incidence between sessions.

Run suffixes are zero-based measurement rounds. First is the zero-based
render serial of tick one. For ticks 1–10 add 0…9 times two for P and
times one for U and M. Each delta of two includes one intervening render.
AS counts short armed swaps and IL long intervening swaps (short means
below half a refresh). Stale counts cover tick one, remaining warmup,
measurement and tail. Max is physical pixels. Compliance requires ≥95%
within 1.1 periods and ≥99% within two, with zero stalls over 100 ms.
Miss and streak count over-two intervals and their longest run. Spacing
and latency are median submission spacing and submission-to-presentation
time in ms, each shown as within-two/over-two.

| Run | Mode | Ticks | First | AS | IL | Stale | Max | 1.1 % | Two % | Miss | Streak | Spacing | Latency | Pacing |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| A0 | P | 835 | 253 | 1 | 834 | 0/0/0/0 | 0.0000 | 0.000 | 53.794 | 274 | 5 | 8.346/8.335 | 11.654/11.700 | FAIL |
| A1 | P | 830 | 253 | 2 | 824 | 0/0/0/0 | 0.0000 | 0.000 | 50.850 | 289 | 4 | 8.326/8.350 | 11.677/11.707 | FAIL |
| A2 | U | 1656 | 253 | 1656 | 0 | 0/0/0/0 | 0.0000 | 97.957 | 99.319 | 8 | 1 | 4.173/4.344 | 7.623/11.634 | PASS |
| A3 | U | 1644 | 253 | 1644 | 0 | 0/0/0/0 | 0.0000 | 96.991 | 98.452 | 18 | 1 | 4.176/4.292 | 7.538/11.609 | FAIL |
| A4 | P | 828 | 254 | 1 | 820 | 0/0/0/0 | 0.0000 | 0.000 | 52.048 | 281 | 4 | 8.356/8.343 | 11.639/11.682 | FAIL |
| A5 | P | 832 | 257 | 2 | 830 | 0/0/0/0 | 0.0000 | 0.000 | 50.847 | 290 | 5 | 8.329/8.349 | 11.725/11.707 | FAIL |
| A6 | U | 1639 | 253 | 1639 | 0 | 0/0/0/0 | 0.0000 | 96.546 | 98.446 | 18 | 1 | 4.170/4.342 | 7.576/11.611 | FAIL |
| A7 | U | 1643 | 254 | 1643 | 0 | 0/0/0/0 | 0.0000 | 96.819 | 98.796 | 14 | 1 | 4.170/4.230 | 7.637/11.745 | FAIL |
| A8 | U | 1646 | 253 | 1646 | 0 | 0/0/0/0 | 0.0000 | 97.082 | 98.884 | 13 | 1 | 4.164/4.278 | 7.568/11.705 | FAIL |
| A9 | U | 1636 | 253 | 1636 | 0 | 0/0/0/0 | 0.0000 | 96.190 | 97.662 | 27 | 1 | 4.164/4.273 | 7.589/11.653 | FAIL |
| B0 | M | 1478 | 254 | 1294 | 184 | 1/0/0/0 | 0.0002 | 80.361 | 90.982 | 90 | 4 | 4.198/8.326 | 7.619/11.697 | FAIL |
| B1 | U | 1647 | 253 | 1647 | 0 | 1/0/0/0 | 0.0001 | 97.256 | 98.542 | 17 | 1 | 4.166/4.304 | 7.576/11.635 | FAIL |
| B2 | U | 1658 | 253 | 1658 | 0 | 1/0/0/0 | 0.0002 | 98.131 | 99.150 | 10 | 1 | 4.167/4.367 | 7.610/11.494 | PASS |
| B3 | U | 1636 | 253 | 1636 | 0 | 1/0/0/0 | 0.0002 | 96.190 | 98.528 | 17 | 1 | 4.180/4.340 | 7.581/11.555 | FAIL |
| B4 | U | 1652 | 253 | 1652 | 0 | 1/0/0/0 | 0.0002 | 97.694 | 99.146 | 10 | 1 | 4.170/4.313 | 7.632/11.764 | PASS |
| B5 | U | 1635 | 253 | 1635 | 0 | 1/0/0/0 | 0.0002 | 96.101 | 97.747 | 26 | 1 | 4.181/4.208 | 7.642/11.753 | FAIL |
| B6 | U | 1664 | 253 | 1664 | 0 | 1/0/0/0 | 0.0002 | 98.648 | 99.239 | 9 | 1 | 4.165/4.169 | 7.646/11.865 | PASS |
| B7 | U | 1653 | 253 | 1653 | 0 | 1/0/0/0 | 0.0002 | 97.696 | 98.720 | 15 | 1 | 4.178/4.132 | 7.603/11.720 | FAIL |
| B8 | U | 1654 | 254 | 1654 | 0 | 1/0/0/0 | 0.0002 | 97.869 | 99.147 | 10 | 1 | 4.169/4.242 | 7.617/11.682 | PASS |
| B9 | U | 1646 | 253 | 1646 | 0 | 1/0/0/0 | 0.0002 | 97.253 | 98.884 | 13 | 1 | 4.167/4.222 | 7.655/11.801 | FAIL |
| C0 | U | 1645 | 256 | 1645 | 0 | 0/0/0/0 | 0.0000 | 96.993 | 98.969 | 12 | 1 | 4.164/4.265 | 7.568/11.627 | FAIL |
| C1 | P | 827 | 253 | 3 | 825 | 0/238/586/1 | 0.9096 | 0.000 | 53.333 | 273 | 4 | 8.374/8.328 | 11.644/11.655 | FAIL |
| C2 | P | 838 | 253 | 3 | 837 | 0/238/597/1 | 0.9420 | 0.000 | 54.698 | 270 | 4 | 8.373/8.317 | 11.682/11.722 | FAIL |
| C3 | P | 836 | 253 | 2 | 835 | 0/238/596/0 | 0.9689 | 0.000 | 53.109 | 279 | 4 | 8.356/8.347 | 11.660/11.662 | FAIL |
| C4 | U | 1659 | 253 | 1659 | 0 | 0/0/0/0 | 0.0000 | 98.217 | 98.896 | 13 | 1 | 4.173/4.152 | 7.556/11.585 | FAIL |
| C5 | P | 837 | 253 | 2 | 836 | 0/238/596/1 | 0.9403 | 0.000 | 54.622 | 270 | 3 | 8.356/8.321 | 11.645/11.657 | FAIL |
| C6 | M | 1561 | 253 | 1467 | 94 | 0/0/93/0 | 0.7789 | 89.269 | 94.635 | 58 | 3 | 4.177/8.270 | 7.588/11.657 | FAIL |
| C7 | U | 1640 | 253 | 1640 | 0 | 0/0/0/0 | 0.0000 | 96.549 | 98.274 | 20 | 1 | 4.168/4.249 | 7.609/11.623 | FAIL |
| C8 | P | 833 | 253 | 2 | 830 | 0/238/593/0 | 0.9408 | 0.000 | 52.365 | 282 | 7 | 8.328/8.345 | 11.714/11.736 | FAIL |
| C9 | U | 1656 | 253 | 1656 | 0 | 0/0/0/0 | 0.0000 | 98.043 | 98.809 | 14 | 1 | 4.167/4.353 | 7.625/11.770 | FAIL |
| D0 | U | 1669 | 256 | 1669 | 0 | 1/0/0/0 | 0.0001 | 99.074 | 99.747 | 3 | 1 | 4.172/4.353 | 7.593/11.659 | PASS |
| D1 | U | 1655 | 253 | 1655 | 0 | 1/0/0/0 | 0.0002 | 97.871 | 99.063 | 11 | 1 | 4.163/4.196 | 7.599/11.738 | PASS |
| D2 | M | 1555 | 253 | 1464 | 91 | 1/0/90/0 | 0.8905 | 89.116 | 95.256 | 51 | 2 | 4.180/8.331 | 7.618/11.460 | FAIL |
| D3 | U | 1653 | 253 | 1653 | 0 | 1/0/0/0 | 0.0006 | 97.782 | 98.976 | 12 | 1 | 4.168/4.294 | 7.591/11.674 | FAIL |
| D4 | U | 1645 | 253 | 1645 | 0 | 1/0/0/0 | 0.0001 | 96.993 | 98.797 | 14 | 1 | 4.181/4.280 | 7.626/11.691 | FAIL |
| D5 | U | 1669 | 253 | 1669 | 0 | 1/0/0/0 | 0.0002 | 99.074 | 99.327 | 8 | 1 | 4.170/4.120 | 7.620/11.751 | PASS |
| D6 | U | 1641 | 254 | 1641 | 0 | 1/0/0/0 | 0.0002 | 96.638 | 98.621 | 16 | 1 | 4.171/4.261 | 7.588/11.738 | FAIL |
| D7 | U | 1667 | 253 | 1667 | 0 | 1/0/0/0 | 0.0002 | 98.904 | 99.578 | 5 | 1 | 4.161/4.165 | 7.660/11.809 | PASS |
| D8 | U | 1670 | 253 | 1670 | 0 | 1/0/0/0 | 0.0002 | 99.159 | 99.495 | 6 | 1 | 4.164/4.169 | 7.580/11.584 | PASS |
| D9 | U | 1640 | 253 | 1640 | 0 | 1/0/0/0 | 0.0001 | 96.721 | 98.447 | 18 | 1 | 4.171/4.247 | 7.646/11.817 | FAIL |

### Cadence and alignment

Every tick-one swap was short. In all nine P runs the next render was
unarmed with a long swap, then tick two had a long swap. Across P, 7,478
of 7,496 armed and 7,471 of 7,487 intervening swaps were long. All 46,218
U swaps were short. P and U kept their respective deltas throughout
warmup, measurement and any tail gaps.

All 20 A/C first decisions raised pending, including 11 without immediate
alternation. B/D left it clear. In U, all 24,694 recurring executed
decisions left it clear. In P, 3,317 of 3,321 raised it. C maintained
alternation even with recurring requests suppressed. The first request
is a plausible trigger, insufficient on its own to predict the outcome.
Pending observations cannot identify Qt's internal scheduling decision.

Each M run switched once during measurement. After B0 tick 1,294, C6 tick
1,467 and D2 tick 1,464 the remaining 184, 94 and 91 gaps respectively
had delta two. None reverted or recurred. Each first intervening render
recorded publication raising pending and swapped for 3.57, 3.31 and
2.90 ms respectively. All 369 intervening swaps were long. The last 369
armed swaps across these runs were long as well. D2 demonstrates that
late onset can occur without either alignment request. Investigate
publication and delivery order at these transitions separately.

All motion publication requests preceded delivery. Median times from
publication to delivery/sync were U 3.295/3.440, P 3.218/3.419 and M
3.285/3.438 ms. At every measured tick the requested generation was one
ahead of published and painted publication matched current publication.
U had two publication requests on each interval-ending frame, P zero
on those armed frames. Across intervening and armed frames, median
publication-to-sync times for within/over-two intervals were U 3.445/3.514,
P 3.426/3.414 and M 3.434/3.489 ms. Both setter and publication raised
pending on different U misses (160 and 217 respectively).

Every offset mismatch coincided with a retained revision lag. All lasted
one sync and recovered. No startup mismatches or unresolved cases.
B and D each retained the initial offset on all ten first ticks. C's
recurring mismatches occurred in the five P runs and after C6 switched.
D2 added 90 measurement mismatches. Suppression risks near-pixel errors
even though initial offsets alone were small.

| Policy | Absent/retained/painted | Stale / all syncs | Max logical/physical px | Recovery ms p50/p95/p99/max |
| --- | --- | --- | --- | --- |
| A | 94/1,204/17,758 | 0/19,056 | 0/0 | — |
| B | 95/1,210/17,744 | 10/19,049 | 0.000192/0.000240 | 4.098/4.287/4.287/4.287 |
| C | 91/5,459/13,585 | 4,254/19,135 | 0.775140/0.968925 | 4.166/4.520/5.906/8.678 |
| D | 92/1,300/17,707 | 100/19,099 | 0.712414/0.890518 | 4.149/4.888/8.283/8.396 |

### Presentation deadlines

All 40 timestamp grids were 1,000 ns. Sequence counts below separate
actual skipped refreshes from threshold sensitivity. Delta two skips
one refresh even when the interval falls just below 8,333,298 ns.

| Mode | Delta 1 within | Delta 2 within/over | Delta 2 signed range ns | Delta 3/4 over |
| --- | ---: | ---: | --- | ---: |
| U | 31,940 | 434/366 | −2,298…+2,702 | 11/0 |
| P | 0 | 2,812/2,364 | −7,298…+9,702 | 143/1 |
| M | 2,725 | 230/182 | −2,298…+2,702 | 17/0 |

Nearest-rank p50/p95/p99/max in ms, pooled by process cadence and
two-period outcome. Phase columns give medians in µs from the previous
swap through GUI wakeup, advancement, explicit update, update-to-sync
wait, synchronization and rendering.

| Mode | Outcome | Submission spacing | Latency | Swap/wake/advance/update/wait/sync/render |
| --- | --- | --- | --- | --- |
| U | Within | 4.170/4.888/8.234/12.855 | 7.606/8.008/11.522/12.388 | 211/183/6.5/0.7/3622/24/85 |
| U | Over | 4.263/4.673/6.693/7.145 | 11.698/12.080/15.879/16.297 | 218/249/6.6/0.7/3668/25/90 |
| P | Within | 8.347/9.071/12.655/17.158 | 11.670/12.060/12.278/14.336 | 3983/197/12.2/0.8/4014/10/90 |
| P | Over | 8.339/9.011/12.552/12.937 | 11.693/15.540/16.054/19.982 | 3970/198/12.3/0.8/4013/10/89 |
| M | Within | 4.183/8.259/8.608/12.702 | 7.609/11.533/11.884/15.381 | 221/201/6.6/0.7/3658/24/86 |
| M | Over | 8.320/10.320/12.706/12.909 | 11.646/15.691/16.014/16.075 | 3934/219/13.3/0.8/3990/14/93 |

All U processes cleared 1.1-period compliance, yet 18 failed two-period
compliance. No U measurement had stale alignment. Across U misses,
median latency from two presented frames before through two after was
7.585, 7.606, 11.698, 7.708 and 7.504 ms where available. Median
submission spacing before/at/after was 4.155/4.263/8.165 ms. The larger
spacing followed the miss, with a 7.316 ms median update-to-sync wait.
The latency jump warrants investigation even at uninterrupted cadence.
P misses had similar spacing to neighboring intervals (8.340/8.339/8.357
ms). Stale endpoints occurred on both within/over intervals in P
(1,589/1,374) and M (96/87). Neither stale alignment nor a single slow
GUI phase explains all misses. The offline reports preserve individual
phase distributions, revisions, offsets and neighboring frame serials.

## M5.7 first-motion and recurring alignment isolation — 2026-12-21

The owner approved [sections 1–4](m5.7.md). **M5.1 remains failed.**
At completion of sections 1–4 the native launch was still pending.

### Retained presentation evidence

All 30 measured processes used presentation timestamps on a 1,000 ns grid.
The ten uninterrupted M5.6 treatments had 11,432 one-step intervals, all
within two refresh periods. Each of the 276 two-step intervals skipped
one refresh. Their exact two-period limit was 8,333,298 ns.

| Signed difference from limit (ns) | −2,298 | −1,298 | −298 | +702 | +1,702 | +2,702 |
|---|---:|---:|---:|---:|---:|---:|
| Two-step intervals | 3 | 31 | 94 | 98 | 47 | 3 |

Thus 128 passed and 148 missed. A single timestamp increment separates
the two most common outcomes. Timestamp precision affects classification
near the limit, but cannot explain the skipped refresh itself or establish
the source of the observed jitter. Two three-step intervals exceeded the
limit by 4,166,702 ns. No process stalled over 100 ms.

In treatments the median submission interval was 4.170 ms for one step,
4.268 ms for passing two-step intervals and 4.235 ms for failing two-step
intervals. Median submission-to-presentation latency rose from 7.599 ms
to 11.635 and 11.727 ms respectively. The preceding latencies were
7.606, 7.577 and 7.628 ms. The presentation interval equals submission
spacing plus the change in latency. The extra period appears mainly in
that change. Median preceding swap times were 214, 218 and 212 µs,
wake times 233, 193 and 208 µs, and explicit update to sync waits
3.585, 3.720 and 3.635 ms. No single longer GUI phase distinguishes the
two-step failures. Investigate submission timing relative to presentation
and compositor scheduling alongside alignment correctness.

All 150 treatment misses and 11,560 passes at the two-period threshold
ended with a replacement publication, painted generation equal to published
generation behind the request, and zero offset mismatch. Publication
requests preceded delivery in both groups. Their median lead to sync
was 3.518 ms on misses and 3.460 ms on passes. Pending rose at publication
for 83 misses and 6,715 passes and at the setter for the remaining 67 and
4,845. These observations cannot identify Qt's internal scheduling decision.

### Per-process results

A denotes persistent alternation and U uninterrupted cadence across all
adjacent reader ticks. Numeric prefixes identify alignment-01 runs and
updates prefixes identify updates-01 runs. Miss counts and longest runs
use the two-period limit. The last columns give median milliseconds for
passing / missing intervals within each process.

| Process | Cadence | ≤1.1 (%) | ≤2 (%) | Misses | Longest | Submission spacing | Presentation latency |
|---|---|---:|---:|---:|---:|---:|---:|
| 0-control | U | 98.904 | 99.494 | 6 | 1 | 4.164 / 4.2 | 7.632 / 11.574 |
| 0-treatment | U | 97.346 | 98.801 | 14 | 1 | 4.177 / 4.214 | 7.618 / 11.847 |
| 1-control | U | 96.367 | 98.27 | 20 | 1 | 4.17 / 4.239 | 7.647 / 11.733 |
| 1-treatment | U | 99.497 | 99.749 | 3 | 1 | 4.161 / 4.353 | 7.574 / 11.688 |
| 2-control | A | 0.0 | 52.517 | 283 | 4 | 8.333 / 8.349 | 11.642 / 11.683 |
| 2-treatment | U | 96.988 | 98.365 | 19 | 1 | 4.177 / 4.312 | 7.575 / 11.655 |
| 3-control | U | 98.39 | 99.068 | 11 | 1 | 4.167 / 4.273 | 7.539 / 11.535 |
| 3-treatment | U | 97.521 | 98.974 | 12 | 1 | 4.164 / 4.188 | 7.584 / 11.755 |
| 4-control | A | 0.0 | 55.649 | 263 | 5 | 8.339 / 8.352 | 11.654 / 11.683 |
| 4-treatment | U | 97.609 | 98.463 | 18 | 1 | 4.169 / 4.222 | 7.634 / 11.623 |
| 5-control | A | 0.0 | 54.329 | 269 | 3 | 8.305 / 8.346 | 11.714 / 11.723 |
| 5-treatment | U | 98.733 | 99.409 | 7 | 1 | 4.167 / 4.318 | 7.596 / 11.729 |
| 6-control | A | 0.0 | 53.109 | 279 | 4 | 8.346 / 8.35 | 11.609 / 11.643 |
| 6-treatment | U | 98.131 | 98.811 | 14 | 1 | 4.169 / 4.189 | 7.611 / 11.87 |
| 7-control | A | 0.0 | 54.104 | 274 | 4 | 8.335 / 8.354 | 11.633 / 11.635 |
| 7-treatment | U | 97.258 | 98.458 | 18 | 1 | 4.175 / 4.222 | 7.585 / 11.642 |
| 8-control | U | 98.648 | 99.493 | 6 | 1 | 4.17 / 4.083 | 7.632 / 11.719 |
| 8-treatment | U | 96.727 | 98.536 | 17 | 1 | 4.177 / 4.285 | 7.608 / 11.643 |
| 9-control | A | 0.0 | 52.971 | 277 | 5 | 8.342 / 8.369 | 11.673 / 11.682 |
| 9-treatment | U | 96.37 | 97.58 | 28 | 1 | 4.18 / 4.194 | 7.632 / 11.794 |
| updates-0 | A | 0.0 | 52.292 | 281 | 5 | 8.346 / 8.365 | 11.64 / 11.66 |
| updates-1 | U | 99.581 | 99.832 | 2 | 1 | 4.159 / 3.676 | 7.634 / 11.543 |
| updates-2 | A | 0.0 | 53.782 | 275 | 4 | 8.341 / 8.359 | 11.591 / 11.603 |
| updates-3 | A | 0.0 | 52.951 | 279 | 5 | 8.323 / 8.353 | 11.655 / 11.689 |
| updates-4 | A | 0.0 | 54.882 | 268 | 3 | 8.344 / 8.352 | 11.703 / 11.685 |
| updates-5 | A | 0.0 | 54.806 | 268 | 3 | 8.341 / 8.35 | 11.664 / 11.658 |
| updates-6 | A | 0.0 | 55.369 | 266 | 3 | 8.335 / 8.355 | 11.652 / 11.637 |
| updates-7 | A | 0.0 | 54.286 | 272 | 4 | 8.351 / 8.312 | 11.66 / 11.68 |
| updates-8 | U | 97.519 | 99.145 | 10 | 1 | 4.181 / 4.151 | 7.607 / 11.64 |
| updates-9 | A | 0.0 | 52.721 | 278 | 4 | 8.342 / 8.352 | 11.71 / 11.74 |

### Isolated verification

Built one Qt 6.12.0 Release diagnostic executable under `build/m57`.
The first sandboxed Xvfb connection failed in `m57-smoke-01`.
All four fresh processes completed on private Xvfb displays outside
the sandbox in `build/m52/m57-smoke-02` using Vulkan A on the NVIDIA
GeForce RTX 4080 Laptop GPU. Each traversed 60 steps forward and 60 back,
recorded exactly one assignment per motion tick and matched every
authoritative measured row. No capture overflowed.

| Variant | Events | Syncs | Measured rows | Executed / suppressed in motion | Stale first / warmup / measurement / tail |
|---|---:|---:|---:|---:|---:|
| control | 5,715 | 452 | 157 | 197 / 0 | 0 / 0 / 0 / 0 |
| skipfirst | 5,795 | 451 | 163 | 202 / 1 | 1 / 0 / 0 / 0 |
| firstonly | 5,877 | 454 | 167 | 1 / 207 | 0 / 0 / 0 / 0 |
| suppress | 5,759 | 449 | 161 | 0 / 201 | 1 / 1 / 1 / 0 |

Each mismatch lasted one sync. Maximum physical displacement and recovery
time were 0.000139 px and 5.682 ms for skipfirst and 0.738 px and 6.608 ms
for suppress. Stale retained alignment can recur after startup in isolation.
Keep the production update. Native initial versus recurring causality
remains open.

All eight retained native sessions and the isolated phase capture replayed
unchanged. Two independent retained reports and two isolated reports
matched byte for byte in each pair (`build/m57/report-{1,2}.json` and
`phase-{1,2}.json`). Each render serial indexes the frame and corresponding
matrix observation where available. Deadline context uses reader serials
and a half-open render range. Durations include nearest-rank p50, p95,
p99 and maximum by cadence and threshold outcome. Alignment runs belong
to their starting phase. M5.5 lacked matrix observations.

Both ordinary viewers rebuilt and all 16 Qt 6.8.0 and 6.12.0 OpenGL and
Vulkan A–D combinations passed under Xvfb in `m57-compat-01`.
Qualification and shared desktop Python tests, Ruff lint and formatting,
`task check` (99 tests), documentation, storage and whitespace checks passed.

## M5.6 native pixel alignment experiment — 2026-12-21

**M5.1 remains failed.** Suppression eliminated intervening renders in this
sample. Only two treatments passed pacing and every treatment briefly
retained stale alignment. Keep the production update.

### Session and integrity

The owner approved [section 5](m5.6.md) separately. One alignment-01
session ran for 242.2 s at b1f6476 with the existing instrumented build,
without rebuild, interruption or retry. Qt 6.12.0 Release, Wayland Vulkan A,
NVIDIA GeForce RTX 4080 Laptop GPU, focused eDP-1 at 2560 × 1600, 125%,
240.001 Hz. Each fresh process used 100 KiB, 480 × 640, 720 logical px/s,
2 s warmup and 5 s measurement.

Both protocol traces associated correctly. Control ran first for trace,
treatment for warmup −2, control for −1, then treatment first for even
measurement pairs and control first for odd pairs. All 26 exits were clean.
Both replays validated identity, device, 60 forward and 60 reverse steps,
motion boundaries, bounded GUI and render events, generation and publication
IDs, matrix revisions and authoritative rows. All 25,276 measured frames
had presentation feedback, including 8,274 control and 11,720 treatment
frames in the twenty main runs. Zero missing, discarded, fallback, overflow
or stalls over 100 ms. The retained updates-01 replay passed. Two analyses
compared byte for byte equal. Captures remain in ignored `build/m52/alignment-01`
(55 MiB), reports in `build/m56` (226 MiB including the build).

### Cadence and pacing

B denotes updates-01, C contemporary control and T treatment. Each row is
an independent process. Eight baseline processes alternated and two passed.
Six controls alternated and three passed. Both historical patterns recur,
including the same startup transition. Ten runs per group cannot distinguish
a change in their frequency due to instrumentation from launch variability.
C1 also shows that uninterrupted reader cadence can miss the two-period limit.

No sync intervened between reverse completion and tick one. First is the
zero-based serial at tick one. The first ten serials are first + k × delta
for k = 0…9. Every gap kept that delta through the last tick. Delta two
means one extra render per gap. W/M/tail counts gaps by following submission.
Durations are nearest-rank p50/p95/p99/max in ms. Compliance uses unrounded
intervals against 95% within 1.1 periods and 99% within two, independently
with zero stalls above 100 ms. All treatments cleared the first threshold.
Only T1 and T5 cleared the second.

| Run | Ticks/renders | First/delta | W/M/tail | Submission ms | Presentation ms | Compliance % | Result |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 830/1913 | 253/2 | 239/590/0 | 8.353/10.000/12.683/12.861 | 8.333/8.335/12.501/12.502 | 0.00/52.29 | FAIL |
| B1 | 1675/1929 | 253/1 | 478/1195/1 | 4.159/4.499/5.254/8.277 | 4.167/4.168/4.169/8.334 | 99.58/99.83 | PASS |
| B2 | 836/1925 | 253/2 | 239/596/0 | 8.348/8.799/12.495/12.771 | 8.333/8.335/12.499/12.501 | 0.00/53.78 | FAIL |
| B3 | 834/1921 | 253/2 | 239/594/0 | 8.339/8.909/12.591/12.855 | 8.333/8.335/12.500/12.502 | 0.00/52.95 | FAIL |
| B4 | 835/1925 | 255/2 | 239/595/0 | 8.348/8.853/12.356/12.953 | 8.333/8.335/12.500/12.502 | 0.00/54.88 | FAIL |
| B5 | 834/1921 | 253/2 | 239/594/0 | 8.349/8.932/12.693/12.930 | 8.333/8.335/12.500/12.502 | 0.00/54.81 | FAIL |
| B6 | 838/1929 | 253/2 | 239/597/1 | 8.344/8.772/10.944/12.611 | 8.333/8.335/12.498/12.503 | 0.00/55.37 | FAIL |
| B7 | 837/1928 | 254/2 | 239/596/1 | 8.329/8.790/12.282/16.627 | 8.333/8.335/12.500/16.665 | 0.00/54.29 | FAIL |
| B8 | 1650/1904 | 253/1 | 478/1170/1 | 4.180/5.548/7.892/12.635 | 4.167/4.169/8.333/12.501 | 97.52/99.14 | PASS |
| B9 | 829/1911 | 253/2 | 239/589/0 | 8.345/9.787/12.609/13.002 | 8.333/8.336/12.501/12.502 | 0.00/52.72 | FAIL |
| C0 | 1667/1921 | 253/1 | 478/1187/1 | 4.164/4.556/6.611/8.396 | 4.167/4.168/8.333/8.334 | 98.90/99.49 | PASS |
| C1 | 1637/1891 | 253/1 | 478/1157/1 | 4.175/6.014/8.291/12.605 | 4.167/4.169/8.335/12.501 | 96.37/98.27 | FAIL |
| C2 | 838/1930 | 254/2 | 239/597/1 | 8.342/8.752/11.142/12.699 | 8.333/8.335/12.498/12.502 | 0.00/52.52 | FAIL |
| C3 | 1661/1915 | 253/1 | 478/1181/1 | 4.167/4.564/7.956/8.365 | 4.167/4.168/8.333/8.335 | 98.39/99.07 | PASS |
| C4 | 835/1923 | 253/2 | 239/594/1 | 8.345/8.905/12.464/13.040 | 8.333/8.335/12.501/12.502 | 0.00/55.65 | FAIL |
| C5 | 831/1915 | 253/2 | 239/590/1 | 8.321/9.778/12.674/13.268 | 8.333/8.335/12.501/12.502 | 0.00/54.33 | FAIL |
| C6 | 837/1927 | 253/2 | 239/596/1 | 8.348/8.904/12.256/12.994 | 8.333/8.335/12.499/12.502 | 0.00/53.11 | FAIL |
| C7 | 838/1929 | 253/2 | 239/598/0 | 8.347/8.738/9.809/12.633 | 8.333/8.335/8.336/12.500 | 0.00/54.10 | FAIL |
| C8 | 1664/1918 | 253/1 | 478/1184/1 | 4.170/4.599/8.030/8.653 | 4.167/4.168/8.333/8.335 | 98.65/99.49 | PASS |
| C9 | 830/1913 | 253/2 | 239/590/0 | 8.353/9.742/12.616/12.822 | 8.333/8.335/12.501/12.502 | 0.00/52.97 | FAIL |
| T0 | 1649/1903 | 253/1 | 478/1169/1 | 4.177/5.040/8.295/8.614 | 4.167/4.168/8.334/8.335 | 97.35/98.80 | FAIL |
| T1 | 1674/1928 | 253/1 | 478/1194/1 | 4.161/4.498/5.083/8.628 | 4.167/4.168/4.169/8.334 | 99.50/99.75 | PASS |
| T2 | 1643/1897 | 253/1 | 478/1163/1 | 4.182/5.919/8.308/12.621 | 4.167/4.169/8.334/12.500 | 96.99/98.36 | FAIL |
| T3 | 1651/1905 | 253/1 | 478/1171/1 | 4.164/4.781/8.253/8.878 | 4.167/4.169/8.334/8.335 | 97.52/98.97 | FAIL |
| T4 | 1652/1906 | 253/1 | 478/1172/1 | 4.170/4.684/8.218/8.472 | 4.167/4.169/8.334/8.335 | 97.61/98.46 | FAIL |
| T5 | 1665/1919 | 253/1 | 478/1185/1 | 4.168/4.533/8.113/8.499 | 4.167/4.168/8.333/8.335 | 98.73/99.41 | PASS |
| T6 | 1658/1912 | 253/1 | 478/1178/1 | 4.170/4.644/8.120/8.515 | 4.167/4.168/8.334/8.335 | 98.13/98.81 | FAIL |
| T7 | 1648/1904 | 255/1 | 478/1168/1 | 4.176/4.679/8.235/8.676 | 4.167/4.169/8.334/8.335 | 97.26/98.46 | FAIL |
| T8 | 1642/1896 | 253/1 | 478/1162/1 | 4.178/5.766/8.234/8.781 | 4.167/4.169/8.334/8.335 | 96.73/98.54 | FAIL |
| T9 | 1638/1892 | 253/1 | 478/1158/1 | 4.181/5.978/8.390/8.884 | 4.167/4.169/8.335/8.336 | 96.37/97.58 | FAIL |

### Motion timing

Every first swap was short. Ticks 2–10 were all long for delta two and
all short for delta one. S/L counts short/long swaps across motion, with
short strictly below half a refresh (nominal 240 Hz without feedback).
Extra means between armed ticks. Tick 1 shows motion to sync start and
swap duration. GUI phases and submission intervals use adjacent measured
armed frames. Update→sync starts at completion of the explicit request.

| Run | Tick 1 sync/swap ms | Armed S/L | Extra S/L | Armed swap ms | Extra swap ms | GUI update→sync ms |
| --- | --- | --- | --- | --- | --- | --- |
| B0 | 4.183/0.049 | 3/827 | 3/826 | 3.970/4.340/6.009/8.386 | 3.937/4.396/7.869/8.429 | 4.013/4.653/8.069/8.479 |
| B1 | 4.074/0.051 | 1675/0 | 0/0 | 0.204/0.283/0.324/0.413 | – | 3.599/4.088/4.713/7.774 |
| B2 | 4.185/0.042 | 2/834 | 1/834 | 3.961/4.313/5.201/8.149 | 3.947/4.294/5.204/8.291 | 4.006/4.361/6.037/8.282 |
| B3 | 3.960/0.053 | 1/833 | 1/832 | 3.969/4.295/5.748/8.047 | 3.927/4.268/5.670/8.230 | 3.999/4.401/8.027/8.282 |
| B4 | 4.219/0.054 | 2/833 | 2/832 | 3.969/4.352/5.634/8.378 | 3.935/4.303/5.821/8.278 | 4.006/4.399/6.124/8.379 |
| B5 | 4.158/0.045 | 4/830 | 1/832 | 3.969/4.325/5.580/8.340 | 3.941/4.324/5.551/8.282 | 4.028/4.416/6.076/8.266 |
| B6 | 4.360/0.068 | 1/837 | 2/835 | 3.964/4.261/5.224/8.159 | 3.935/4.257/4.412/7.944 | 4.018/4.351/4.528/8.064 |
| B7 | 4.153/0.123 | 1/836 | 0/836 | 3.964/4.306/4.435/7.991 | 3.933/4.261/5.245/11.796 | 4.013/4.361/5.862/11.831 |
| B8 | 4.279/0.040 | 1650/0 | 0/0 | 0.207/0.294/0.340/0.518 | – | 3.664/4.821/7.321/11.728 |
| B9 | 4.074/0.084 | 1/828 | 0/828 | 3.969/4.393/7.683/8.390 | 3.923/4.334/8.011/8.423 | 4.008/4.543/8.145/8.498 |
| C0 | 4.206/0.047 | 1667/0 | 0/0 | 0.206/0.296/0.344/0.461 | – | 3.562/4.117/5.951/7.980 |
| C1 | 4.085/0.155 | 1637/0 | 0/0 | 0.206/0.293/0.339/0.505 | – | 3.705/5.231/7.735/12.160 |
| C2 | 4.221/0.060 | 2/836 | 1/836 | 3.959/4.281/4.432/8.063 | 3.945/4.264/4.694/8.382 | 4.015/4.368/5.648/8.518 |
| C3 | 3.964/0.046 | 1661/0 | 0/0 | 0.201/0.294/0.349/0.972 | – | 3.577/4.165/7.121/8.038 |
| C4 | 3.898/0.074 | 2/833 | 2/832 | 3.959/4.350/5.616/8.244 | 3.950/4.323/5.669/8.221 | 4.031/4.435/7.950/8.338 |
| C5 | 4.341/0.110 | 2/829 | 1/829 | 3.952/4.379/6.046/8.258 | 3.964/4.350/7.754/8.701 | 4.022/4.453/8.234/8.804 |
| C6 | 4.080/0.044 | 1/836 | 0/836 | 3.959/4.377/4.860/8.114 | 3.927/4.307/4.804/8.060 | 4.002/4.416/5.444/8.172 |
| C7 | 4.203/0.086 | 1/837 | 0/837 | 3.972/4.313/4.604/6.217 | 3.939/4.256/4.594/8.109 | 4.013/4.351/5.235/8.149 |
| C8 | 4.025/0.085 | 1664/0 | 0/0 | 0.199/0.284/0.345/0.471 | – | 3.711/4.208/6.758/8.385 |
| C9 | 4.082/0.064 | 2/828 | 1/828 | 3.982/4.388/5.835/8.292 | 3.933/4.309/6.680/8.469 | 4.023/4.468/7.984/8.574 |
| T0 | 5.464/0.041 | 1649/0 | 0/0 | 0.207/0.289/0.339/0.523 | – | 3.651/4.408/7.718/8.329 |
| T1 | 3.981/0.076 | 1674/0 | 0/0 | 0.203/0.295/0.360/0.499 | – | 3.589/4.114/4.476/8.221 |
| T2 | 4.516/0.067 | 1643/0 | 0/0 | 0.207/0.301/0.369/0.487 | – | 3.574/4.982/7.624/12.085 |
| T3 | 4.380/0.080 | 1651/0 | 0/0 | 0.216/0.299/0.350/0.453 | – | 3.542/4.198/7.700/8.284 |
| T4 | 3.971/0.043 | 1652/0 | 0/0 | 0.211/0.296/0.347/0.591 | – | 3.556/4.233/7.456/8.182 |
| T5 | 4.347/0.035 | 1665/0 | 0/0 | 0.214/0.292/0.350/0.539 | – | 3.527/4.091/7.046/8.105 |
| T6 | 4.476/0.066 | 1658/0 | 0/0 | 0.204/0.285/0.329/0.424 | – | 3.651/4.253/7.489/8.114 |
| T7 | 4.024/0.043 | 1648/0 | 0/0 | 0.213/0.295/0.348/0.885 | – | 3.572/4.184/7.691/8.238 |
| T8 | 4.410/0.050 | 1642/0 | 0/0 | 0.214/0.306/0.370/0.436 | – | 3.579/4.824/7.531/8.409 |
| T9 | 4.143/0.056 | 1638/0 | 0/0 | 0.203/0.295/0.357/0.456 | – | 3.637/5.325/7.895/8.437 |

Sync and render durations cover motion in ms. Wake ends at GUI return,
advance ends at request and update measures the request itself.

| Run | Armed sync | Armed render | Extra sync | Extra render | Wake | Return→advance | Advance | Update |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 0.023/0.037/0.046/0.153 | 0.091/0.138/0.165/0.230 | 0.025/0.051/0.069/0.090 | 0.091/0.131/0.156/0.236 | 0.204/0.334/0.393/0.888 | 0.002/0.003/0.004/0.012 | 0.012/0.018/0.026/0.036 | 0.001/0.001/0.001/0.003 |
| B1 | 0.023/0.041/0.059/0.092 | 0.085/0.123/0.143/0.230 | – | – | 0.201/1.007/1.787/2.759 | 0.002/0.002/0.003/0.019 | 0.006/0.014/0.019/0.038 | 0.001/0.001/0.001/0.018 |
| B2 | 0.023/0.037/0.054/0.183 | 0.092/0.136/0.174/0.257 | 0.025/0.049/0.070/0.135 | 0.091/0.130/0.157/0.297 | 0.203/0.323/0.371/0.457 | 0.002/0.003/0.003/0.008 | 0.011/0.017/0.023/0.037 | 0.001/0.001/0.001/0.015 |
| B3 | 0.024/0.038/0.051/0.099 | 0.094/0.138/0.167/0.288 | 0.026/0.053/0.074/0.180 | 0.094/0.142/0.168/0.245 | 0.193/0.320/0.352/0.446 | 0.002/0.003/0.003/0.006 | 0.012/0.017/0.025/0.120 | 0.001/0.001/0.001/0.004 |
| B4 | 0.021/0.038/0.048/0.072 | 0.088/0.140/0.177/0.398 | 0.024/0.052/0.077/0.142 | 0.088/0.141/0.164/0.294 | 0.208/0.340/0.400/0.669 | 0.002/0.003/0.004/0.016 | 0.012/0.018/0.029/0.040 | 0.001/0.001/0.001/0.012 |
| B5 | 0.023/0.037/0.047/0.063 | 0.090/0.134/0.155/0.298 | 0.024/0.049/0.069/0.296 | 0.090/0.133/0.159/0.236 | 0.188/0.311/0.415/0.452 | 0.002/0.003/0.004/0.012 | 0.011/0.017/0.023/0.042 | 0.001/0.001/0.002/0.010 |
| B6 | 0.023/0.036/0.048/0.073 | 0.092/0.138/0.162/0.250 | 0.025/0.047/0.064/0.136 | 0.091/0.135/0.168/0.211 | 0.189/0.299/0.356/0.575 | 0.002/0.003/0.003/0.012 | 0.012/0.017/0.023/0.035 | 0.001/0.001/0.001/0.007 |
| B7 | 0.023/0.037/0.045/0.113 | 0.091/0.137/0.172/0.264 | 0.025/0.048/0.068/0.086 | 0.090/0.130/0.154/0.181 | 0.180/0.316/0.369/0.463 | 0.002/0.003/0.003/0.010 | 0.011/0.016/0.020/0.035 | 0.001/0.001/0.001/0.003 |
| B8 | 0.023/0.043/0.063/0.103 | 0.083/0.125/0.147/0.232 | – | – | 0.110/0.968/1.823/2.589 | 0.002/0.002/0.003/0.051 | 0.006/0.015/0.021/0.042 | 0.001/0.001/0.001/0.009 |
| B9 | 0.023/0.036/0.044/0.098 | 0.092/0.137/0.157/0.237 | 0.026/0.053/0.071/0.108 | 0.093/0.135/0.156/0.190 | 0.217/0.325/0.391/0.706 | 0.002/0.003/0.004/0.027 | 0.012/0.018/0.025/0.035 | 0.001/0.001/0.001/0.001 |
| C0 | 0.023/0.042/0.060/0.159 | 0.084/0.128/0.148/0.278 | – | – | 0.251/1.188/1.717/2.557 | 0.001/0.002/0.003/0.013 | 0.006/0.014/0.019/0.111 | 0.001/0.001/0.001/0.012 |
| C1 | 0.023/0.042/0.058/0.143 | 0.085/0.127/0.151/0.241 | – | – | 0.040/1.036/1.899/3.007 | 0.002/0.003/0.004/0.024 | 0.007/0.016/0.019/0.030 | 0.001/0.001/0.001/0.012 |
| C2 | 0.023/0.038/0.066/0.171 | 0.091/0.135/0.161/0.320 | 0.025/0.052/0.071/0.139 | 0.092/0.134/0.159/0.259 | 0.191/0.316/0.371/0.448 | 0.002/0.003/0.003/0.020 | 0.013/0.019/0.024/0.043 | 0.001/0.001/0.002/0.007 |
| C3 | 0.023/0.043/0.063/0.099 | 0.082/0.124/0.147/0.204 | – | – | 0.216/1.012/1.814/2.683 | 0.002/0.002/0.003/0.028 | 0.007/0.016/0.020/0.068 | 0.001/0.001/0.001/0.008 |
| C4 | 0.023/0.037/0.050/0.125 | 0.092/0.132/0.155/0.286 | 0.024/0.050/0.065/0.103 | 0.090/0.130/0.159/0.308 | 0.185/0.298/0.380/0.469 | 0.002/0.003/0.004/0.019 | 0.012/0.019/0.023/0.031 | 0.001/0.001/0.001/0.010 |
| C5 | 0.022/0.040/0.052/0.107 | 0.090/0.142/0.173/0.273 | 0.023/0.051/0.064/0.116 | 0.086/0.136/0.180/0.293 | 0.196/0.320/0.370/0.439 | 0.002/0.003/0.003/0.036 | 0.012/0.018/0.026/0.045 | 0.001/0.001/0.001/0.003 |
| C6 | 0.023/0.040/0.060/0.133 | 0.092/0.138/0.174/0.306 | 0.025/0.053/0.078/0.130 | 0.091/0.133/0.156/0.272 | 0.202/0.325/0.401/0.500 | 0.002/0.003/0.004/0.010 | 0.012/0.019/0.025/0.062 | 0.001/0.001/0.001/0.011 |
| C7 | 0.023/0.038/0.052/0.086 | 0.091/0.131/0.157/0.183 | 0.025/0.051/0.065/0.201 | 0.092/0.137/0.170/0.240 | 0.200/0.315/0.377/0.431 | 0.002/0.003/0.004/0.018 | 0.012/0.019/0.025/0.044 | 0.001/0.001/0.001/0.016 |
| C8 | 0.022/0.042/0.063/0.130 | 0.081/0.119/0.144/0.236 | – | – | 0.024/0.681/1.448/1.947 | 0.001/0.002/0.003/0.008 | 0.006/0.015/0.020/0.030 | 0.001/0.001/0.001/0.007 |
| C9 | 0.023/0.036/0.047/0.139 | 0.090/0.133/0.157/0.170 | 0.025/0.049/0.065/0.082 | 0.091/0.133/0.154/0.232 | 0.190/0.322/0.396/1.083 | 0.002/0.003/0.004/0.021 | 0.012/0.018/0.024/0.038 | 0.001/0.001/0.001/0.021 |
| T0 | 0.022/0.042/0.068/0.153 | 0.084/0.125/0.153/0.208 | – | – | 0.095/0.859/1.684/2.815 | 0.002/0.002/0.003/0.017 | 0.007/0.016/0.021/0.059 | 0.001/0.001/0.001/0.009 |
| T1 | 0.023/0.045/0.064/0.114 | 0.082/0.131/0.155/0.254 | – | – | 0.200/1.031/1.839/2.818 | 0.001/0.002/0.003/0.126 | 0.006/0.016/0.020/0.035 | 0.001/0.001/0.001/0.007 |
| T2 | 0.023/0.045/0.066/0.110 | 0.084/0.127/0.153/0.311 | – | – | 0.258/1.064/1.898/3.014 | 0.001/0.002/0.003/0.015 | 0.006/0.016/0.022/0.060 | 0.001/0.001/0.001/0.002 |
| T3 | 0.024/0.045/0.065/0.127 | 0.088/0.130/0.153/0.348 | – | – | 0.279/1.032/1.884/4.149 | 0.001/0.002/0.003/0.014 | 0.006/0.015/0.018/0.029 | 0.001/0.001/0.001/0.007 |
| T4 | 0.023/0.042/0.062/0.113 | 0.086/0.126/0.154/0.266 | – | – | 0.272/1.040/1.722/2.388 | 0.001/0.002/0.003/0.012 | 0.006/0.015/0.018/0.087 | 0.001/0.001/0.001/0.018 |
| T5 | 0.024/0.043/0.064/0.125 | 0.087/0.124/0.143/0.244 | – | – | 0.285/1.163/1.731/3.000 | 0.001/0.002/0.003/0.007 | 0.006/0.015/0.020/0.103 | 0.001/0.001/0.001/0.005 |
| T6 | 0.023/0.043/0.067/0.138 | 0.083/0.125/0.144/0.248 | – | – | 0.124/1.000/1.651/4.066 | 0.001/0.002/0.003/0.017 | 0.007/0.015/0.021/0.031 | 0.001/0.001/0.001/0.007 |
| T7 | 0.024/0.043/0.066/0.191 | 0.088/0.128/0.153/0.271 | – | – | 0.252/1.099/1.805/2.075 | 0.001/0.002/0.003/0.008 | 0.006/0.015/0.020/0.065 | 0.001/0.001/0.001/0.007 |
| T8 | 0.024/0.044/0.063/0.115 | 0.087/0.129/0.154/0.306 | – | – | 0.269/1.129/1.714/2.156 | 0.001/0.002/0.003/0.042 | 0.006/0.015/0.019/0.034 | 0.001/0.001/0.001/0.007 |
| T9 | 0.023/0.042/0.060/0.093 | 0.083/0.121/0.154/0.256 | – | – | 0.158/0.995/1.674/2.100 | 0.001/0.002/0.003/0.020 | 0.006/0.015/0.022/0.103 | 0.001/0.001/0.001/0.027 |

### Requests and content

Each C and T tick assigned one revision. C executed every alignment call
(5,007 clear→pending and 6,631 clear→clear across measurements including
their warmup and tail). T suppressed all 16,520, exclusively during motion,
all clear→clear. ↑ counts clear→pending transitions among requests from
motion start in armed and intervening candidate windows, deduplicated by
timestamp. Pub gives publication calls and transitions. Extras A/P/none
counts windows with alignment or publication raising pending or no surface
candidate. Windows can overlap. Lag counts requested generations ahead
of composed content and repeat counts unchanged painted publication IDs.
Last gives requested/published/composed generations and published/painted
IDs at the last armed sync.

| Run | Align ↑ | Pub calls/↑ | Extras A/P/none | Armed lag/repeat | Extra lag/repeat | Last R/P/C | Last pub/paint |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 829 | 1658/1 | 828/1/0 | 830/829 | 1/1 | 954/953/953 | 1914/1914 |
| B1 | 1 | 3348/860 | 0/0/0 | 1675/1 | 0/0 | 1799/1798/1798 | 3604/3604 |
| B2 | 835 | 1670/1 | 834/1/0 | 836/835 | 1/1 | 960/959/959 | 1926/1926 |
| B3 | 833 | 1666/1 | 832/1/0 | 834/833 | 1/1 | 958/957/957 | 1922/1922 |
| B4 | 834 | 1668/2 | 833/1/0 | 835/834 | 1/1 | 959/958/958 | 1924/1924 |
| B5 | 833 | 1666/1 | 832/1/0 | 834/833 | 1/1 | 958/957/957 | 1922/1922 |
| B6 | 837 | 1674/2 | 836/1/0 | 838/837 | 1/1 | 962/961/961 | 1930/1930 |
| B7 | 836 | 1672/2 | 835/1/0 | 837/836 | 1/1 | 961/960/960 | 1928/1928 |
| B8 | 1 | 3298/813 | 0/0/0 | 1650/1 | 0/0 | 1774/1773/1773 | 3554/3554 |
| B9 | 828 | 1656/2 | 827/1/0 | 829/828 | 1/1 | 953/952/952 | 1912/1912 |
| C0 | 1 | 3332/913 | 0/0/0 | 1667/1 | 0/0 | 1791/1790/1790 | 3588/3588 |
| C1 | 1 | 3272/728 | 0/0/0 | 1637/1 | 0/0 | 1761/1760/1760 | 3528/3528 |
| C2 | 837 | 1674/2 | 836/1/0 | 838/837 | 1/1 | 962/961/961 | 1930/1930 |
| C3 | 1 | 3320/808 | 0/0/0 | 1661/1 | 0/0 | 1785/1784/1784 | 3576/3576 |
| C4 | 834 | 1668/2 | 833/1/0 | 835/834 | 1/1 | 959/958/958 | 1924/1924 |
| C5 | 830 | 1660/2 | 829/1/0 | 831/830 | 1/1 | 955/954/954 | 1916/1916 |
| C6 | 836 | 1672/1 | 835/1/0 | 837/836 | 1/1 | 961/960/960 | 1928/1928 |
| C7 | 837 | 1674/2 | 836/1/0 | 838/837 | 1/1 | 962/961/961 | 1930/1930 |
| C8 | 1 | 3326/558 | 0/0/0 | 1664/1 | 0/0 | 1788/1787/1787 | 3582/3582 |
| C9 | 829 | 1658/2 | 828/1/0 | 830/829 | 1/1 | 954/953/953 | 1914/1914 |
| T0 | 0 | 3296/739 | 0/0/0 | 1649/1 | 0/0 | 1773/1772/1772 | 3552/3552 |
| T1 | 0 | 3346/853 | 0/0/0 | 1674/1 | 0/0 | 1798/1797/1797 | 3602/3602 |
| T2 | 0 | 3284/821 | 0/0/0 | 1643/1 | 0/0 | 1767/1766/1766 | 3540/3540 |
| T3 | 0 | 3300/969 | 0/0/0 | 1651/1 | 0/0 | 1775/1774/1774 | 3556/3556 |
| T4 | 0 | 3302/1044 | 0/0/0 | 1652/1 | 0/0 | 1776/1775/1775 | 3558/3558 |
| T5 | 0 | 3328/952 | 0/0/0 | 1665/1 | 0/0 | 1789/1788/1788 | 3584/3584 |
| T6 | 0 | 3314/881 | 0/0/0 | 1658/1 | 0/0 | 1782/1781/1781 | 3570/3570 |
| T7 | 0 | 3294/850 | 0/0/0 | 1648/1 | 0/0 | 1772/1771/1771 | 3550/3550 |
| T8 | 0 | 3282/1007 | 0/0/0 | 1642/1 | 0/0 | 1766/1765/1765 | 3538/3538 |
| T9 | 0 | 3274/835 | 0/0/0 | 1638/1 | 0/0 | 1762/1761/1761 | 3530/3530 |

Of 5,003 intervening control renders, 4,997 had an alignment transition
and six a publication transition. Each alternating control had one extra
with repeated content. Publication still raised pending under suppression
without restoring alternation. No extra lacked a surface candidate.
The experiment implicates alignment invalidation in entering or sustaining
the slower cadence. It cannot separate those two effects because suppression
began before tick one. Pending flags cannot identify Qt's internal decision.

### Alignment by synchronization

A/R/P counts absent, retained and newly painted nodes by sync start before
motion, during warmup, measurement and tail. Trace and negative indices
include preflight and warmup launches. The two detailed reports index each
requested and applied revision and offset by render serial under
`runs → alignment → sync`. Absent nodes have no applied revision.

| Run | Events | Pre-motion A/R/P | W A/R/P | M A/R/P | Tail A/R/P | Stale % of W | Logical/physical px | Recovery ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ctrace | 20662 | 9/120/124 | 0/1/479 | 0/0/1200 | 0/0/2 | 0.000 | 0/0 | – |
| C-2 | 20640 | 9/120/124 | 0/1/479 | 0/0/1198 | 0/0/2 | 0.000 | 0/0 | – |
| C-1 | 20486 | 10/119/124 | 0/1/479 | 0/0/1184 | 0/0/2 | 0.000 | 0/0 | – |
| C0 | 32170 | 9/120/124 | 0/0/479 | 0/0/1187 | 0/0/2 | 0.000 | 0/0 | – |
| C1 | 31630 | 9/120/124 | 0/0/479 | 0/0/1157 | 0/0/2 | 0.000 | 0/0 | – |
| C2 | 20600 | 9/120/125 | 0/1/479 | 0/0/1194 | 0/0/2 | 0.000 | 0/0 | – |
| C3 | 32062 | 9/120/124 | 0/0/479 | 0/0/1181 | 0/0/2 | 0.000 | 0/0 | – |
| C4 | 20530 | 9/120/124 | 0/1/479 | 0/0/1188 | 0/0/2 | 0.000 | 0/0 | – |
| C5 | 20442 | 9/120/124 | 0/1/479 | 0/0/1180 | 0/0/2 | 0.000 | 0/0 | – |
| C6 | 20574 | 9/120/124 | 0/1/479 | 0/0/1192 | 0/0/2 | 0.000 | 0/0 | – |
| C7 | 20596 | 9/120/124 | 0/1/479 | 0/0/1195 | 0/0/1 | 0.000 | 0/0 | – |
| C8 | 32116 | 9/120/124 | 0/0/479 | 0/0/1184 | 0/0/2 | 0.000 | 0/0 | – |
| C9 | 20420 | 9/120/124 | 0/1/479 | 0/0/1179 | 0/0/1 | 0.000 | 0/0 | – |
| Ttrace | 31846 | 9/120/124 | 0/1/478 | 0/0/1169 | 0/0/2 | 0.209 | 0.0003067/0.0003834 | 4.0740 |
| T-2 | 31720 | 10/120/123 | 0/1/478 | 0/0/1162 | 0/0/2 | 0.209 | 0.0005558/0.0006948 | 4.1082 |
| T-1 | 31688 | 9/120/125 | 0/1/478 | 0/0/1160 | 0/0/2 | 0.209 | 0.0005004/0.0006255 | 4.0879 |
| T0 | 31846 | 9/120/124 | 0/1/478 | 0/0/1169 | 0/0/2 | 0.209 | 0.0005486/0.0006858 | 2.8433 |
| T1 | 32296 | 10/120/123 | 0/1/478 | 0/0/1194 | 0/0/2 | 0.209 | 0.0003982/0.0004977 | 4.2823 |
| T2 | 31738 | 9/120/124 | 0/1/478 | 0/0/1163 | 0/0/2 | 0.209 | 0.0004190/0.0005238 | 3.7905 |
| T3 | 31882 | 9/120/124 | 0/1/478 | 0/0/1171 | 0/0/2 | 0.209 | 0.0003089/0.0003861 | 3.9973 |
| T4 | 31900 | 9/120/124 | 0/1/478 | 0/0/1172 | 0/0/2 | 0.209 | 0.0004910/0.0006138 | 4.2704 |
| T5 | 32134 | 9/120/124 | 0/1/478 | 0/0/1185 | 0/0/2 | 0.209 | 0.0003182/0.0003978 | 3.9238 |
| T6 | 32008 | 9/120/124 | 0/1/478 | 0/0/1178 | 0/0/2 | 0.209 | 0.0004507/0.0005634 | 3.8537 |
| T7 | 31836 | 10/120/125 | 0/1/478 | 0/0/1168 | 0/0/2 | 0.209 | 0.0004118/0.0005148 | 4.2505 |
| T8 | 31720 | 9/120/124 | 0/1/478 | 0/0/1162 | 0/0/2 | 0.209 | 0.0002203/0.0002754 | 4.5217 |
| T9 | 31648 | 9/119/125 | 0/1/478 | 0/0/1158 | 0/0/2 | 0.209 | 0.0003125/0.0003906 | 4.4805 |

Every present revision matched except at tick one of each T process
(one stale sync per warmup, rate over all warmup syncs above). All other
phases and controls had zero mismatches. Each exception retained revision
0 against request 1 on an armed frame with the previous publication still
painted and the requested generation ahead. Tick two painted newer content
and restored alignment. No streak exceeded one sync or remained unresolved.
Each individual recovery is its own p50/p95/p99/max. Across ten measured
launches recovery was 3.9973/4.5217/4.5217/4.5217 ms, with maxima of
0.0005486 logical and 0.0006858 physical px. Including preflight and warmups
the maxima were 0.0005558 and 0.0006948 px. These tiny native errors do
not establish visible jitter. The isolated test below found larger errors.

### Recommendation and checks

Investigate applying the alignment matrix to retained content during the
already requested sync. Separately isolate first-tick invalidation from
recurring updates and examine the two-period misses even at delta one.
Any corrective experiment and fresh qualification require separate approval.

Passed 42 qualification and five shared desktop tests, Ruff lint and format,
`task check` (99 tests), documentation links, storage policy and whitespace.
No production changes or new qualification.

## M5.6 pixel alignment scheduling isolation — 2026-12-21

The owner approved [sections 1–4](m5.6.md). **M5.1 remains failed.**
The isolated treatment showed stale retained alignment. Native results are recorded above. No production call was changed.

### Isolated verification

Built one Qt 6.12.0 Release executable and instrumented copy in
`build/m56`. The sandbox blocked the initial X server connection. Private
Xvfb displays outside the sandbox supported both variants on Vulkan A
with the RTX 4080 Laptop GPU. The following results come from
`build/m52/m56-smoke-01`.

| Observation | Control | Treatment |
|---|---:|---:|
| GUI events | 5,863 | 5,637 |
| Calculations and completed synchronizations | 454 | 450 |
| Absent / painted / retained | 4 / 330 / 120 | 4 / 313 / 133 |
| Motion ticks and assignments | 207 | 192 |
| Alignment requests executed / suppressed | 207 / 0 | 0 / 192 |
| Matched authoritative measurement rows | 165 | 160 |
| Mismatched offsets | 0 | 13 |

Both fresh processes completed 60 forward and 60 reverse steps before
the motion switch. Event order, publication and generation IDs, matrix
revisions and measured timestamps reconciled without overflow. Treatment
mismatches each lasted one synchronization. Maximum displacement was
0.7021 logical and physical pixels at DPR 1. Recovery p50 was 6.259 ms.
P95, p99 and maximum were 6.907 ms. These isolated observations establish
a correctness risk and cannot establish native pacing or causality.

### Checks and readiness

- Replayed the smoke report and produced two byte-identical offline analyses.
  All seven retained native reports replayed unchanged, including pilot,
  confirmations A–C, paired, startup and updates. The comparison code read
  all ten updates-01 measurements. Eight had 589–597 intervening renders
  in measurement gaps and two had none.
- Built ordinary Release viewers against both M5.1 copies in separate
  Qt 6.8.0 and 6.12.0 compatibility directories. All 16 OpenGL/Vulkan
  A–D Xvfb attempts passed and replayed with the existing viewers
  (`m56-compat-01`) and the rebuilt viewers (`m56-compat-02`).
- Passed 42 qualification and five shared desktop tests, Ruff lint and
  format checks, `task check` (99 tests), documentation links, storage
  policy and `git diff --check`.
- Raw evidence remains under ignored build storage. The subsequent session used the
  separately approved [native commands](m5.6.md).

## M5.5 native update scheduling — 2026-12-21

**M5.1 remains failed.** Only A1 and A8 passed. Pixel alignment is the
strongest candidate for scheduling the recurring extra render. Layout
publication supplied the newer content. The probes distinguish those
observations but cannot prove which request Qt acted on.

### Session and integrity

The owner separately approved [section 5](m5.5.md). The single updates-01
session completed in about 121 seconds at 2205755 with all 13 fresh processes
clean (protocol trace, two warmups, ten measurements). No interruption or
retry. Used the existing Qt 6.12.0 Release copy, Wayland Vulkan A on the
RTX 4080 Laptop GPU, focused Hyprland eDP-1 at 2560 × 1600, 125%, 240.001 Hz.
Each process used 100 KiB, 480 × 640, 720 logical px/s, 2 s warmup and 5 s
measurement.

Both replays validated the saved report and protocol association. Two joint
startup-01/updates-01 analyses were byte-identical. Startup and update
validation checked clock alignment, event order, bounds and generation
correlation against authoritative rows. All 7,116 measured frames had
feedback, none missing, discarded or using fallback. Measured processes
peaked at 28,708/131,072 GUI events and 1,929/8,192 render rows. Raw data
stays under ignored `build/m52/updates-01`. Comparison, phase and frame
reports stay under `build/m55/`.

Local checks passed on 2026-12-21. The qualification suite ran 36 tests
and shared desktop ran five. Ruff lint and format checks passed for both
directories, along with `task check` (99 tests), documentation links,
storage policy and `git diff --check`.

### Cadence and pacing

No sync began between reverse completion and tick one. The serial range
covers reverse traversal through tick ten. Each process kept one delta
from its first pair through its last. W/M/T counts pairs by following
submission in warmup, measurement and tail. Compliance gives percentages
within 1.1 and two periods (minimum 95% and 99%). All had zero stalls
over 100 ms. All delta-two runs missed both limits.

Durations throughout are nearest-rank p50/p95/p99/max in ms. Submission
intervals and GUI phases use adjacent measured armed frames.

| Run | Renders | Ticks | Serials | Delta | W/M/T | Submission interval | Compliance % |
|---|---:|---:|---|---:|---|---|---|
| A0 | 1913 | 830 | 133–271 | 2 | 239/590/0 | 8.3528/10.0004/12.6830/12.8613 | 0.00/52.29 |
| A1 | 1929 | 1675 | 133–262 | 1 | 478/1195/1 | 4.1594/4.4987/5.2537/8.2767 | 99.58/99.83 |
| A2 | 1925 | 836 | 133–271 | 2 | 239/596/0 | 8.3483/8.7994/12.4945/12.7709 | 0.00/53.78 |
| A3 | 1921 | 834 | 133–271 | 2 | 239/594/0 | 8.3388/8.9094/12.5914/12.8554 | 0.00/52.95 |
| A4 | 1925 | 835 | 135–273 | 2 | 239/595/0 | 8.3476/8.8534/12.3557/12.9534 | 0.00/54.88 |
| A5 | 1921 | 834 | 133–271 | 2 | 239/594/0 | 8.3486/8.9320/12.6930/12.9299 | 0.00/54.81 |
| A6 | 1929 | 838 | 133–271 | 2 | 239/597/1 | 8.3445/8.7721/10.9440/12.6108 | 0.00/55.37 |
| A7 | 1928 | 837 | 133–272 | 2 | 239/596/1 | 8.3285/8.7896/12.2822/16.6270 | 0.00/54.29 |
| A8 | 1904 | 1650 | 133–262 | 1 | 478/1170/1 | 4.1805/5.5482/7.8920/12.6346 | 97.52/99.14 |
| A9 | 1911 | 829 | 133–271 | 2 | 239/589/0 | 8.3454/9.7871/12.6092/13.0021 | 0.00/52.72 |

M5.4 had three consecutive processes at 4.165–4.182 ms and seven alternating
at 8.335–8.357 ms. Here two were consecutive at 4.159–4.181 ms and eight
alternated at 8.329–8.353 ms. Both sessions had two passes. M5.4's third
fast process missed the two-period limit. The sample cannot resolve a change
in pattern frequency. Neither pattern appears materially displaced. Measured
median swap times stayed within the respective M5.4 ranges of 0.202–0.219
and 3.959–3.995 ms to within 0.002 ms. Median explicit call time increased
from 0.55–0.67 µs to 0.68–0.80 µs across groups. This is consistent with
small probe overhead, far below the extra refresh period. Separate launches
cannot establish the exact overhead.

### Request order and composition

Across all 6,665 intervening renders, alignment ran during the preceding
armed delivery before armed sync. That sync painted the latest publication,
one generation behind the request, as did every armed sync in both groups.
Every intervening sync began before GUI return, the next advance and the
explicit update. Its swap completed after that update returned. The next
viewer calls were too late to start the extra sync.

- After tick one in each slow process, alignment raised pending alone.
  The extra sync retained the previous generation and publication. These
  eight were the only single-source classifications.
- After tick two in each slow process, alignment left pending clear.
  The first publication raised it and the second found it set. Both calls
  followed armed sync and preceded the next delivery.
- In all remaining 6,649 gaps, alignment raised pending before armed sync.
  Both publication calls after that sync found pending already set before
  the next delivery. This includes every measured gap. In these and the
  eight publication-led gaps, the extra sync painted the requested newer
  generation and latest publication. No extra sync changed publication
  alone. All 6,657 newer cases had overlapping sources and inconclusive
  automatic attribution. The following armed sync retained that publication.

A1 and A8 had 3,323 adjacent pairs and no intermediate render. Every next
sync painted newer content. Alignment raised pending on the first pair of
each run too, so this transition alone does not predict a slow process.
Thereafter the contentY setter raised pending 813/835 times (A1/A8) and
publication raised it 860/813 times. When the setter led, both publications
found pending set. When publication led, the second found it set. The
explicit update always found work pending. Setter, explicit update and
both publications preceded the same delivery. Alignment during that
delivery left pending clear. These overlapping sequences cannot isolate
Qt's internal scheduling decision.

**Next investigation.** Isolate the pixel-alignment surface update during
viewport synchronization in a separately approved diagnostic copy. Vary only
that request, retain the alignment calculation and asynchronous publication,
and compare pending transitions, serial deltas and painted IDs from tick one.
If publication takes over and alternation persists, alignment alone cannot
explain the extra render. No correction or fresh qualification was attempted.

### Timing detail

Advance ends at explicit entry. Update ends at its return. Wait ends at
sync start. Gap spans sync end to render start. Wake spans swap to GUI
return, followed by the delay to advance.

| Run | Advance | Update | Wait | Gap | Wake | Delay |
|---|---|---|---|---|---|---|
| A0 | 0.0121/0.0178/0.0255/0.0359 | 0.0008/0.0011/0.0014/0.0029 | 4.0125/4.6531/8.0687/8.4786 | 0.0295/0.0478/0.0602/0.1806 | 0.2043/0.3343/0.3932/0.8883 | 0.0020/0.0030/0.0039/0.0119 |
| A1 | 0.0064/0.0143/0.0195/0.0380 | 0.0007/0.0010/0.0012/0.0185 | 3.5987/4.0875/4.7133/7.7738 | 0.0265/0.0388/0.0478/0.1013 | 0.2006/1.0067/1.7871/2.7586 | 0.0015/0.0024/0.0031/0.0188 |
| A2 | 0.0113/0.0171/0.0234/0.0370 | 0.0007/0.0011/0.0014/0.0145 | 4.0055/4.3608/6.0374/8.2823 | 0.0294/0.0440/0.0568/0.0656 | 0.2027/0.3225/0.3711/0.4572 | 0.0019/0.0028/0.0034/0.0081 |
| A3 | 0.0122/0.0166/0.0250/0.1196 | 0.0008/0.0011/0.0014/0.0043 | 3.9986/4.4013/8.0275/8.2823 | 0.0297/0.0459/0.0615/0.1939 | 0.1927/0.3198/0.3524/0.4458 | 0.0019/0.0028/0.0033/0.0056 |
| A4 | 0.0123/0.0180/0.0290/0.0403 | 0.0008/0.0011/0.0013/0.0120 | 4.0063/4.3988/6.1237/8.3789 | 0.0268/0.0442/0.0532/0.1890 | 0.2084/0.3398/0.3998/0.6692 | 0.0020/0.0030/0.0038/0.0162 |
| A5 | 0.0108/0.0174/0.0227/0.0421 | 0.0007/0.0011/0.0019/0.0103 | 4.0278/4.4160/6.0760/8.2664 | 0.0287/0.0440/0.0538/0.1533 | 0.1882/0.3115/0.4145/0.4519 | 0.0019/0.0030/0.0037/0.0121 |
| A6 | 0.0118/0.0168/0.0228/0.0355 | 0.0008/0.0011/0.0012/0.0067 | 4.0181/4.3510/4.5279/8.0638 | 0.0290/0.0455/0.0545/0.0650 | 0.1891/0.2992/0.3558/0.5750 | 0.0019/0.0028/0.0035/0.0116 |
| A7 | 0.0111/0.0163/0.0202/0.0350 | 0.0007/0.0011/0.0013/0.0028 | 4.0134/4.3613/5.8620/11.8314 | 0.0279/0.0439/0.0544/0.1545 | 0.1801/0.3157/0.3694/0.4634 | 0.0019/0.0028/0.0034/0.0099 |
| A8 | 0.0065/0.0148/0.0208/0.0418 | 0.0007/0.0010/0.0013/0.0094 | 3.6635/4.8215/7.3211/11.7278 | 0.0272/0.0414/0.0521/0.1625 | 0.1098/0.9681/1.8230/2.5895 | 0.0015/0.0025/0.0034/0.0506 |
| A9 | 0.0120/0.0175/0.0248/0.0347 | 0.0008/0.0011/0.0012/0.0014 | 4.0078/4.5426/8.1446/8.4980 | 0.0278/0.0420/0.0525/0.0910 | 0.2169/0.3248/0.3914/0.7061 | 0.0020/0.0030/0.0039/0.0265 |

A covers all armed frames, U all unarmed including traversal. S/L splits
swaps below vs at least half a refresh period. N counts nominal 240 Hz
estimates where measured feedback was unavailable. Render ends at submission.

| Run | Set | S/L | N | Sync | Render | Swap |
|---|---|---|---:|---|---|---|
| A0 | A | 3/827 | 240 | 0.0229/0.0368/0.0461/0.1529 | 0.0906/0.1385/0.1653/0.2304 | 3.9703/4.3400/6.0091/8.3856 |
| A0 | U | 250/833 | 1083 | 0.0223/0.0455/0.0689/0.1117 | 0.0818/0.1299/0.1559/7.4474 | 3.8645/4.3315/7.8689/8.5032 |
| A1 | A | 1675/0 | 480 | 0.0230/0.0408/0.0587/0.0923 | 0.0849/0.1225/0.1427/0.2301 | 0.2040/0.2826/0.3243/0.4128 |
| A1 | U | 244/10 | 254 | 0.0056/0.0292/0.0450/0.1396 | 0.0232/0.0486/0.7181/6.4924 | 0.0642/0.2013/4.1531/4.7075 |
| A2 | A | 2/834 | 240 | 0.0234/0.0369/0.0539/0.1834 | 0.0915/0.1359/0.1735/0.2575 | 3.9612/4.3131/5.2009/8.1485 |
| A2 | U | 246/843 | 1089 | 0.0227/0.0466/0.0671/0.1352 | 0.0832/0.1270/0.1581/6.4930 | 3.8821/4.2505/4.7725/8.2909 |
| A3 | A | 1/833 | 240 | 0.0237/0.0378/0.0506/0.0990 | 0.0942/0.1384/0.1671/0.2875 | 3.9687/4.2954/5.7478/8.0467 |
| A3 | U | 244/843 | 1087 | 0.0234/0.0501/0.0709/0.1800 | 0.0867/0.1372/0.1727/6.9033 | 3.8612/4.2422/5.6684/8.2302 |
| A4 | A | 2/833 | 240 | 0.0215/0.0380/0.0483/0.0718 | 0.0878/0.1402/0.1775/0.3985 | 3.9691/4.3521/5.6338/8.3784 |
| A4 | U | 240/850 | 1090 | 0.0210/0.0490/0.0706/0.1421 | 0.0781/0.1338/0.1678/6.4187 | 3.8770/4.2515/5.7807/8.2783 |
| A5 | A | 4/830 | 240 | 0.0229/0.0367/0.0474/0.0629 | 0.0904/0.1341/0.1551/0.2984 | 3.9691/4.3251/5.5795/8.3402 |
| A5 | U | 248/839 | 1087 | 0.0226/0.0451/0.0681/0.2960 | 0.0805/0.1304/0.1604/6.3677 | 3.8771/4.2764/5.5153/8.2816 |
| A6 | A | 1/837 | 241 | 0.0232/0.0364/0.0481/0.0729 | 0.0920/0.1375/0.1622/0.2496 | 3.9645/4.2615/5.2242/8.1594 |
| A6 | U | 245/846 | 1091 | 0.0228/0.0446/0.0622/0.1356 | 0.0829/0.1308/0.1690/6.6262 | 3.8774/4.2309/4.4026/7.9436 |
| A7 | A | 1/836 | 241 | 0.0229/0.0372/0.0451/0.1127 | 0.0914/0.1369/0.1725/0.2643 | 3.9635/4.3057/4.4352/7.9912 |
| A7 | U | 240/851 | 1091 | 0.0226/0.0454/0.0638/0.0859 | 0.0811/0.1286/0.1561/6.3592 | 3.8765/4.2193/4.5905/11.7961 |
| A8 | A | 1650/0 | 480 | 0.0228/0.0430/0.0633/0.1034 | 0.0835/0.1251/0.1468/0.2321 | 0.2069/0.2940/0.3401/0.5179 |
| A8 | U | 246/8 | 254 | 0.0047/0.0295/0.0408/0.0707 | 0.0272/0.0522/0.7406/6.4851 | 0.0702/0.2060/4.3208/8.5780 |
| A9 | A | 1/828 | 240 | 0.0233/0.0363/0.0439/0.0985 | 0.0917/0.1368/0.1571/0.2368 | 3.9688/4.3931/7.6827/8.3904 |
| A9 | U | 245/837 | 1082 | 0.0237/0.0485/0.0694/0.1077 | 0.0833/0.1309/0.1562/6.5908 | 3.8660/4.2689/6.5845/8.4231 |

## M5.5 extra renders and isolated readiness — 2026-12-21

The owner approved [M5.5 sections 1–4](m5.5.md). **M5.1 remains failed.**
No native launch, correction or new qualification took place.

### Retained startup-01 baseline

Replayed and analyzed all ten measured processes before adding probes.
All 5,817 intervening renders started synchronization before the GUI loop
returned from the preceding armed swap. All swapped after the next explicit
update returned. The next movement and explicit request are therefore too
late to initiate that synchronization. M5.4 cannot distinguish earlier
requests or identify the generation incorporated.

No render started between completing reverse traversal and the first armed
sync. The first ten motion ticks already showed the final pattern. Every
adjacent pair in each process had the same serial delta through warmup,
measurement and any final tick. Delta two means one intervening render.
W/M/T count pairs by the following submission in warmup, measurement and
the tail. The serial range starts at reverse traversal and ends at tick ten.
Lead times are median ms from intervening sync start to GUI return, next
advance, explicit call and its return.

| Run | Renders | Ticks | Serial range | Delta | W/M/T | Extra | Leads (ms) |
|---|---:|---:|---|---:|---|---:|---|
| A0 | 1919 | 833 | 133–271 | 2 | 239/592/1 | 832 | 0.1221/0.1240/0.1368/0.1375 |
| A1 | 1913 | 830 | 133–271 | 2 | 239/589/1 | 829 | 0.1209/0.1233/0.1351/0.1359 |
| A2 | 1929 | 1675 | 133–262 | 1 | 478/1195/1 | 0 | — |
| A3 | 1924 | 835 | 133–272 | 2 | 239/594/1 | 834 | 0.1409/0.1423/0.1540/0.1548 |
| A4 | 1919 | 833 | 133–271 | 2 | 239/593/0 | 832 | 0.1055/0.1072/0.1182/0.1187 |
| A5 | 1909 | 828 | 133–271 | 2 | 239/588/0 | 827 | 0.1153/0.1173/0.1286/0.1292 |
| A6 | 1919 | 833 | 133–271 | 2 | 239/592/1 | 832 | 0.1128/0.1144/0.1257/0.1265 |
| A7 | 1883 | 1627 | 135–264 | 1 | 478/1147/1 | 0 | — |
| A8 | 1917 | 832 | 133–271 | 2 | 239/591/1 | 831 | 0.1318/0.1337/0.1451/0.1459 |
| A9 | 1917 | 1662 | 133–263 | 1 | 478/1182/1 | 0 | — |

A denotes armed, U all unarmed including exposure, traversal and settling.
S/L splits swap duration at half a period, with equality long. N counts
nominal 240 Hz estimates. All other periods come from measured feedback.
Durations are nearest-rank p50/p95/p99/max in ms. Render ends at submission.
Across slow processes the median intervening swap alone was 3.915–3.950 ms.
The offline command also reports the intervening subset and individual gaps.

| Run | Set | S/L | N | Sync | Render | Swap |
|---|---|---|---:|---|---|---|
| A0 | A | 2/831 | 241 | 0.023/0.035/0.042/0.111 | 0.091/0.136/0.158/0.290 | 3.968/4.332/5.743/8.242 |
| A0 | U | 243/843 | 1086 | 0.022/0.047/0.069/0.097 | 0.083/0.131/0.174/6.287 | 3.874/4.284/6.052/8.555 |
| A1 | A | 1/829 | 241 | 0.023/0.036/0.058/0.101 | 0.091/0.136/0.153/0.312 | 3.984/4.463/7.996/8.412 |
| A1 | U | 246/837 | 1083 | 0.023/0.047/0.072/0.147 | 0.083/0.128/0.151/6.487 | 3.853/4.287/5.540/8.410 |
| A2 | A | 1675/0 | 480 | 0.022/0.041/0.060/0.112 | 0.081/0.121/0.141/0.216 | 0.199/0.292/0.350/0.505 |
| A2 | U | 244/10 | 254 | 0.005/0.021/0.030/0.069 | 0.028/0.053/0.725/6.604 | 0.072/0.239/4.201/8.306 |
| A3 | A | 2/833 | 241 | 0.023/0.035/0.048/0.113 | 0.093/0.136/0.179/0.297 | 3.964/4.323/5.672/8.520 |
| A3 | U | 242/847 | 1089 | 0.023/0.048/0.066/0.188 | 0.084/0.131/0.162/6.302 | 3.874/4.213/5.372/8.313 |
| A4 | A | 1/832 | 240 | 0.022/0.035/0.043/0.142 | 0.090/0.132/0.157/0.296 | 3.967/4.353/5.945/8.218 |
| A4 | U | 247/839 | 1086 | 0.022/0.045/0.063/0.100 | 0.078/0.128/0.152/6.987 | 3.879/4.248/5.866/8.407 |
| A5 | A | 1/827 | 240 | 0.023/0.038/0.058/0.111 | 0.091/0.136/0.178/0.308 | 3.973/4.352/6.327/8.271 |
| A5 | U | 249/832 | 1081 | 0.023/0.052/0.094/0.121 | 0.082/0.134/0.161/6.359 | 3.877/4.305/6.040/12.272 |
| A6 | A | 6/827 | 241 | 0.023/0.036/0.047/0.105 | 0.093/0.137/0.167/0.319 | 3.959/4.360/5.369/8.225 |
| A6 | U | 247/839 | 1086 | 0.023/0.048/0.065/0.081 | 0.083/0.132/0.162/6.453 | 3.873/4.266/6.057/8.387 |
| A7 | A | 1627/0 | 480 | 0.024/0.045/0.065/0.116 | 0.088/0.131/0.159/0.214 | 0.214/0.307/0.362/0.452 |
| A7 | U | 245/11 | 256 | 0.006/0.025/0.047/0.075 | 0.030/0.053/0.732/6.384 | 0.078/0.934/4.206/4.318 |
| A8 | A | 2/830 | 241 | 0.023/0.039/0.056/0.102 | 0.092/0.141/0.173/0.307 | 3.971/4.376/6.362/8.285 |
| A8 | U | 250/835 | 1085 | 0.023/0.049/0.070/0.096 | 0.083/0.131/0.182/6.211 | 3.864/4.278/5.828/8.478 |
| A9 | A | 1662/0 | 480 | 0.023/0.044/0.069/0.162 | 0.086/0.126/0.150/0.306 | 0.210/0.292/0.355/0.525 |
| A9 | U | 238/17 | 255 | 0.005/0.021/0.037/0.088 | 0.029/0.052/0.729/8.352 | 0.075/3.878/4.307/4.349 |

### Isolated evidence

- Built the Qt 6.12.0 Release copy in `build/m55`. The sandbox blocked
  the first X server startup. Subsequent viewer checks used private Xvfb
  displays outside the sandbox. Vulkan A passed with capture disabled and
  enabled. The disabled run omitted both diagnostic records.
- `build/m52/m55-smoke-01` contained 4,986 GUI events, 452 completed renders
  and generation rows, 191 ticks and 153 authoritative measured rows.
  Timestamps and measured ticks matched. All 313 layout requests and 637
  accepted publications reconciled with synchronization snapshots. All
  120 traversal steps and 450 delivery pairs were present without overflow.
- Fifteen gaps contained an extra render, three in warmup and twelve during
  measurement. All incorporated newer generations. Both alignment and
  publication updates appeared in every candidate window. The pending
  flag rose during publication in eleven and alignment in four. Attribution
  remains inconclusive. One unarmed frame across the broader capture reused
  a generation with a different publication, illustrating why both IDs matter.
- Rebuilt ordinary Release viewers for Qt 6.8.0 and 6.12.0 against the
  existing M5.1 copies in separate compatibility directories. All 16
  OpenGL/Vulkan A–D attempts passed and replayed in `m55-compat-02`.
  All six retained native reports replayed unchanged (pilot, confirmations
  A–C, paired and startup). Two combined baseline and smoke analyses were
  byte-identical. Raw evidence and builds remain ignored, about 70 MiB total
  for this investigation.
- Passed 36 qualification and five shared desktop Python tests, Ruff lint
  and formatting, `task check` (99 tests), documentation, storage and
  whitespace checks.

Does native Vulkan show the same competing requests, and does capture alter
the cadence split? Xvfb cannot answer either question. The separately approved native session above addresses both questions.

## M5.4 native startup session — 2026-12-21

The owner approved [section 4](m5.4.md) for one idle desktop session,
offline analysis and documentation. **M5.1 remains failed.** Only A2 and
A9 passed. The first persistent difference appeared immediately after the
first motion swap. Every slow process rendered once without a reader tick
between every two reader ticks. The three fast processes never did.

### Session integrity

Ran `build/m52/startup-01` once in about 120 seconds with no interruption,
retry or settings change. Qt 6.12.0 Release, native Wayland Vulkan A,
NVIDIA GeForce RTX 4080 Laptop GPU, eDP-1 at 2560 × 1600, 125%, 240.001 Hz.
Used 100 KiB, 480 × 640, 720 logical px/s, 2 s warmup and 5 s measured.
All 13 fresh processes completed the startup-v1 schedule. Protocol
association passed (586 commits, 585 measured frames). The preflight and
first warmup missed pacing, the second warmup passed.

Two offline replays matched the saved report. Startup, frame and historical
phase outputs were byte-identical across two runs each. Replay checked
clock offsets, boundary and event order, buffer bounds and overflow,
one render per positive tick, capture completion and agreement with the
authoritative measurement rows. Tick zero identifies unarmed renders.
Raw captures and generated analyses remain in the ignored session directory.

### Independent pacing results

The two percentage columns require ≥95% and ≥99% respectively. All ten
had zero stalls over 100 ms, missing or discarded feedback and refresh
fallbacks. S/L counts short/long swaps split at half a refresh period.
Sequence counts give deltas 1/2/3/4. Latency runs from submission to
presentation in ms, p50/p95/p99/max.

| Run | Score | Shown | S/L | ≤1.1 (%) | ≤2 (%) | Sequence counts | Latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A0 | FAIL | 592 | 1/591 | 0.00 | 53.47 | 0/575/16/0 | 11.6317/12.0826/15.8190/16.0232 |
| A1 | FAIL | 589 | 0/589 | 0.00 | 52.21 | 0/566/22/0 | 11.6644/12.2088/16.0255/16.2934 |
| A2 | PASS | 1195 | 1195/0 | 99.50 | 99.75 | 1188/6/0/0 | 7.6335/7.9697/8.3286/11.9241 |
| A3 | FAIL | 594 | 1/593 | 0.00 | 52.95 | 0/581/12/0 | 11.6219/12.0302/15.7635/16.2186 |
| A4 | FAIL | 593 | 0/593 | 0.00 | 52.36 | 0/577/15/0 | 11.6771/12.1231/15.8982/16.3467 |
| A5 | FAIL | 588 | 0/588 | 0.00 | 52.13 | 0/563/23/1 | 11.7361/12.5501/16.0030/19.4836 |
| A6 | FAIL | 592 | 5/587 | 0.00 | 54.48 | 0/574/17/0 | 11.6623/12.1448/15.8771/16.1364 |
| A7 | FAIL | 1147 | 1147/0 | 95.38 | 97.64 | 1093/53/0/0 | 7.6061/9.4604/11.8122/12.0688 |
| A8 | FAIL | 591 | 1/590 | 0.00 | 53.05 | 0/572/18/0 | 11.6654/12.1315/15.8670/16.3807 |
| A9 | PASS | 1182 | 1182/0 | 98.39 | 99.15 | 1162/19/0/0 | 7.6238/7.9442/11.7118/11.9755 |

### Onset by render serial

Before motion, S/L uses nominal 240 Hz. Columns group submissions by
capture boundaries. No submission fell between reversal completion and
motion. Every complete 100 ms window aligned to either traversal start
had a short majority across both eventual groups.

| Run | Exposure | Composition | Settling | Forward | Reverse |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 | 3/4 | 3/0 | 0/2 | 117/4 | 120/0 |
| A1 | 4/4 | 3/0 | 0/2 | 118/2 | 120/0 |
| A2 | 3/4 | 3/0 | 0/2 | 117/4 | 120/0 |
| A3 | 3/5 | 3/0 | 0/2 | 118/2 | 117/4 |
| A4 | 3/5 | 3/0 | 0/2 | 120/0 | 120/0 |
| A5 | 3/5 | 3/0 | 0/2 | 120/0 | 120/0 |
| A6 | 4/4 | 3/0 | 0/2 | 120/0 | 120/0 |
| A7 | 5/3 | 3/0 | 1/2 | 115/6 | 120/0 |
| A8 | 3/5 | 3/0 | 0/2 | 120/0 | 120/0 |
| A9 | 2/5 | 3/0 | 0/2 | 115/6 | 117/4 |

All 210 motion windows were complete. The first three 100 ms windows
already had the same dominant class and corresponding median cadence
within each process. This held through all 20 warmup windows and the
first measurement window. Warmup uses nominal 240 Hz, measured ticks use
feedback. The table gives the first tick's serial, swap durations for
that and the next two **render serials**, median reader submission
intervals for windows starting at 0/100/200/2000 ms, and the full measured
median request-to-sync time. Times are ms. Transition serials alternate
long then short starting from a short first tick, counting only armed ticks.

| Run | First | Three swaps | Window medians | Request to sync | Transitions |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 | 253 | 0.068/4.048/4.040 | 8.319/8.419/8.310/8.316 | 4.005232 | 255, 1097, 1099 |
| A1 | 253 | 0.070/4.052/3.855 | 8.349/8.299/8.275/8.369 | 3.99994 | 255 |
| A2 | 253 | 0.133/0.042/0.050 | 4.159/4.137/4.163/4.148 | 3.664689 | — |
| A3 | 254 | 0.120/3.491/3.970 | 8.392/8.304/8.320/8.306 | 3.996766 | 256, 1486, 1488 |
| A4 | 253 | 0.040/3.967/3.956 | 8.445/8.289/8.327/8.317 | 4.035406 | 255 |
| A5 | 253 | 0.069/4.209/4.379 | 8.316/8.371/8.338/8.377 | 4.028454 | 255 |
| A6 | 253 | 0.066/3.971/4.078 | 8.405/8.320/8.309/8.295 | 4.02766 | 255, 1301, 1303, 1633, 1635, 1753, 1755, 1777, 1779, 1841, 1843 |
| A7 | 255 | 0.090/0.069/0.063 | 4.214/4.197/4.188/4.178 | 3.561007 | — |
| A8 | 253 | 0.108/4.602/2.894 | 8.213/8.380/8.335/8.324 | 4.012295 | 255, 1769, 1771 |
| A9 | 254 | 0.033/0.092/0.078 | 4.124/4.184/4.114/4.172 | 3.604083 | — |

For A0/A1/A3–A6/A8 the next sync began 0.009–0.026 ms after
the first swap, before GUI return. This unarmed render had a long swap.
Tick two followed two serials after tick one. For A2/A7/A9 the next sync
began 3.478–4.291 ms later and carried tick two. These serial strides
persisted across every adjacent motion pair. Each of the eight later
short excursions in slow processes lasted one tick. Inspection of the
neighboring frames showed a 5.37–5.99 ms intervening unarmed swap before
the short tick, a 9.837–10.686 ms incoming reader interval and a
5.904–6.500 ms outgoing interval. None changed the stride.

### Five-second timing distributions

Each cell gives p50/p95/p99/max in ms for adjacent measured reader ticks.
Swap spans submission to frameSwapped. Wake ends at GUI return, loop at
advance, advance at update entry and call at update return. Wait ends at
the following armed sync. Gap spans sync end to render start. Render ends
at submission. Interval spans the entire pair. Percentiles need not add.

| Run | Swap | Wake | Loop | Advance | Call |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 | 3.9635/4.4090/6.6150/8.2420 | 0.2032/0.3228/0.3768/0.5017 | 0.0019/0.0029/0.0063/0.0272 | 0.0128/0.0184/0.0228/0.0319 | 0.0007/0.0010/0.0013/0.0131 |
| A1 | 3.9946/4.6675/8.2052/8.4118 | 0.1896/0.3132/0.3613/0.4551 | 0.0019/0.0029/0.0044/0.0191 | 0.0125/0.0183/0.0225/0.0352 | 0.0006/0.0010/0.0012/0.0032 |
| A2 | 0.2017/0.2939/0.3504/0.5052 | 0.1084/0.8017/1.6217/2.3958 | 0.0014/0.0023/0.0028/0.0148 | 0.0064/0.0151/0.0188/0.0349 | 0.0006/0.0009/0.0011/0.0165 |
| A3 | 3.9689/4.3541/6.2459/8.5201 | 0.1995/0.3111/0.3658/0.4744 | 0.0019/0.0029/0.0035/0.0288 | 0.0129/0.0187/0.0235/0.0313 | 0.0007/0.0010/0.0016/0.0150 |
| A4 | 3.9620/4.3669/6.0212/8.2180 | 0.1795/0.3114/0.3772/0.4557 | 0.0019/0.0030/0.0035/0.0090 | 0.0115/0.0180/0.0235/0.0842 | 0.0006/0.0009/0.0014/0.0074 |
| A5 | 3.9880/4.3708/7.7618/8.2715 | 0.1768/0.2961/0.3381/0.4230 | 0.0018/0.0028/0.0033/0.0238 | 0.0114/0.0180/0.0235/0.0408 | 0.0006/0.0009/0.0011/0.0018 |
| A6 | 3.9589/4.3936/5.9300/8.2254 | 0.1834/0.3165/0.3673/0.9493 | 0.0018/0.0027/0.0037/0.0137 | 0.0116/0.0179/0.0219/0.0384 | 0.0006/0.0009/0.0011/0.0050 |
| A7 | 0.2194/0.3007/0.3587/0.4421 | 0.2808/1.2391/1.7650/3.0080 | 0.0016/0.0025/0.0031/0.0084 | 0.0065/0.0156/0.0192/0.0545 | 0.0006/0.0009/0.0011/0.0200 |
| A8 | 3.9860/4.4364/7.7398/8.2849 | 0.1917/0.3209/0.3717/0.4594 | 0.0019/0.0030/0.0037/0.0143 | 0.0122/0.0186/0.0260/0.1144 | 0.0006/0.0009/0.0011/0.0023 |
| A9 | 0.2138/0.2945/0.3674/0.4376 | 0.1927/0.9953/1.8086/2.6056 | 0.0015/0.0024/0.0032/0.0160 | 0.0064/0.0153/0.0196/0.0308 | 0.0006/0.0009/0.0010/0.0102 |

| Run | Wait | Sync | Gap | Render | Interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| A0 | 4.0046/4.4570/7.8287/8.5997 | 0.0223/0.0345/0.0417/0.1114 | 0.0283/0.0438/0.0583/0.0866 | 0.0911/0.1350/0.1691/0.2901 | 8.3400/8.9794/12.4442/13.2242 |
| A1 | 3.9990/4.4875/7.9313/8.4447 | 0.0229/0.0332/0.0440/0.0579 | 0.0279/0.0414/0.0506/0.0627 | 0.0910/0.1321/0.1535/0.3120 | 8.3507/9.4566/12.7073/12.8991 |
| A2 | 3.6636/4.0941/4.3967/7.8829 | 0.0219/0.0423/0.0599/0.1118 | 0.0259/0.0403/0.0478/0.1586 | 0.0808/0.1193/0.1378/0.2165 | 4.1693/4.4891/4.9003/8.3639 |
| A3 | 3.9963/4.3919/5.9534/8.4277 | 0.0229/0.0346/0.0441/0.1134 | 0.0293/0.0442/0.0555/0.1733 | 0.0932/0.1355/0.1711/0.2968 | 8.3348/8.7969/12.2903/12.7608 |
| A4 | 4.0346/4.4376/6.4417/8.5177 | 0.0220/0.0355/0.0438/0.1418 | 0.0281/0.0436/0.0547/0.2395 | 0.0886/0.1362/0.1595/0.2962 | 8.3379/8.9215/12.6294/12.9885 |
| A5 | 4.0279/4.5191/8.1303/12.3662 | 0.0220/0.0341/0.0429/0.0502 | 0.0275/0.0443/0.0568/0.0986 | 0.0889/0.1335/0.1600/0.2011 | 8.3515/9.8880/12.5164/16.3428 |
| A6 | 4.0268/4.4544/8.1639/8.3322 | 0.0233/0.0353/0.0460/0.0554 | 0.0290/0.0452/0.0585/0.0776 | 0.0926/0.1334/0.1700/0.3194 | 8.3355/8.9927/12.4977/12.9919 |
| A7 | 3.5602/5.6032/7.8492/8.2790 | 0.0240/0.0467/0.0707/0.1157 | 0.0286/0.0422/0.0533/0.1863 | 0.0886/0.1283/0.1513/0.2143 | 4.1817/6.2269/8.3170/8.6389 |
| A8 | 4.0116/4.4068/6.2340/8.5446 | 0.0224/0.0385/0.0534/0.0706 | 0.0281/0.0457/0.0614/0.2446 | 0.0901/0.1408/0.1688/0.1787 | 8.3570/9.5862/12.4797/12.8515 |
| A9 | 3.6039/4.1594/7.3066/8.0937 | 0.0230/0.0440/0.0623/0.1618 | 0.0271/0.0404/0.0558/0.1836 | 0.0867/0.1245/0.1454/0.2885 | 4.1652/4.5236/8.1577/8.6481 |

### Historical comparison and next investigation

Compared each row above with the [historical measurements](#historical-mode-a-baseline).
In confirm-c-01 only A2 was fast (4.166 ms), with four slow medians
of 8.339–8.346 ms. In paired-01 A1/A4 were fast (4.164–4.168 ms)
and A0/A2/A3 slow (8.330–8.354 ms). Startup A2/A7/A9 retained the
fast pattern at 4.165–4.182 ms and the other seven the slow pattern at
8.335–8.357 ms. No material cadence shift is apparent with capture.
Like paired A4, startup A7 missed the two-period target despite short swaps.

Median submission-to-swap accounts for roughly 3.8 ms of the 4.17 ms
difference (3.959–3.995 versus 0.202–0.219 ms). Request to armed sync
adds roughly 0.4 ms (3.997–4.035 versus 3.561–3.665 ms), close to the
historical split. Update calls took under 0.001 ms at the median.
GUI wake times overlap and reader advancement contributes only microseconds.

For one follow-up, trace the source and ordering of Qt update requests
around the first swap-triggered GUI advance and the intervening unarmed
sync on Vulkan. Determine what schedules that render before changing the
scheduler. Its association with long swaps does not establish causation,
GPU execution time, compositor queue depth or Qt's pending-update state.
No correction or requalification was authorized.

## M5.4 startup baseline and isolated readiness — 2026-12-21

The owner approved [M5.4 sections 1–3](m5.4.md). **M5.1 remains failed.**
No native startup session ran. Section 4 requires separate authorization.

### Historical mode A baseline

Replayed all five native sessions against their saved reports (32 attempts
each). For each Qt 6.12.0 Vulkan A measurement below, checked the number
of shown frames, short plus long counts, N − 1 phase sums and the verdict
against both recorded compliance fractions and stalls. Times are per-process
medians in ms. GUI is swap to next advance. Advance ends at explicit update
entry. Wait includes the update call through sync start. Gap spans sync end
to render start. Interval spans consecutive submissions.

| Session | Run | Score | Frames | Short | Swap | GUI | Advance | Wait | Sync | Gap | Render | Interval |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| confirm-c-01 | A0 | FAIL | 596 | 0 | 3.972 | 0.209 | 0.013 | 4.002 | 0.023 | 0.028 | 0.092 | 8.342 |
| confirm-c-01 | A1 | FAIL | 593 | 1 | 3.954 | 0.216 | 0.013 | 4.000 | 0.023 | 0.029 | 0.092 | 8.344 |
| confirm-c-01 | A2 | PASS | 1181 | 1181 | 0.207 | 0.230 | 0.006 | 3.601 | 0.023 | 0.026 | 0.083 | 4.166 |
| confirm-c-01 | A3 | FAIL | 596 | 1 | 3.958 | 0.192 | 0.012 | 4.033 | 0.022 | 0.027 | 0.088 | 8.339 |
| confirm-c-01 | A4 | FAIL | 593 | 1 | 3.961 | 0.197 | 0.012 | 4.026 | 0.022 | 0.029 | 0.090 | 8.346 |
| paired-01 | A0 | FAIL | 595 | 2 | 3.966 | 0.192 | 0.013 | 4.019 | 0.022 | 0.028 | 0.092 | 8.354 |
| paired-01 | A1 | PASS | 1183 | 1183 | 0.216 | 0.190 | 0.006 | 3.626 | 0.023 | 0.027 | 0.086 | 4.164 |
| paired-01 | A2 | FAIL | 597 | 1 | 3.956 | 0.214 | 0.013 | 4.003 | 0.023 | 0.030 | 0.095 | 8.338 |
| paired-01 | A3 | FAIL | 593 | 1 | 3.970 | 0.192 | 0.012 | 4.028 | 0.022 | 0.028 | 0.088 | 8.330 |
| paired-01 | A4 | FAIL | 1166 | 1166 | 0.206 | 0.097 | 0.006 | 3.674 | 0.023 | 0.026 | 0.082 | 4.168 |

The largest median difference was in submission-to-swap duration. The
all-short processes also reached sync sooner after requesting an update.
The swap-to-advance medians were all at most 0.230 ms. Historical rows
cannot separate GUI wakeup from loop overhead or show when cadence diverged.

In confirm-c-01, A1/A3/A4 each had one isolated short swap. Median
long-to-short submission intervals ranged from 10.235 to 10.770 ms and
short-to-long from 5.944 to 6.373 ms across those processes. In paired-01,
A0 had two isolated short swaps and A2/A3 one each. Corresponding ranges
were 10.208–10.351 and 6.382–6.547 ms. None became a sustained fast run.
The all-short paired A4 failure still rules out using swap class as a
substitute for pacing compliance.


### Isolated checks

- Built the Release pacing viewer with Qt 6.12.0 and 6.8.0. Xvfb could
  not open its display inside the sandbox. Ran the isolated checks outside
  it. Fixed the startup selector's isolated SDK lookup and covered it with
  a regression test.
- Qt 6.12.0 Vulkan `m54-capture-01` replayed with 206 motion ticks,
  249 unarmed renders and 164 matching measured rows. Two `--phases`
  invocations covering this capture and both baseline sessions produced
  byte-identical JSON. Capture disabled, all 16 `m54-smoke-01` cases
  completed and replayed across both SDKs, both APIs and A–D.
- Passed 31 qualification and five shared desktop Python tests, Ruff lint
  and formatting, `task check` (99 tests), documentation, storage and
  whitespace checks. Raw outputs remain under ignored `build/m52/`.

Ready for a separately authorized startup experiment. Xvfb cannot establish
native presentation behavior or the effect of instrumentation on cadence.

## Paired Vulkan session

On 2026-12-21 the owner authorized one idle desktop session, offline analysis
and documentation. **14/20 measurements passed. M5.1 remains failed** pending
a separately approved correction and fresh qualification. No retries or
configuration changes. Raw evidence stays under `build/m52/paired-01`.

The [M5.3 driver](m5.3.md) at d6c5407 ran Qt 6.12.0 Release Vulkan on the
NVIDIA GeForce RTX 4080 Laptop GPU with focused eDP-1 at 2560 × 1600,
125%, 240.001 Hz. The 100 KiB case used a 480 × 640 viewport and 720 logical
pixels/s for five measured seconds after two seconds of motion warmup.

Offline replay and frame analysis succeeded. The 32 clean launches matched
`paired-v1` in directory timestamp order. All ABCD protocol associations
passed (602/1177/1179/1179 commits respectively). Traced A and B missed
pacing targets. Traces and DABC/BCDA warmups are excluded from scoring.
No missing or discarded motion feedback, refresh fallback, edge stalls
or stalls over 100 ms occurred in any attempt.

### Individual measurements

Rows follow launch order in rounds 0–4. A/D are reader and B/C rectangle,
with A/B swap-triggered and C/D animated. Short swaps took less than half
a refresh period. Changes count transitions between short and long.
Each minority short swap lasted one frame before returning to long.

Recomputed both percentages over N − 1 intervals for N shown frames per
run, using unrounded fractions for verdicts. At least 95% must fit 1.1 periods
and 99% must fit two, with zero stalls over 100 ms. Sequence gaps (delta
above one) and timestamp misses above 1.1 periods had equal counts in
each run. The >2 column counts timestamp misses above two periods.

| Run | Verdict | Shown | Short | Long | Changes | Gaps | >2 | ≤1.1% | ≤2% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A0 | FAIL | 595 | 2 | 593 | 4 | 594 | 273 | 0.00 | 54.04 |
| D0 | PASS | 1191 | 0 | 1191 | 0 | 9 | 5 | 99.24 | 99.58 |
| C0 | PASS | 1191 | 1 | 1190 | 2 | 9 | 3 | 99.24 | 99.75 |
| B0 | PASS | 1184 | 1184 | 0 | 0 | 16 | 9 | 98.65 | 99.24 |
| D1 | PASS | 1190 | 1 | 1189 | 2 | 10 | 2 | 99.16 | 99.83 |
| A1 | PASS | 1183 | 1183 | 0 | 0 | 17 | 9 | 98.56 | 99.24 |
| B1 | PASS | 1181 | 1181 | 0 | 0 | 18 | 10 | 98.47 | 99.15 |
| C1 | FAIL | 1180 | 3 | 1177 | 6 | 19 | 13 | 98.39 | 98.90 |
| C2 | PASS | 1190 | 1 | 1189 | 2 | 10 | 7 | 99.16 | 99.41 |
| B2 | PASS | 1180 | 1180 | 0 | 0 | 20 | 7 | 98.30 | 99.41 |
| A2 | FAIL | 597 | 1 | 596 | 2 | 596 | 280 | 0.00 | 53.02 |
| D2 | PASS | 1190 | 0 | 1190 | 0 | 10 | 5 | 99.16 | 99.58 |
| B3 | PASS | 1193 | 1193 | 0 | 0 | 7 | 3 | 99.41 | 99.75 |
| C3 | PASS | 1188 | 0 | 1188 | 0 | 11 | 6 | 99.07 | 99.49 |
| D3 | PASS | 1180 | 2 | 1178 | 4 | 21 | 10 | 98.22 | 99.15 |
| A3 | FAIL | 593 | 1 | 592 | 2 | 592 | 285 | 0.00 | 51.86 |
| A4 | FAIL | 1166 | 1166 | 0 | 0 | 35 | 17 | 97.00 | 98.54 |
| D4 | PASS | 1187 | 3 | 1184 | 6 | 14 | 5 | 98.82 | 99.58 |
| C4 | PASS | 1193 | 1 | 1192 | 2 | 7 | 3 | 99.41 | 99.75 |
| B4 | FAIL | 1176 | 1176 | 0 | 0 | 23 | 15 | 98.04 | 98.72 |

### Paired comparisons

- Reader A passed 1/5 and D passed 5/5. In rounds 0, 2 and 3 both had
  long median swaps near 3.96 ms. A waited another 4.22–4.23 ms to sync
  versus about 0.06 ms for D. Median submissions were 8.33–8.35 ms apart
  for A versus 4.16–4.18 ms for D. In rounds 1 and 4 A stayed short and
  matched D's submission cadence. D had fewer gaps in every round.
- Rectangle B and C each passed 4/5. C had fewer gaps in rounds 0, 2 and
  4 and more in 1 and 3. Only C failed in round 1 and only B in round 4
  within this pair. B stayed short throughout. Animation gave no consistent
  advantage here.
- C and D had similar median swaps (4.05–4.07 and 3.96–3.97 ms) and
  7–19 and 9–21 gaps respectively. D took more time to sync and render.
  After long swaps, median next-frame latency rose from 11.731 to 15.927 ms
  at gaps in C1 and from 11.722 to 16.020 ms in D3. Median next sync and
  render work each changed by less than 0.003 ms. This is consistent with
  shared presentation delays. These signals cannot identify GPU execution
  time or compositor scheduling.

### Comparison with confirm-c-01

Separate offline analysis reproduced the historical all-short A2 pass
(9/1180 intervals over two periods). Paired A2 stayed predominantly long.
A1 reproduced the earlier pattern (9/1182), while all-short A4 failed
(17/1165). Short swaps tracked faster submission but did not guarantee
compliance. Historical B3 and D3 failed with 13/1179 and 14/1171 over
two periods. Paired B3 and D3 passed with 3/1192 and 10/1179 respectively.

**Recommended follow-up** — instrument only the diagnostic viewer's
startup through the first measured frames in swap-triggered reader mode.
Compare initial submission, swap, next update request and sync timestamps
between processes that settle into short versus long swaps. Determine
when the extra refresh first appears and whether the update request is
already pending then. The persistent process differences make startup
and presentation backpressure the priority. Their cause remains open.

### Per-process timings

All values are p50/p95/p99/max in ms. Swap spans submission to swap,
swap-to-sync ends at the next sync start and latency ends at presentation
measured from submission. Intervals compare adjacent events of the named kind.
Render spans render start to submission.

| Run | Swap | Swap-to-sync | Submission-interval | Latency |
| --- | --- | --- | --- | --- |
| A0 | 3.966/4.323/6.034/8.458 | 4.231/4.600/6.148/8.559 | 8.354/8.763/12.333/12.861 | 11.637/12.022/15.803/15.906 |
| D0 | 3.967/4.283/5.441/8.370 | 0.056/0.103/0.177/0.252 | 4.167/4.502/5.641/8.563 | 11.706/12.086/15.923/16.164 |
| C0 | 4.057/4.402/5.988/8.096 | 0.063/0.108/0.179/0.285 | 4.169/4.523/6.072/8.215 | 11.642/12.098/15.712/15.989 |
| B0 | 0.229/0.331/0.406/0.492 | 3.898/4.296/7.706/8.213 | 4.168/4.570/7.955/8.480 | 7.674/8.069/11.576/12.028 |
| D1 | 3.956/4.310/5.543/8.531 | 0.060/0.141/0.221/0.369 | 4.166/4.522/5.742/8.745 | 11.685/12.033/15.720/16.126 |
| A1 | 0.216/0.299/0.339/0.495 | 3.823/4.300/6.363/8.094 | 4.164/4.626/6.883/8.495 | 7.637/7.961/11.566/11.934 |
| B1 | 0.236/0.326/0.384/0.514 | 3.891/4.348/6.983/12.026 | 4.162/4.601/7.254/12.251 | 7.665/8.025/11.709/15.664 |
| C1 | 4.071/4.583/8.046/12.031 | 0.062/0.104/0.133/0.220 | 4.180/4.708/8.139/12.103 | 11.735/12.198/15.927/20.169 |
| C2 | 4.047/4.450/5.999/8.350 | 0.065/0.121/0.194/0.252 | 4.161/4.575/6.098/8.479 | 11.682/12.103/15.717/16.019 |
| B2 | 0.227/0.310/0.376/0.584 | 3.906/4.372/6.279/8.302 | 4.172/4.626/6.629/8.442 | 7.689/8.133/11.671/12.056 |
| A2 | 3.956/4.315/4.568/8.241 | 4.223/4.572/5.327/8.381 | 8.338/8.750/10.573/12.834 | 11.571/11.902/15.566/16.104 |
| D2 | 3.961/4.305/5.820/8.584 | 0.058/0.136/0.230/0.355 | 4.164/4.530/5.981/8.751 | 11.707/12.038/15.874/16.150 |
| B3 | 0.253/0.328/0.361/0.500 | 3.867/4.196/5.429/7.996 | 4.169/4.473/5.690/8.227 | 7.732/8.017/8.259/12.051 |
| C3 | 4.053/4.441/6.093/11.523 | 0.063/0.104/0.170/0.242 | 4.170/4.551/6.208/11.594 | 11.659/12.098/15.863/19.991 |
| D3 | 3.967/4.403/7.936/8.319 | 0.058/0.105/0.183/0.396 | 4.175/4.628/8.163/8.580 | 11.728/12.462/16.080/16.632 |
| A3 | 3.971/4.353/6.165/8.241 | 4.224/4.788/8.164/8.656 | 8.330/9.251/12.562/13.265 | 11.680/12.090/15.885/16.023 |
| A4 | 0.206/0.295/0.340/0.545 | 3.829/5.334/7.953/8.271 | 4.168/5.646/8.306/8.679 | 7.670/8.082/11.834/12.117 |
| D4 | 3.958/4.331/6.658/8.477 | 0.059/0.135/0.197/0.276 | 4.172/4.548/6.725/8.696 | 11.670/12.045/15.888/16.207 |
| C4 | 4.051/4.405/5.327/8.295 | 0.063/0.107/0.177/0.291 | 4.162/4.524/5.439/8.418 | 11.729/12.089/15.590/16.297 |
| B4 | 0.241/0.324/0.385/0.506 | 3.876/4.357/7.925/12.169 | 4.166/4.601/8.265/12.470 | 7.624/8.069/11.774/15.712 |

| Run | Advance-interval | Sync | Render | Presentation-interval |
| --- | --- | --- | --- | --- |
| A0 | 8.337/8.798/12.287/12.729 | 0.022/0.036/0.044/0.050 | 0.092/0.130/0.154/0.188 | 8.333/8.335/12.500/12.501 |
| D0 | 4.163/4.490/5.632/8.622 | 0.024/0.048/0.076/0.136 | 0.085/0.132/0.153/0.358 | 4.167/4.168/4.169/8.335 |
| C0 | 4.170/4.540/6.068/8.236 | 0.004/0.006/0.008/0.069 | 0.041/0.063/0.097/0.241 | 4.167/4.168/4.169/8.334 |
| B0 | 4.169/4.628/7.948/8.514 | 0.004/0.006/0.009/0.025 | 0.039/0.059/0.078/0.216 | 4.167/4.168/8.333/8.335 |
| D1 | 4.164/4.525/5.752/8.721 | 0.025/0.046/0.060/0.096 | 0.088/0.127/0.151/0.231 | 4.167/4.168/4.169/8.334 |
| A1 | 4.165/5.516/6.857/8.692 | 0.023/0.043/0.070/0.115 | 0.086/0.126/0.157/0.292 | 4.167/4.168/8.333/8.335 |
| B1 | 4.170/4.647/7.200/12.231 | 0.004/0.005/0.008/0.029 | 0.040/0.057/0.074/0.226 | 4.167/4.168/8.333/12.500 |
| C1 | 4.181/4.726/8.121/12.168 | 0.004/0.006/0.009/0.028 | 0.040/0.063/0.079/0.213 | 4.167/4.168/8.334/12.501 |
| C2 | 4.165/4.573/6.161/8.456 | 0.004/0.006/0.009/0.018 | 0.041/0.065/0.089/0.145 | 4.167/4.168/4.169/8.335 |
| B2 | 4.174/4.696/6.685/8.475 | 0.004/0.005/0.009/0.101 | 0.039/0.055/0.073/0.188 | 4.167/4.169/8.333/8.335 |
| A2 | 8.337/8.740/12.118/12.684 | 0.023/0.037/0.057/0.119 | 0.095/0.133/0.156/0.276 | 8.333/8.335/12.499/12.502 |
| D2 | 4.161/4.539/5.973/8.743 | 0.024/0.047/0.063/0.092 | 0.088/0.122/0.143/0.166 | 4.167/4.168/4.169/8.335 |
| B3 | 4.174/4.514/5.673/8.227 | 0.004/0.006/0.007/0.031 | 0.042/0.057/0.066/0.091 | 4.167/4.168/4.169/8.334 |
| C3 | 4.172/4.573/6.150/11.613 | 0.004/0.005/0.008/0.036 | 0.041/0.062/0.081/0.147 | 4.167/4.168/4.174/12.500 |
| D3 | 4.169/4.606/8.172/8.556 | 0.025/0.045/0.069/0.129 | 0.088/0.133/0.160/0.334 | 4.167/4.169/8.333/8.335 |
| A3 | 8.336/8.910/12.553/12.786 | 0.022/0.037/0.045/0.150 | 0.088/0.142/0.169/0.241 | 8.333/8.335/12.501/12.502 |
| A4 | 4.175/5.858/8.356/9.355 | 0.023/0.043/0.060/0.130 | 0.082/0.124/0.155/0.290 | 4.167/4.169/8.334/8.335 |
| D4 | 4.165/4.550/6.727/8.709 | 0.024/0.046/0.064/0.108 | 0.089/0.131/0.157/0.188 | 4.167/4.168/8.332/8.335 |
| C4 | 4.161/4.534/5.427/8.411 | 0.004/0.006/0.008/0.027 | 0.040/0.064/0.078/0.210 | 4.167/4.168/4.169/8.334 |
| B4 | 4.171/4.645/8.248/12.430 | 0.004/0.006/0.009/0.023 | 0.041/0.060/0.074/0.098 | 4.167/4.168/8.334/12.502 |

## M5.3 Vulkan frame pacing isolation — 2026-12-21

**Offline evidence only. M5.1 remains failed.** The [M5.3 procedure](m5.3.md)
replayed pilot-01 and confirm-a/b/c-01. Two independent analyses produced
byte-identical JSON for 80 measurements. Recomputed both compliance fractions
for every run from the interval counts. No missing or discarded motion feedback.

### Qt 6.12.0 Vulkan on NVIDIA GeForce RTX 4080 Laptop GPU

Swap and submission-to-presentation latency are p50/p95/p99/max in ms.
Gaps count sequence deltas above one. The last two columns count timestamp
violations independently among N − 1 intervals. Full per-run distributions,
segment starts and following-frame groups are reproducible with `--frames`.

| Run | N shown | Short swaps | Swap | Latency | Gaps | >1.1 | >2 |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| A0 | 596 | 0 | 3.970/4.312/5.921/8.077 | 11.638/12.004/15.444/16.117 | 595 | 595 | 278 |
| A1 | 593 | 1 | 3.955/4.349/6.092/8.126 | 11.623/12.152/15.880/16.313 | 592 | 592 | 282 |
| A2 | 1181 | 1181 | 0.207/0.292/0.332/0.500 | 7.645/8.044/11.727/12.112 | 19 | 19 | 9 |
| A3 | 596 | 1 | 3.958/4.387/5.781/8.065 | 11.684/12.148/15.743/16.254 | 595 | 595 | 273 |
| A4 | 593 | 1 | 3.963/4.364/6.268/8.191 | 11.635/12.068/15.970/16.155 | 592 | 592 | 277 |
| B0 | 1191 | 1191 | 0.233/0.319/0.385/0.551 | 7.700/8.026/8.431/11.929 | 9 | 9 | 4 |
| B1 | 1196 | 1196 | 0.209/0.312/0.382/0.476 | 7.722/8.060/8.207/12.059 | 4 | 4 | 2 |
| B2 | 1196 | 1196 | 0.246/0.336/0.427/0.555 | 7.609/7.985/8.164/12.038 | 4 | 4 | 2 |
| B3 | 1180 | 1180 | 0.239/0.347/0.437/0.548 | 7.607/8.056/11.649/12.137 | 20 | 20 | 13 |
| B4 | 1185 | 1185 | 0.231/0.315/0.372/0.487 | 7.698/8.022/11.677/12.035 | 15 | 15 | 9 |
| C0 | 1194 | 0 | 4.047/4.373/5.406/8.245 | 11.727/12.162/15.670/16.230 | 7 | 7 | 1 |
| C1 | 1185 | 0 | 4.051/4.449/6.655/8.630 | 11.682/12.150/15.879/16.077 | 15 | 15 | 7 |
| C2 | 1190 | 0 | 4.058/4.389/5.311/12.154 | 11.624/12.150/15.800/19.781 | 9 | 9 | 6 |
| C3 | 1191 | 0 | 4.050/4.444/5.990/8.324 | 11.758/12.177/15.677/16.336 | 9 | 9 | 5 |
| C4 | 1186 | 0 | 4.046/4.465/7.679/8.621 | 11.612/12.011/15.870/16.241 | 14 | 14 | 4 |
| D0 | 1190 | 0 | 3.960/4.338/5.973/8.141 | 11.662/12.127/15.846/16.101 | 10 | 10 | 7 |
| D1 | 1187 | 1 | 3.947/4.310/6.558/8.509 | 11.706/12.074/15.854/16.191 | 13 | 13 | 7 |
| D2 | 1192 | 2 | 3.951/4.283/5.707/8.332 | 11.636/12.011/15.559/18.301 | 8 | 8 | 5 |
| D3 | 1172 | 3 | 3.965/4.523/8.097/8.436 | 11.715/13.922/16.052/16.420 | 28 | 28 | 14 |
| D4 | 1178 | 2 | 3.962/4.787/8.064/8.478 | 11.703/12.292/16.023/16.308 | 22 | 22 | 10 |

A2 stayed short throughout. Its median swap-to-next-sync was 3.841 ms
and submissions were 4.166 ms apart. The other A processes had at most
one isolated short swap each, followed the long swap with another
4.220–4.235 ms to sync and submitted every 8.339–8.346 ms (medians).
A2 passed with nine of 1,180 intervals over two periods. This supports
investigating process startup and presentation backpressure in the
swap-triggered loop. The cause of the process difference remains open.

B3 and D3 each had only two-step sequence gaps among their misses.
13/1,179 and 14/1,171 intervals respectively exceeded two periods,
leaving 98.90% and 98.80% compliant. Both passed the 1.1-period target.
The table below compares medians for consecutive versus skipped refreshes
within each dominant swap class. D3's three short swaps all preceded
consecutive refreshes and are excluded here.

| Run, class | Intervals | GUI advance interval | Next sync work | Next render work | Submission interval | Next latency |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B3 short consecutive | 1159 | 4.169 | 0.004 | 0.042 | 4.171 | 7.602 |
| B3 short skipped | 20 | 4.038 | 0.004 | 0.043 | 4.261 | 11.649 |
| C3 long consecutive | 1181 | 4.168 | 0.004 | 0.044 | 4.168 | 11.756 |
| C3 long skipped | 9 | 4.161 | 0.004 | 0.048 | 4.208 | 15.775 |
| D3 long consecutive | 1140 | 4.172 | 0.024 | 0.089 | 4.178 | 11.710 |
| D3 long skipped | 28 | 4.196 | 0.025 | 0.094 | 4.218 | 15.836 |

With similar long swaps, animated C and D synchronize almost immediately
after swap. D costs more to synchronize and render, yet both show about
one extra period of latency at gaps with little median change in those stages.
C had 7–15 gaps per process and D had 8–28. On Qt 6.8.0 Vulkan on the same
GPU those ranges were 22–40 and 24–53, with 3/5 C and 0/5 D passing versus
5/5 and 4/5 on 6.12.0. Both OpenGL versions had zero animated gaps on Intel.
The 6.12 OpenGL A0 run stayed short but failed with 121 gaps. GPU differences
confound API comparisons and short swaps alone cannot guarantee compliance.

Prioritize the paired check for startup variation and shared Vulkan latency
before choosing a correction. The signals establish neither GPU execution
time nor compositor scheduling. Reader overhead remains a candidate if
paired D repeatedly fails while C passes. No native session was launched.

### M5.3 isolated readiness

- Built and linked the Qt 6.12.0 Release pacing viewer. CMake warned about
  the optional asset downloader's missing Qt6TaskTree and private GUI headers.
- Sandbox X display connection failed in m53-smoke-01. The separate Xvfb
  run m53-smoke-02 completed all 16 attempts outside the sandbox, including
  A–D on Qt 6.12.0 Vulkan. Final replay matched. Xvfb supplies no native timing.
- Passed 25 qualification and five desktop tests, Ruff lint and format,
  `task check` (99 tests), storage and whitespace checks. Retained 82 MiB
  under ignored build/m52 including m53-analysis-01/frames.json, plus
  1.9 MiB for the 6.12.0 pacing driver.
- Ready for one separately authorized 5–6 minute idle session. No retry,
  renderer change or requalification is authorized.

## M5.2 frame pacing diagnosis — 2026-12-21

**M5.2 diagnostic matrix complete. M5.1 remains failed.** See the
[final comparison](#final-m52-comparison) for all four sessions.

### Pilot setup

The owner authorized one native
[diagnostic session](m5.2.md) on 2026-12-21. Qt 6.12.0 Release used
OpenGL on Intel RPL-S (Mesa 26.3.2), the 100 KiB fixture and focused
eDP-1 at 2560 × 1600, 125% scale and 240.001 Hz. All 32 attempts
completed in the approved rotation without retries. Replay reproduced
the ignored `build/m52/pilot-01/report.json` and comparison succeeded.

### Native pilot measurements

Excluding four protocol preflights and eight warmups, all swap-triggered
runs failed (A reader, B rectangle). All continuous animation runs passed
(C rectangle, D reader). Compliance gives the percentages of presentation
intervals within 1.1 and two refresh periods, requiring at least 95% and
99% respectively. Only B0, B1, B3 and B4 passed just the first threshold.
Frames count presentations. Deltas count sequence steps of one/two/three
refreshes. All runs had zero discards, missing feedback, coalesced ticks
and stalls over 100 ms. All reader runs had zero resident preparations,
paints and uploads, consistent with M5.1.

Times are p50/p95 milliseconds. GUI spans advancement to request, wait
spans request to sync start, sync covers synchronization and render spans
render start to submission. Swap spans submission to swap, next spans
swap to the following sync start and interval measures presentation spacing.
Scheduling can overlap a pending swap, so these durations are not additive.

| Run | Frames | Deltas | Compliance (%) | GUI | Wait | Sync | Render | Swap | Next | Interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A0 | 1048 | 926/90/31 | 88.44/92.17 | 0.008/0.018 | 3.681/7.925 | 0.026/0.047 | 0.097/0.184 | 0.249/0.350 | 3.804/8.070 | 4.167/8.335 |
| A1 | 600 | 0/599/0 | 0.00/54.42 | 0.013/0.019 | 4.011/4.327 | 0.025/0.042 | 0.087/0.129 | 3.951/4.275 | 4.240/4.566 | 8.333/8.335 |
| A2 | 600 | 0/599/0 | 0.00/53.76 | 0.013/0.020 | 4.020/4.312 | 0.024/0.040 | 0.084/0.129 | 3.948/4.274 | 4.232/4.554 | 8.333/8.335 |
| A3 | 600 | 0/599/0 | 0.00/52.92 | 0.014/0.020 | 4.007/4.290 | 0.024/0.038 | 0.085/0.130 | 3.942/4.262 | 4.249/4.506 | 8.333/8.335 |
| A4 | 600 | 0/599/0 | 0.00/55.76 | 0.013/0.019 | 4.012/4.283 | 0.024/0.037 | 0.088/0.127 | 3.958/4.218 | 4.220/4.490 | 8.333/8.335 |
| B0 | 1142 | 1093/38/10 | 95.79/97.11 | 0.004/0.009 | 3.942/5.467 | 0.004/0.006 | 0.027/0.089 | 0.180/0.265 | 3.974/5.537 | 4.167/4.169 |
| B1 | 1137 | 1084/41/11 | 95.42/97.27 | 0.005/0.010 | 3.906/5.666 | 0.004/0.007 | 0.030/0.103 | 0.206/0.280 | 3.948/5.734 | 4.167/4.169 |
| B2 | 1134 | 1069/62/2 | 94.35/97.00 | 0.006/0.010 | 3.883/6.074 | 0.004/0.006 | 0.030/0.093 | 0.214/0.285 | 3.930/6.097 | 4.167/8.332 |
| B3 | 1158 | 1117/38/2 | 96.54/97.75 | 0.002/0.010 | 3.923/5.153 | 0.004/0.006 | 0.029/0.091 | 0.209/0.276 | 3.957/5.274 | 4.167/4.169 |
| B4 | 1147 | 1094/50/2 | 95.46/97.47 | 0.006/0.010 | 3.888/5.322 | 0.004/0.006 | 0.030/0.094 | 0.215/0.276 | 3.926/5.374 | 4.167/4.169 |
| C0 | 1200 | 1199/0/0 | 100.00/100.00 | 0.007/0.011 | 4.086/4.382 | 0.004/0.006 | 0.029/0.100 | 4.068/4.356 | 0.031/0.186 | 4.167/4.168 |
| C1 | 1200 | 1199/0/0 | 100.00/100.00 | 0.006/0.010 | 4.098/4.365 | 0.004/0.006 | 0.029/0.084 | 4.075/4.347 | 0.030/0.165 | 4.167/4.169 |
| C2 | 1200 | 1199/0/0 | 100.00/100.00 | 0.007/0.011 | 4.077/4.383 | 0.004/0.006 | 0.030/0.094 | 4.059/4.346 | 0.035/0.186 | 4.167/4.168 |
| C3 | 1200 | 1199/0/0 | 100.00/100.00 | 0.006/0.010 | 4.106/4.385 | 0.004/0.006 | 0.029/0.088 | 4.071/4.353 | 0.030/0.184 | 4.167/4.168 |
| C4 | 1200 | 1199/0/0 | 100.00/100.00 | 0.006/0.010 | 4.102/4.380 | 0.004/0.006 | 0.029/0.090 | 4.066/4.364 | 0.030/0.174 | 4.167/4.168 |
| D0 | 1200 | 1199/0/0 | 100.00/100.00 | 0.011/0.017 | 4.051/4.363 | 0.027/0.049 | 0.099/0.186 | 3.907/4.215 | 0.037/0.230 | 4.167/4.168 |
| D1 | 1201 | 1200/0/0 | 100.00/100.00 | 0.011/0.017 | 4.045/4.373 | 0.026/0.046 | 0.096/0.190 | 3.932/4.250 | 0.034/0.207 | 4.167/4.168 |
| D2 | 1200 | 1199/0/0 | 100.00/100.00 | 0.012/0.017 | 4.038/4.357 | 0.026/0.045 | 0.097/0.186 | 3.901/4.214 | 0.072/0.250 | 4.167/4.168 |
| D3 | 1200 | 1199/0/0 | 100.00/100.00 | 0.011/0.017 | 4.049/4.350 | 0.024/0.046 | 0.094/0.184 | 3.916/4.228 | 0.055/0.239 | 4.167/4.168 |
| D4 | 1200 | 1199/0/0 | 100.00/100.00 | 0.013/0.019 | 4.036/4.338 | 0.027/0.045 | 0.100/0.183 | 3.900/4.179 | 0.075/0.259 | 4.167/4.168 |

### Preliminary finding

Investigate the qualification loop first. A1–A4 reproduced the 600-frame
pattern in nine of ten retained runs below. A0 resembled retained run 3
with a short swap and intermittent missed refreshes. The rectangle also
missed refreshes under swap scheduling. Two-step intervals near the exact
two-period cutoff can fall on either side due to timestamp precision.
The sequence counts independently confirm the missed refreshes.

With animation, median swap to next sync fell from 3.804–4.249 ms in A
to 0.034–0.075 ms in D, despite similar reader sync and rendering costs.
Both animated modes presented every refresh. This points to the timing
of the next update and shows the reader and presentation path can sustain
240 Hz here. The pilot cannot isolate the precise Qt or compositor wait
or establish behavior on other configurations.

### Confirmation A — Qt 6.8.0 OpenGL — 2026-12-21

The approved single native session completed all 32 attempts in the
scheduled rotation without retries. The focused eDP-1 display was
2560 × 1600 at 125% and 240.001 Hz. The 100 KiB workload and thresholds
were unchanged. Replay of the ignored `build/m52/confirm-a-01/report.json`
and comparison with `pilot-01` succeeded. Both sessions reported Intel
Mesa Intel(R) Graphics (RPL-S), OpenGL 4.6 Compatibility Profile,
Mesa 26.3.2-arch1.2.

After four protocol preflights and eight warmups, A and B each failed
all five measurements. Only B0 and B1 met the 95% criterion and neither
met the 99% criterion. C and D each passed all five. As in the pilot,
there were no discards, missing feedback, coalesced ticks or stalls over
100 ms, and reader resident preparations, paints and uploads stayed at
zero. The columns and p50/p95 units match the pilot above.

| Run | Frames | Deltas | Compliance (%) | GUI | Wait | Sync | Render | Swap | Next | Interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A0 | 600 | 0/599/0 | 0.00/53.09 | 0.011/0.016 | 4.031/4.331 | 0.025/0.042 | 0.121/0.210 | 3.898/4.249 | 4.239/4.534 | 8.333/8.335 |
| A1 | 600 | 0/599/0 | 0.00/52.92 | 0.012/0.017 | 3.998/4.268 | 0.026/0.043 | 0.091/0.136 | 3.958/4.240 | 4.226/4.511 | 8.333/8.335 |
| A2 | 600 | 0/599/0 | 0.00/54.42 | 0.012/0.017 | 4.004/4.291 | 0.024/0.040 | 0.085/0.129 | 3.952/4.303 | 4.216/4.503 | 8.333/8.335 |
| A3 | 599 | 0/598/0 | 0.00/53.51 | 0.012/0.016 | 4.020/4.302 | 0.026/0.042 | 0.125/0.220 | 3.906/4.207 | 4.233/4.531 | 8.333/8.335 |
| A4 | 600 | 0/599/0 | 0.00/52.42 | 0.011/0.016 | 3.989/4.281 | 0.024/0.039 | 0.082/0.129 | 3.971/4.270 | 4.217/4.520 | 8.333/8.335 |
| B0 | 1153 | 1114/30/8 | 96.70/98.09 | 0.003/0.006 | 3.922/4.581 | 0.005/0.008 | 0.030/0.086 | 0.193/0.267 | 3.960/4.632 | 4.167/4.169 |
| B1 | 1160 | 1125/28/6 | 97.07/97.93 | 0.004/0.006 | 3.920/4.492 | 0.005/0.008 | 0.028/0.089 | 0.182/0.268 | 3.965/4.535 | 4.167/4.168 |
| B2 | 1103 | 1036/35/31 | 94.01/95.74 | 0.004/0.007 | 3.893/6.519 | 0.005/0.008 | 0.031/0.096 | 0.206/0.287 | 3.939/6.551 | 4.167/8.333 |
| B3 | 1092 | 1013/48/30 | 92.85/94.32 | 0.004/0.006 | 3.900/8.050 | 0.005/0.008 | 0.032/0.083 | 0.210/0.284 | 3.940/8.139 | 4.167/8.334 |
| B4 | 1096 | 1013/61/21 | 92.51/95.25 | 0.004/0.006 | 3.925/8.005 | 0.005/0.008 | 0.031/0.079 | 0.199/0.280 | 3.969/8.039 | 4.167/8.333 |
| C0 | 1199 | 1198/0/0 | 100.00/100.00 | 0.003/0.006 | 4.118/4.399 | 0.005/0.007 | 0.030/0.080 | 4.080/4.364 | 0.026/0.156 | 4.167/4.168 |
| C1 | 1199 | 1198/0/0 | 100.00/100.00 | 0.004/0.007 | 4.095/4.409 | 0.005/0.007 | 0.030/0.089 | 4.060/4.372 | 0.028/0.180 | 4.167/4.168 |
| C2 | 1200 | 1199/0/0 | 100.00/100.00 | 0.001/0.005 | 4.130/4.420 | 0.005/0.007 | 0.030/0.097 | 4.088/4.376 | 0.025/0.105 | 4.167/4.168 |
| C3 | 1200 | 1199/0/0 | 100.00/100.00 | 0.004/0.006 | 4.106/4.395 | 0.005/0.007 | 0.030/0.090 | 4.077/4.360 | 0.026/0.177 | 4.167/4.168 |
| C4 | 1200 | 1199/0/0 | 100.00/100.00 | 0.004/0.007 | 4.089/4.417 | 0.005/0.007 | 0.030/0.097 | 4.067/4.410 | 0.027/0.170 | 4.167/4.168 |
| D0 | 1200 | 1199/0/0 | 100.00/100.00 | 0.011/0.016 | 4.036/4.383 | 0.028/0.052 | 0.097/0.197 | 3.904/4.236 | 0.051/0.240 | 4.167/4.168 |
| D1 | 1200 | 1199/0/0 | 100.00/100.00 | 0.010/0.015 | 4.049/4.355 | 0.025/0.047 | 0.095/0.178 | 3.926/4.225 | 0.040/0.221 | 4.167/4.168 |
| D2 | 1200 | 1199/0/0 | 100.00/100.00 | 0.010/0.015 | 4.053/4.359 | 0.025/0.044 | 0.096/0.173 | 3.922/4.216 | 0.057/0.226 | 4.167/4.168 |
| D3 | 1200 | 1199/0/0 | 100.00/100.00 | 0.009/0.015 | 4.059/4.333 | 0.026/0.045 | 0.097/0.176 | 3.924/4.202 | 0.037/0.216 | 4.167/4.168 |
| D4 | 1200 | 1199/0/0 | 100.00/100.00 | 0.009/0.015 | 4.059/4.353 | 0.025/0.044 | 0.098/0.173 | 3.919/4.219 | 0.045/0.249 | 4.167/4.168 |

### Preliminary comparison across OpenGL sessions

All 20 verdicts matched the corresponding Qt 6.12.0 runs.

- A presented every second refresh in all five runs (599–600 frames).
  This reproduced pilot A1–A4. The pilot A0 short median swap (0.249 ms,
  1,048 frames) did not recur. The two-period compliance varied despite
  uniform sequence steps, consistent with the cutoff sensitivity above.
- B varied more on Qt 6.8.0 (1,092–1,160 frames versus 1,134–1,158).
  B2–B4 had 21–31 three-step intervals each versus 6–8 in B0–B1.
  Median swap to next sync stayed near 3.95 ms on both versions, but
  p95 reached 8.139 ms versus 6.097 ms in the pilot.
- C and D presented every refresh (1,199–1,200 frames versus 1,200–1,201).
  Median swap to next sync fell to 0.025–0.028 ms in C and 0.037–0.057 ms
  in D, compared with 0.030–0.035 and 0.034–0.075 ms in the pilot.
  Both versions had 4.167 ms median animated presentation intervals.
- Across both versions, GUI p95 stayed at or below 0.020 ms. In D,
  median request to sync was 4.036–4.059 ms, sync 0.024–0.028 ms,
  rendering 0.094–0.100 ms and swap 3.900–3.932 ms. The large change
  from A was the delay after swap (4.216–4.239 ms median in Qt 6.8.0 A).

The same scheduling effect in both workloads and Qt versions strengthens
the evidence for a qualification scheduling problem. One OpenGL session
per version on one desktop cannot locate the wait within Qt or the
compositor, explain run variability or predict Vulkan behavior.
Both Vulkan confirmations require separate authorization. Defer any
corrective proposal until all four configurations have been evaluated.
M5.1 remains failed pending separate approval of a correction and
successful requalification.

### Confirmation B — Qt 6.8.0 Vulkan — 2026-12-21

The owner approved one native Release session with the 100 KiB fixture.
Focused eDP-1 ran at 2560 × 1600, 125% scale and 240.001 Hz. All 32
attempts used the NVIDIA GeForce RTX 4080 Laptop GPU and exited cleanly
in the approved rotation without retries. Replay reproduced the ignored
`build/m52/confirm-b-01/report.json`. Comparison with `pilot-01` and
`confirm-a-01` succeeded.

**Only C0, C2 and C3 passed.** Excluding four protocol preflights and
eight warmups, A and B each passed 0/5, C passed 3/5 and D passed 0/5.
Every failure missed the 99% two-period requirement. A0–A4 and B3 also
missed the 95% requirement within 1.1 periods. The pilot definitions
and p50/p95 units apply, with a fourth delta count for four-refresh gaps.

| Run | Frames | Deltas | Compliance (%) | GUI | Wait | Sync | Render | Swap | Next | Interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A0 | 579 | 0/537/39/2 | 0.00/53.63 | 0.010/0.015 | 4.028/5.996 | 0.022/0.034 | 0.087/0.129 | 3.965/6.041 | 4.243/6.186 | 8.333/12.500 |
| A1 | 575 | 0/523/51/0 | 0.00/48.26 | 0.010/0.015 | 4.011/6.067 | 0.023/0.035 | 0.089/0.126 | 3.981/6.041 | 4.236/6.297 | 8.334/12.500 |
| A2 | 576 | 0/527/47/1 | 0.00/50.78 | 0.010/0.015 | 4.005/6.026 | 0.023/0.040 | 0.089/0.139 | 3.976/5.997 | 4.233/6.315 | 8.333/12.500 |
| A3 | 578 | 0/536/38/3 | 0.00/52.69 | 0.010/0.016 | 4.019/5.787 | 0.023/0.036 | 0.088/0.131 | 3.972/5.908 | 4.227/6.044 | 8.333/12.500 |
| A4 | 579 | 0/537/39/2 | 0.00/52.42 | 0.011/0.017 | 4.028/6.117 | 0.023/0.038 | 0.088/0.132 | 3.963/5.660 | 4.249/6.346 | 8.333/12.500 |
| B0 | 1162 | 1122/39/0/0 | 96.64/98.71 | 0.004/0.007 | 3.871/5.683 | 0.005/0.007 | 0.038/0.056 | 0.226/0.312 | 3.920/5.711 | 4.167/4.169 |
| B1 | 1164 | 1127/36/0/0 | 96.90/98.02 | 0.004/0.007 | 3.850/5.388 | 0.005/0.007 | 0.039/0.054 | 0.232/0.309 | 3.888/5.408 | 4.167/4.169 |
| B2 | 1148 | 1096/49/2/0 | 95.55/97.91 | 0.002/0.006 | 3.896/6.108 | 0.005/0.006 | 0.037/0.052 | 0.208/0.298 | 3.930/6.151 | 4.167/4.169 |
| B3 | 1135 | 1074/55/5/0 | 94.71/97.35 | 0.002/0.006 | 3.863/6.258 | 0.005/0.007 | 0.040/0.059 | 0.232/0.321 | 3.903/6.316 | 4.167/8.332 |
| B4 | 1163 | 1128/31/3/0 | 97.07/98.28 | 0.001/0.006 | 3.889/4.939 | 0.005/0.007 | 0.037/0.055 | 0.218/0.312 | 3.922/4.958 | 4.167/4.169 |
| C0 | 1171 | 1141/29/0/0 | 97.52/99.06 | 0.004/0.006 | 4.108/4.738 | 0.005/0.007 | 0.043/0.064 | 4.040/4.622 | 0.076/0.119 | 4.167/4.169 |
| C1 | 1156 | 1115/37/3/0 | 96.54/98.10 | 0.004/0.007 | 4.102/5.807 | 0.005/0.007 | 0.043/0.064 | 4.054/5.788 | 0.078/0.121 | 4.167/4.169 |
| C2 | 1167 | 1133/33/0/0 | 97.17/99.23 | 0.004/0.007 | 4.109/5.699 | 0.005/0.007 | 0.039/0.060 | 4.050/5.647 | 0.075/0.128 | 4.167/4.168 |
| C3 | 1178 | 1155/22/0/0 | 98.13/99.49 | 0.004/0.007 | 4.089/4.548 | 0.004/0.007 | 0.039/0.059 | 4.041/4.483 | 0.076/0.132 | 4.167/4.168 |
| C4 | 1169 | 1140/26/2/0 | 97.60/98.72 | 0.004/0.006 | 4.106/4.716 | 0.005/0.008 | 0.043/0.065 | 4.040/4.629 | 0.078/0.125 | 4.167/4.168 |
| D0 | 1155 | 1115/34/5/0 | 96.62/98.18 | 0.009/0.016 | 4.058/6.014 | 0.025/0.046 | 0.085/0.129 | 3.950/5.920 | 0.073/0.167 | 4.167/4.169 |
| D1 | 1146 | 1092/52/1/0 | 95.37/97.99 | 0.009/0.015 | 4.078/6.170 | 0.026/0.047 | 0.089/0.129 | 3.957/6.082 | 0.074/0.131 | 4.167/4.169 |
| D2 | 1175 | 1150/24/0/0 | 97.96/98.98 | 0.009/0.015 | 4.069/4.671 | 0.024/0.046 | 0.083/0.125 | 3.961/4.600 | 0.071/0.137 | 4.167/4.168 |
| D3 | 1163 | 1126/35/1/0 | 96.90/98.19 | 0.009/0.014 | 4.073/4.618 | 0.025/0.046 | 0.088/0.128 | 3.950/4.507 | 0.071/0.138 | 4.167/4.169 |
| D4 | 1146 | 1092/52/1/0 | 95.37/97.64 | 0.008/0.015 | 4.080/6.134 | 0.025/0.048 | 0.086/0.123 | 3.965/6.044 | 0.069/0.124 | 4.167/4.169 |

### Preliminary comparison across three native sessions

Across all 60 measurements, there were no discards, missing feedback,
coalesced ticks or stalls over 100 ms. All reader measurements recorded
zero resident preparations, paints and uploads.

- A and B failed in all three sessions. Vulkan A presented 575–579 frames,
  fewer than any OpenGL A run. Each had 38–51 three-refresh gaps and up
  to three four-refresh gaps. Vulkan B overlapped the OpenGL frame ranges
  but had only 0–5 three-refresh gaps per run. Even B0 and B1 missed the
  two-period target despite having no gaps longer than two sequence steps.
- Animation removed most of the post-swap delay on Vulkan. Median swap
  to next sync fell from 4.227–4.249 ms in A to 0.069–0.074 ms in D and
  from 3.888–3.930 ms in B to 0.075–0.078 ms in C. As on OpenGL, both
  animated modes had 4.167 ms median presentation intervals.
- Both OpenGL sessions passed every C and D run with one-step deltas only
  and 1,199–1,201 frames. Vulkan C presented 1,156–1,178 frames and D
  1,146–1,175. All ten had two-step gaps. Presentation p99 rose from
  4.168–4.169 ms to 8.333–8.335 ms. Near the two-period cutoff, timestamp
  precision matters. D2 reached 98.98% with 24 two-step gaps and no
  longer gaps.
- Animated GUI, sync and render p95 stayed below 0.020, 0.053 and
  0.200 ms respectively across all sessions. Vulkan animated request
  to sync and submission to swap p95 reached 6.170 and 6.082 ms versus
  4.420 and 4.410 ms on OpenGL. These signals cannot locate the delay
  in GPU execution or compositor scheduling.

The scheduling effect extends to Vulkan, but eliminating the median
delay did not reliably restore 240 Hz presentation. Rectangle failures
show that misses can occur without the reader. The reader's five failures
leave a possible additional workload effect unresolved. Both OpenGL
sessions used Intel RPL-S with Mesa 26.3.2, so the API change is confounded
with GPU and driver changes.

### Confirmation C — Qt 6.12.0 Vulkan — 2026-12-21

The owner approved one native Release session with the 100 KiB fixture.
Focused eDP-1 ran at 2560 × 1600, 125% scale and 240.001 Hz. Vulkan
enumerated only the NVIDIA GeForce RTX 4080 Laptop GPU (driver 620.85.02).
All 32 attempts used that GPU and exited cleanly in the approved rotation
without retries or compositor warnings. Offline replay reproduced
`build/m52/confirm-c-01/report.json`. Comparison with the other three
sessions succeeded. Raw evidence remains under ignored `build/m52/`.

**14 of 20 measurements passed.** A0, A1, A3 and A4 missed both targets.
B3 and D3 missed only the two-period target. Of 20 and 28 two-step gaps
respectively, 13 and 14 exceeded 8.333298 ms. Neither run had a longer
sequence gap. The timestamp threshold still applies.

The pilot column definitions apply. Times here are p50/p95/p99 in ms.
Deltas count one/two/three/four refresh steps.

| Run | Frames | Deltas | Compliance (%) | GUI | Wait | Sync | Render | Swap | Next | Interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A0 | 596 | 0/587/8/0 | 0.00/53.28 | 0.013/0.019/0.026 | 4.002/4.369/5.755 | 0.023/0.035/0.048 | 0.092/0.131/0.157 | 3.970/4.312/5.921 | 4.220/4.540/5.938 | 8.333/8.335/12.500 |
| A1 | 593 | 0/577/15/0 | 0.00/52.36 | 0.013/0.019/0.024 | 4.000/4.432/7.927 | 0.023/0.037/0.045 | 0.092/0.138/0.166 | 3.955/4.349/6.092 | 4.230/4.621/8.156 | 8.333/8.335/12.501 |
| A2 | 1181 | 1161/19/0/0 | 98.39/99.24 | 0.006/0.015/0.020 | 3.601/4.218/7.035 | 0.023/0.041/0.060 | 0.083/0.124/0.144 | 0.207/0.292/0.332 | 3.841/4.296/7.847 | 4.167/4.168/8.333 |
| A3 | 596 | 0/585/10/0 | 0.00/54.12 | 0.012/0.020/0.024 | 4.033/4.515/5.743 | 0.022/0.036/0.047 | 0.088/0.139/0.168 | 3.958/4.387/5.781 | 4.235/4.744/6.066 | 8.333/8.335/12.500 |
| A4 | 593 | 0/577/15/0 | 0.00/53.21 | 0.012/0.019/0.025 | 4.026/4.456/8.045 | 0.022/0.038/0.048 | 0.090/0.133/0.174 | 3.963/4.364/6.268 | 4.235/4.677/8.287 | 8.333/8.335/12.501 |
| B0 | 1191 | 1181/9/0/0 | 99.24/99.66 | 0.004/0.010/0.013 | 3.858/4.246/5.810 | 0.004/0.005/0.008 | 0.039/0.054/0.070 | 0.233/0.319/0.385 | 3.900/4.276/5.824 | 4.167/4.168/4.169 |
| B1 | 1196 | 1191/4/0/0 | 99.67/99.83 | 0.006/0.011/0.014 | 3.874/4.248/4.511 | 0.003/0.006/0.009 | 0.036/0.058/0.072 | 0.209/0.312/0.382 | 3.920/4.293/4.603 | 4.167/4.168/4.169 |
| B2 | 1196 | 1191/4/0/0 | 99.67/99.83 | 0.006/0.011/0.015 | 3.821/4.191/4.483 | 0.004/0.006/0.009 | 0.042/0.061/0.073 | 0.246/0.336/0.427 | 3.877/4.235/4.553 | 4.167/4.168/4.169 |
| B3 | 1180 | 1159/20/0/0 | 98.30/98.90 | 0.006/0.011/0.016 | 3.826/4.268/6.489 | 0.004/0.006/0.012 | 0.042/0.062/0.077 | 0.239/0.347/0.437 | 3.883/4.306/6.577 | 4.167/4.168/8.334 |
| B4 | 1185 | 1169/15/0/0 | 98.73/99.24 | 0.001/0.010/0.014 | 3.867/4.264/6.303 | 0.004/0.005/0.007 | 0.039/0.053/0.062 | 0.231/0.315/0.372 | 3.896/4.286/6.315 | 4.167/4.168/8.333 |
| C0 | 1194 | 1186/7/0/0 | 99.41/99.92 | 0.006/0.010/0.015 | 4.103/4.429/5.525 | 0.004/0.006/0.010 | 0.043/0.063/0.077 | 4.047/4.373/5.406 | 0.063/0.104/0.157 | 4.167/4.168/4.169 |
| C1 | 1185 | 1169/15/0/0 | 98.73/99.41 | 0.006/0.010/0.015 | 4.086/4.508/6.678 | 0.003/0.006/0.007 | 0.039/0.062/0.082 | 4.051/4.449/6.655 | 0.063/0.111/0.209 | 4.167/4.168/8.332 |
| C2 | 1190 | 1180/8/1/0 | 99.24/99.50 | 0.005/0.010/0.013 | 4.105/4.443/5.409 | 0.004/0.006/0.009 | 0.041/0.064/0.080 | 4.058/4.389/5.311 | 0.063/0.105/0.207 | 4.167/4.168/4.169 |
| C3 | 1191 | 1181/9/0/0 | 99.24/99.58 | 0.006/0.009/0.012 | 4.103/4.510/6.014 | 0.004/0.006/0.008 | 0.044/0.062/0.078 | 4.050/4.444/5.990 | 0.064/0.105/0.153 | 4.167/4.168/4.169 |
| C4 | 1186 | 1171/14/0/0 | 98.82/99.66 | 0.006/0.010/0.016 | 4.096/4.514/7.671 | 0.004/0.005/0.007 | 0.043/0.058/0.072 | 4.046/4.465/7.679 | 0.064/0.105/0.193 | 4.167/4.168/8.332 |
| D0 | 1190 | 1179/10/0/0 | 99.16/99.41 | 0.011/0.018/0.023 | 4.051/4.440/6.109 | 0.025/0.048/0.065 | 0.092/0.130/0.154 | 3.960/4.338/5.973 | 0.061/0.113/0.201 | 4.167/4.168/4.169 |
| D1 | 1187 | 1173/13/0/0 | 98.90/99.41 | 0.011/0.019/0.026 | 4.047/4.421/6.617 | 0.024/0.047/0.073 | 0.089/0.133/0.152 | 3.947/4.310/6.558 | 0.062/0.151/0.229 | 4.167/4.168/8.332 |
| D2 | 1192 | 1183/8/0/0 | 99.33/99.58 | 0.012/0.018/0.023 | 4.058/4.387/5.879 | 0.025/0.046/0.071 | 0.091/0.131/0.150 | 3.951/4.283/5.707 | 0.064/0.175/0.270 | 4.167/4.168/4.169 |
| D3 | 1172 | 1143/28/0/0 | 97.61/98.80 | 0.011/0.018/0.022 | 4.068/4.654/8.183 | 0.024/0.043/0.059 | 0.089/0.127/0.146 | 3.965/4.523/8.097 | 0.059/0.122/0.206 | 4.167/4.168/8.334 |
| D4 | 1178 | 1155/22/0/0 | 98.13/99.15 | 0.011/0.018/0.022 | 4.063/4.919/8.112 | 0.024/0.047/0.064 | 0.088/0.131/0.153 | 3.962/4.787/8.064 | 0.059/0.116/0.219 | 4.167/4.168/8.333 |

### Final M5.2 comparison

All 128 processes exited cleanly on hardware. Excluding four preflights
and eight warmups per session, each of 80 runs was checked independently
against 95% within 1.1 periods and 99% within two periods. None had
discarded frames, missing feedback, coalesced ticks or stalls over 100 ms.
All 40 reader runs had zero resident preparations, paints and uploads.

GL denotes OpenGL on Intel RPL-S and VK denotes Vulkan on NVIDIA.
A/B use swap-triggered updates and C/D use continuous animation.
A/D show the reader and B/C the rectangle. Pass counts are out of five.
Frames show the per-run range and deltas sum the five histograms.
Each timing pair gives the highest per-run p95 and highest per-run p99
in ms. These maxima can come from different runs.

| Qt/API | Mode | Pass | Frames | Deltas | GUI | Wait | Sync | Render | Swap | Next | Interval |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.8 GL | A | 0 | 599–600 | 0/2994/0/0 | 0.017/0.024 | 4.331/4.525 | 0.043/0.062 | 0.220/0.241 | 4.303/4.448 | 4.534/4.724 | 8.335/8.336 |
| 6.8 GL | B | 0 | 1092–1160 | 5301/202/96/0 | 0.007/0.010 | 8.050/12.415 | 0.008/0.015 | 0.096/0.165 | 0.287/0.357 | 8.139/12.433 | 8.334/12.501 |
| 6.8 GL | C | 5 | 1199–1200 | 5993/0/0/0 | 0.007/0.009 | 4.420/4.574 | 0.007/0.012 | 0.097/0.164 | 4.410/4.589 | 0.180/0.285 | 4.168/4.169 |
| 6.8 GL | D | 5 | 1200–1200 | 5995/0/0/0 | 0.016/0.021 | 4.383/4.525 | 0.052/0.074 | 0.197/0.232 | 4.236/4.391 | 0.249/0.322 | 4.168/4.169 |
| 6.12 GL | A | 0 | 600–1048 | 926/2486/31/0 | 0.020/0.027 | 7.925/12.000 | 0.047/0.064 | 0.184/0.218 | 4.275/4.445 | 8.070/12.299 | 8.335/12.500 |
| 6.12 GL | B | 0 | 1134–1158 | 5457/229/27/0 | 0.010/0.014 | 6.074/8.455 | 0.007/0.010 | 0.103/0.164 | 0.285/0.383 | 6.097/8.479 | 8.332/8.335 |
| 6.12 GL | C | 5 | 1200–1200 | 5995/0/0/0 | 0.011/0.017 | 4.385/4.614 | 0.006/0.012 | 0.100/0.181 | 4.364/4.610 | 0.186/0.284 | 4.169/4.169 |
| 6.12 GL | D | 5 | 1200–1201 | 5996/0/0/0 | 0.019/0.026 | 4.373/4.524 | 0.049/0.075 | 0.190/0.238 | 4.250/4.394 | 0.259/0.325 | 4.168/4.169 |
| 6.8 VK | A | 0 | 575–579 | 0/2660/214/8 | 0.017/0.023 | 6.117/8.281 | 0.040/0.050 | 0.139/0.172 | 6.041/8.165 | 6.346/8.529 | 12.500/12.502 |
| 6.8 VK | B | 0 | 1135–1164 | 5547/210/10/0 | 0.007/0.010 | 6.258/8.057 | 0.007/0.011 | 0.059/0.075 | 0.321/0.386 | 6.316/8.070 | 8.332/8.334 |
| 6.8 VK | C | 3 | 1156–1178 | 5684/147/5/0 | 0.007/0.011 | 5.807/8.121 | 0.008/0.011 | 0.065/0.080 | 5.788/8.085 | 0.132/0.212 | 4.169/8.334 |
| 6.8 VK | D | 0 | 1146–1175 | 5575/197/8/0 | 0.016/0.023 | 6.170/8.265 | 0.048/0.069 | 0.129/0.159 | 6.082/8.126 | 0.167/0.251 | 4.169/8.335 |
| 6.12 VK | A | 1 | 593–1181 | 1161/2345/48/0 | 0.020/0.026 | 4.515/8.045 | 0.041/0.060 | 0.139/0.174 | 4.387/6.268 | 4.744/8.287 | 8.335/12.501 |
| 6.12 VK | B | 4 | 1180–1196 | 5891/52/0/0 | 0.011/0.016 | 4.268/6.489 | 0.006/0.012 | 0.062/0.077 | 0.347/0.437 | 4.306/6.577 | 4.168/8.334 |
| 6.12 VK | C | 5 | 1185–1194 | 5887/53/1/0 | 0.010/0.016 | 4.514/7.671 | 0.006/0.010 | 0.064/0.082 | 4.465/7.679 | 0.111/0.209 | 4.168/8.332 |
| 6.12 VK | D | 4 | 1172–1192 | 5833/81/0/0 | 0.019/0.026 | 4.919/8.183 | 0.048/0.073 | 0.133/0.154 | 4.787/8.097 | 0.175/0.270 | 4.168/8.334 |

**Animation consistently removed the median post-swap delay.** Across
all configurations, median swap to next sync fell from 3.804–4.249 ms
in A/B to 0.025–0.078 ms in C/D. Even the highest animated p99 was
0.325 ms. Animation passed 32/40 runs versus 5/40 for swap triggering.
All 20 animated OpenGL runs presented every refresh. The API comparison
also changes GPU and driver, so it cannot isolate an API effect.

**Vulkan variability persisted on Qt 6.12.0.** On the same GPU, animated
passes rose from 3/10 to 9/10 and gaps of two or more steps fell from
357 to 135. Wait and swap p95 improved, yet both still exceeded 8 ms at
p99 in D3. One session per SDK cannot separate Qt changes from differences
in system load or presentation scheduling. These CPU timestamps cannot
attribute delays to GPU execution or the compositor.

Only Qt 6.12 Vulkan passed any swap-triggered runs. In A2, median
submission to swap was 0.207 ms versus 3.955–3.970 ms in the other
four A runs. Despite 3.841 ms to the next sync, A2 presented 1,181
frames versus 593–596. A long post-swap wait alone does not predict
failure. The time spent before swap also matters.

On both Vulkan versions the animated reader had more multi-step gaps
than the rectangle (205 versus 152 and 81 versus 54). Reader sync and
render p99 peaked at 0.073 and 0.159 ms versus 0.011 and 0.082 ms for
the rectangle. The additional work could matter near a deadline, but
rectangle failures on Qt 6.8 and small reader timings leave causality
unresolved. D3's sync and render p99 were below those of passing D2.

### Bounded corrective proposal

Subject to separate approval, isolate Qt 6.12 Vulkan first on the same
GPU, driver, display and fixture. Run five balanced A/D and B/C pairs
per comparison, alternating which schedule starts each pair. Compare
short and long submission-to-swap times against the following sync and
presentation gaps frame by frame. Compare C and D at similar swap times
to check whether reader synchronization or composition predicts misses.
Repeat the same design on Qt 6.8 only under separate authorization.

The candidate correction is continuous animation for the qualification
viewer's motion phase only. Keep the trajectory, measurement window,
feedback checks and thresholds fixed. Resolve residual Vulkan misses
before adopting it. No correction or additional session is authorized.
M5.1 remains failed pending separate approval and successful requalification.

### Independent sessions — 2026-12-21

The four 32-attempt schedules reproduced the original 128 attempts in
order. All ten pacing tests passed, including invalid arguments, interrupted
pair replay, matrix compatibility and rejection of duplicate, incompatible
and incomplete evidence. Synthetic native results exercised both pilot-only
and four-session comparisons, excluding preflights and warmups.

The retained `build/m52/smoke` report replayed exactly. The sandbox blocked
Xvfb display access on the first attempt in `build/m52/sessions-smoke-01`.
That interrupted report remains intact. Outside the sandbox, all 16 isolated
attempts in `build/m52/sessions-smoke-02` completed and replayed exactly on
Qt 6.8.0 and 6.12.0 with software OpenGL and hardware Vulkan.

All 23 qualification tests and five shared desktop tests passed.
`task check` passed 99 tests. Storage, whitespace and Ruff lint and format
checks passed. These isolated checks preceded the native pilot.

### Retained native evidence

Revalidated 100 completed measurements, excluding preflights, warmups
and the interrupted launch. All four existing protocol traces reproduced
their original attachment and commit counts. The original isolated report
also reproduced. Per-run p50, p95, p99, maxima and sequence histograms
are in ignored `build/m52/retained.json`. Repeating the analysis produced
byte-identical JSON. Original reports were read only.

For Qt 6.12.0 OpenGL at 100 KiB, times below are p50 / p95 milliseconds.
Render end is the afterRendering signal. The last column counts sequence
steps of one, two and three refreshes respectively.

| Run | Frames | Render end to swap | Swap to next render end | Sequence counts |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 600 | 3.952 / 4.208 | 4.379 / 4.643 | 0 / 599 / 0 |
| 1 | 600 | 3.959 / 4.236 | 4.365 / 4.629 | 0 / 599 / 0 |
| 2 | 600 | 3.959 / 4.245 | 4.365 / 4.671 | 0 / 599 / 0 |
| 3 | 1064 | 0.263 / 0.334 | 3.926 / 8.223 | 950 / 90 / 23 |
| 4 | 600 | 3.944 / 4.226 | 4.378 / 4.688 | 0 / 599 / 0 |
| 5 | 600 | 3.909 / 4.187 | 4.417 / 4.711 | 0 / 599 / 0 |
| 6 | 600 | 3.916 / 4.213 | 4.420 / 4.718 | 0 / 599 / 0 |
| 7 | 600 | 3.959 / 4.213 | 4.379 / 4.634 | 0 / 599 / 0 |
| 8 | 600 | 3.962 / 4.230 | 4.360 / 4.664 | 0 / 599 / 0 |
| 9 | 600 | 3.918 / 4.182 | 4.407 / 4.705 | 0 / 599 / 0 |

Across all 100 runs, median swap to next render end ranged from
3.926 to 4.439 ms, close to one 4.167 ms refresh period. Median render
end to swap ranged from 0.217 to 3.983 ms. Nine runs above lost exactly
one refresh per interval. Timestamp rounding cannot explain those misses.
The slow pattern splits the interval across both sides of swap. M5.1
cannot separate GUI scheduling, synchronization, rendering and backend
waiting inside those spans. Run 3 shows that a shorter swap phase alone
does not ensure compliance.

### Isolated verification

Separate Release drivers built with Qt 6.12.0 and 6.8.0. The sandbox
blocked Xvfb startup. An authorized isolated probe outside it exposed a
final animated frame with no swap when a timer ended measurement. The
driver now waits for a completed swap at the boundary. All 16 fresh
Xvfb attempts in `build/m52/smoke` passed and the report replayed exactly.
OpenGL used software and Vulkan used hardware. Measured frame counts
during the one-second smoke window follow.

| Qt | API | A | B | C | D |
| --- | --- | ---: | ---: | ---: | ---: |
| 6.12.0 | OpenGL | 163 | 159 | 63 | 62 |
| 6.8.0 | OpenGL | 160 | 152 | 62 | 62 |
| 6.8.0 | Vulkan | 160 | 92 | 63 | 62 |
| 6.12.0 | Vulkan | 157 | 96 | 63 | 62 |

Every reader reverse traversal recorded zero preparations, paints and
uploads. No measured tick gaps occurred. These results validate frame
collection under Xvfb. They cannot establish native presentation pacing.

All 18 qualification tests and five shared desktop tests passed.
`task check` passed 99 tests. Storage, whitespace and Ruff checks on
the new Python files passed. The ignored diagnostic evidence and two
driver builds occupy about 4.5 MiB combined.

**Decision.** Defer a corrective change until the native comparison.
If both animated modes consistently recover single-refresh presentation,
propose replacing only the qualification motion loop with FrameAnimation
and repeat M5.1 under separate approval. Otherwise follow the control
and configuration comparisons in the approved plan. No renderer change
is justified by the retained split alone.

## M5.1 native follow-up — 2026-12-21

**FAIL.** The owner separately authorized the idle desktop session. Ten
native cases failed both presentation criteria and two remain INCOMPLETE.
The combined validator returned 1. The saved report reproduced exactly.
Raw evidence, `session.json`, `report.json` and `matrix.md` remain under
ignored `build/m51/native/`. The isolated results below remain unchanged.

All four 100 KiB preflights passed in order. The traces independently
matched 601, 601, 601 and 593 viewer requests to buffer attachments and
commits, including each first exact frame. OpenGL used Intel Mesa Graphics
(RPL-S) and Vulkan used the NVIDIA GeForce RTX 4080 Laptop GPU. Both Qt
versions matched the reference viewport, scale, fonts, fixtures, runtime,
module and monotonic clock. Hardware OpenGL was observed but no complete
native case passed to replace an isolated software result.

The runner retained four traces, 22 warmups and 100 complete measurements.
Launch 127 exited with code 75 and `desktop interrupted` during the first
measured Qt 6.12 Vulkan dense attempt. It recorded the expected identity
and both traversal snapshots, then stopped before the sustained report.
The common diagnostic cannot distinguish focus loss from a screen,
geometry or refresh change. No retry or subsequent launch occurred.
A fresh session requires separate authorization.

### Native acceptance matrix

Timing columns give p95 milliseconds from submission. The last two columns
show minimum–maximum compliance across individual runs in percent, without
pooling intervals. The independent layout gates below all passed.

| Qt | API | KiB | Result | Exact | Swap | Presented | ≤1.1 periods | ≤2 periods |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 6.8.0 | OpenGL | 100 | FAIL | 31.51 | 34.47 | 43.18 | 0–77.49 | 53.09–89.72 |
| 6.8.0 | OpenGL | 10 dense | FAIL | 50.46 | 53.19 | 59.71 | 0–0 | 53.92–56.43 |
| 6.8.0 | OpenGL | 1024 | FAIL | 129.74 | 132.22 | 139.60 | 0–75.42 | 53.26–86.82 |
| 6.8.0 | Vulkan | 100 | FAIL | 41.49 | 41.67 | 49.03 | 0–49.35 | 48.68–75.64 |
| 6.8.0 | Vulkan | 10 dense | FAIL | 57.14 | 57.27 | 65.76 | 0–0 | 46.10–53.04 |
| 6.8.0 | Vulkan | 1024 | FAIL | 131.29 | 131.39 | 138.84 | 0–49.15 | 49.48–75.61 |
| 6.12.0 | OpenGL | 100 | FAIL | 39.34 | 41.87 | 50.42 | 0–89.37 | 53.09–92.94 |
| 6.12.0 | OpenGL | 10 dense | FAIL | 44.97 | 48.58 | 57.66 | 0–0 | 53.26–56.76 |
| 6.12.0 | OpenGL | 1024 | FAIL | 124.44 | 127.01 | 139.44 | 0–89.78 | 53.92–93.74 |
| 6.12.0 | Vulkan | 100 | FAIL | 38.13 | 38.23 | 44.99 | 0–96.00 | 50.60–98.09 |
| 6.12.0 | Vulkan | 10 dense | INCOMPLETE | — | — | — | — | — |
| 6.12.0 | Vulkan | 1024 | INCOMPLETE | — | — | — | — | — |

### Local verification

The focused Hyprland display reported eDP-1, 2560 × 1600, 1.25 scale
and 240.00101 Hz. Both Release drivers rebuilt against the retained
instrumented modules. Revalidating the isolated attempts with exact mapped
module and Qt Core paths reproduced the saved JSON report without rewriting
it. The historical records contain paths and versions but no binary hashes.

All 13 qualification tests and five shared desktop tests passed. Both SDKs
passed the four offscreen layout, raster, tile cache and surface tests.
Ruff, `task check` (99 tests), the storage check and whitespace check passed.

### Findings

Only two of 100 complete measurements met the 95% gate and none met
the 99% gate. Every one of 64,124 measured presentations reported a
4,166,649 ns period. No discards, missing feedback or nominal fallbacks
occurred. Across runs, presentation p50 ranged from 4.167 to 8.334 ms,
p95 from 4.169 to 12.500 ms and p99 from 8.334 to 16.665 ms. The longest
gap was 16.669 ms. No sustained stalls, crashes or obsolete frames occurred.

Sequence numbers advanced by two in 52,828 of 64,024 intervals. At the
reported period, 8.334 ms exceeds the two-period limit by 702 ns. Timestamp
precision near this boundary affects the second gate, but cannot explain
the widespread first-gate misses. Median application swap intervals already
exceeded 8 ms in 83 runs. Swap p95 ranged from 6.048 to 12.511 ms and
the maximum was 17.309 ms. The evidence points to frequent two-refresh
cadence across both devices. It does not isolate the responsible component.

Resident reverse and sustained motion each added zero preparations, paints
or texture requests. No evictions or visible-set exceptions occurred. Peak
prepared, CPU and GPU cache bytes were 6,316,020, 21,300,480 and 17,040,384.
Peak RSS was 436,464 KiB. Peak queue depth was one, with at most 71 visual
items and zero ordinary delegates. All applicable first-frame limits passed.

### Proposed corrective work

In a separately approved diagnostic, compare the viewer's swap-triggered
update loop with a continuously animated minimal Qt Quick control on the
same display. Correlate update requests, synchronization, swap and commit
times to locate the missed refreshes before proposing renderer changes.
Record the specific desktop signal on future interruptions. Keep the
approved thresholds unchanged. No renderer or compositor changes were made.

## M5.1 absolute qualification — 2026-12-21

**INCOMPLETE.** The [approved protocol](m5.1.md) produced six PASS layout
cases, six PASS Vulkan cases, six INCOMPLETE hardware OpenGL cases and no
observed FAIL cases. Native presentation remains INCOMPLETE. The historical
baseline was committed locally as `5f006ea`. No legacy viewer ran.

Both module and driver CMake caches confirmed Release and the corresponding
exact SDK. Recorded runtime paths, Qt versions, backend, device, viewport,
fonts and fixture hashes matched the isolated configurations. The module
still carries the existing project version. The offscreen benchmark completed
72 runs including warmups. All 144 Xvfb attempts exited cleanly, yielding 120
measured samples. Raw attempts and the machine report remain under ignored
`build/m51/isolated/`. The validator returned 2 as expected for incomplete
evidence.

Nearest-rank p95 milliseconds follow. Graphics cells show exact composition
and swap from submission. Dense first frames are diagnostic.

| Qt | Workload | Independent layout | Vulkan composition / swap | OpenGL software composition / swap |
| --- | --- | ---: | ---: | ---: |
| 6.8.0 | Mixed 100 KiB | 4.82 | 39.50 / 42.90 | 35.40 / 41.54 |
| 6.8.0 | Mixed 1 MiB | 53.03 | 128.22 / 131.70 | 123.70 / 128.70 |
| 6.8.0 | Dense 10 KiB | 21.43 | 60.38 / 63.72 | 60.08 / 64.87 |
| 6.12.0 | Mixed 100 KiB | 5.18 | 45.28 / 48.50 | 33.09 / 40.33 |
| 6.12.0 | Mixed 1 MiB | 52.51 | 126.59 / 129.86 | 126.97 / 131.82 |
| 6.12.0 | Dense 10 KiB | 19.96 | 60.68 / 64.07 | 62.42 / 66.93 |

Across measured graphics samples the resident reverse pass added zero
preparations, raster paints or texture requests. There were no ordinary
block delegates, obsolete frames, crashes or hangs. Peak visual count was
71 and peak renderer queue depth was one. Post-trim peaks in bytes were
6,316,020 prepared, 8,520,192 CPU raster and 6,390,144 texture. No evictions
or visible-set exceptions occurred. Peak process RSS was 424,900 KiB on
6.12.0 Vulkan at 1 MiB. RSS includes non-cache allocations.

QRhi identified the NVIDIA GeForce RTX 4080 Laptop GPU on Vulkan. Both
OpenGL runtimes selected Mesa llvmpipe under Xvfb, so their timings cannot
qualify hardware performance. The separately authorized idle Wayland
session remains outstanding for all four configurations. First presentation,
frame association, refresh compliance, discarded and missing feedback and
sustained presentation stalls remain unverified. No compositor settings
changed.

Both SDKs passed the four offscreen CTest suites for layout, raster, tile
cache and surface. Nine qualification tests and five desktop helper tests
passed. Ruff, `task check`, `python3 scripts/check-storage.py` and
`git diff --check` passed.

## M1 desktop baseline — 2026-12-21

The owner approved [reduced coverage](m1-desktop.md) after repeated desktop
hang prompts. The [retained baseline](m1-results.md) records 489 valid
measured attempts, 38 excluded attempts including warmups and eight omitted
groups. The exhaustive gate remains unmet. No further legacy visual runs
at 1 MiB are planned. No production or release changes were made.

Both SDK builds, five harness tests, four smoke cases, eight diagnostic
cases, Ruff, `task check`, `python3 scripts/check-storage.py` and
`git diff --check` passed. Retained validation returned nonzero for the
38 exclusions. Exact first-frame pixel verification remains open. Local
builds and raw evidence occupy 201 MiB under ignored `build/m1/`.

## Production plan implementation — 2026-12-19

The owner approved the [production plan](production-plan.md). Earlier evaluation
records below remain historical. M1 desktop baseline measurements remain open. See the M2 results below.

### Released 1.18.0 baseline

An isolated `git archive v1.18.0` was built in Release on the reference
workstation (Arch Linux x86-64, GNU 16.2.1, host Qt 6.12.1, math and syntax
backend disabled). The original benchmark rejected the missing Noto Sans
family. In the isolated copy only, its fixed body/code fonts were changed to
installed DejaVu Sans and DejaVu Sans Mono, both 16 pixels. The offscreen
benchmark uses a 480 × 640 viewport, two warmups and ten recorded samples.
Other build work was active during the smoke measurement. Results are advisory
and require an idle reference run before release qualification.

| Operation (1 KiB) | Median (ms) | Maximum/p95 (ms) | Item count |
| --- | ---: | ---: | ---: |
| parse-mixed | 0.035 | 0.038 | 0 |
| replace-mixed | 0.008 | 0.009 | 0 |
| layout-mixed | 24.703 | 25.001 | 303 |
| parse-dense | 0.172 | 0.182 | 0 |
| replace-dense | 0.000 | 0.000 | 0 |
| layout-dense | 20.902 | 22.368 | 10 |

The baseline was also run with the mixed document size restricted to 100 KiB
and the original dense 10 KiB fixture retained.

| Operation | Source size | Median (ms) | Maximum/p95 (ms) | Item count |
| --- | ---: | ---: | ---: | ---: |
| parse-mixed | 102400 | 4.443 | 4.839 | 0 |
| replace-mixed | 102400 | 1.534 | 1.633 | 0 |
| layout-mixed | 102400 | 4482.391 | 4660.731 | 32812 |
| parse-dense | 10240 | 7.759 | 8.368 | 0 |
| replace-dense | 10240 | 0.000 | 0.000 | 0 |
| layout-dense | 10240 | 234.728 | 376.005 | 10 |

A separate 1 MiB run skipped the mixed layout stage to isolate parsing and model replacement.

| Operation | Source size | Median (ms) | Maximum/p95 (ms) |
| --- | ---: | ---: | ---: |
| parse-mixed | 1048576 | 46.071 | 48.340 |
| replace-mixed | 1048576 | 18.928 | 20.709 |

The existing benchmark measures parsing, model replacement and settled layout,
including delegate count. The unrestricted benchmark (including the 1 MiB
fixture) exited with `Layout did not settle in 30 seconds` and produced no
aggregate report.

The test-only [production baseline viewer](production-baseline.cpp) was built
against host Qt and loaded the released 1.18.0 plugin. It uses the same mixed
fixture and fonts, actual `MarkdownView` and a 480 × 640 Flickable. It measures
application frame-swap notifications, 60 successive 12-pixel scroll steps,
and process peak RSS. Ten fresh 100 KiB processes and one fresh 1 MiB process
completed with the offscreen platform, Qt Quick software graphics API, DPR 1.
Build/test work was concurrent, so the figures are advisory.

| Metric | 100 KiB (10 processes) | 1 MiB (1 process) |
| --- | ---: | ---: |
| First swap median (ms) | 1,702.932 | 30,875.681 |
| First swap maximum (ms) | 1,810.086 | 30,875.681 |
| Scroll swap interval p95 (ms) | 17.220 | 130.064 |
| Scroll swap interval maximum (ms) | 24.641 | 133.885 |
| Peak RSS maximum (KiB) | 580,664 | 5,303,752 |

These notifications measure application swaps without actual desktop presentation.
The 1 MiB sample establishes an initial observation without a p95 estimate.
Independent raster work and texture uploads, GPU/compositor presentation, an idle
reference run and complete 1 MiB layout remain unmeasured. The production
qualification gates remain open.

### Document and prepared layout foundations

Implemented `MarkdownDocument` with immutable, asynchronous semantic snapshots,
full-snapshot parsing, generation-checked publication, coalesced streaming input,
append-retained semantic block identities and shared snapshots for existing views.
The document owns source options and resource policy. `PreparedTextLayout`
extracts shaping, padded geometry, interaction mapping and foreground painting
from the existing text item. The independent layout engine uses this same implementation. Tile rendering remains pending.
The standalone `MarkdownReader` integrates the existing view with a Flickable,
including navigation and selection autoscrolling. Responsive zoom and refined
reading-anchor restoration are pending. The existing block
renderer remains active until feature parity is established.

### Foundation verification

- Exact Qt 6.8.0 and 6.12.0 shared Release builds (math and syntax backends
  disabled) passed `qmarkdown-document`, covering asynchronous publication,
  reference resolution during streaming, obsolete generations, shared views,
  QML import and the standalone reader. Module-aware QML lint passed on both.
- Host Qt 6.12.1 shared Release build passed all 24 existing CTest targets,
  including CommonMark, fractional styling/selection and runtime regressions.
  The added reader fixture initially failed without an exposed window. The
  fixture was corrected to attach to an offscreen `QQuickWindow`; its rerun
  and both exact-SDK runs passed. After final document-binding lifetime guards,
  host `qmarkdown-view`, `qmarkdown-resources` and `qmarkdown-document` passed
  again, as did the exact-SDK document tests.
- Installed the exact Qt 6.12.0 shared package in an isolated prefix and verified
  the new reader file and document QML metadata. Existing linked and plugin-only
  installed `main` consumer checks passed.
- `task check` passed all 94 Python checks, local documentation links and
  repository storage validation. Host module-aware QML lint, cmark symbol
  privacy and whitespace checks passed.

### M2 independent layout verification — 2026-12-19

Exact Qt 6.8.0 and 6.12.0 shared Release builds with math and syntax backends
disabled passed the document and layout targets. The layout suite checks indexed
prefixes after 300 updates, nested lists, tight spacing, table rows, constrained
code, HTML, measured images, formula and action sizes, notes, UTF-16 cells and
links, progressive anchor corrections, cache eviction, shared views, superseded
requests, reference resolution, destruction and 200 independent documents.
The formatted text comparison uses the production text item offscreen.

A separate temporary offscreen comparison used the existing benchmark's
settling loop on MarkdownView with GFM enabled, DejaVu fonts and widths 480
and 125. Plain, formatted, fenced, nested quote/list, heading, task, two-column
table and 1 KiB mixed source heights matched on both SDKs (32/32). The task
case initially missed the first text block's minimum height. After correcting
that rule, its height was 22.6406 on 6.8.0 and 22.6094 on 6.12.0. The mixed
document measured 807 and 1,662 logical pixels at the respective widths on
both SDKs. This compares geometry only.

#### Independent Release gates

Build with `BUILD_TESTING=ON` and `QMARKDOWN_BUILD_BENCHMARKS=ON`, then run
`QT_QPA_PLATFORM=offscreen tests/qmarkdown-layout-benchmark --dejavu` from the
Release build directory. Omitting the flag requires the original Noto pair.
The benchmark shares the production fixture generator, uses no QML delegates
or windows and verifies resolved DejaVu Sans and DejaVu Sans Mono at the
baseline's 16-pixel size. Each SDK ran separately between builds with a
480 × 640 viewport, two warmups and ten measured fresh documents per workload.
The table gives nearest-rank p95 in milliseconds (maximum of ten). Parse
includes projection and document publication. Layout clocks start at snapshot
availability. RSS is the process high-water mark in KiB through that workload,
including earlier runs and the document model.

| Qt | Fixture | Parse | Estimate | Exact viewport | Complete | Gate | Cache hits | Peak RSS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.8.0 | 100 KiB mixed | 6.245 | 7.117 | 7.579 | 9.272 | 500 | 3,048 | 65,276 |
| 6.8.0 | 1 MiB mixed | 72.505 | 79.660 | 80.046 | 97.605 | 2,500 | 30,879 | 254,496 |
| 6.8.0 | 10 KiB dense | 2.547 | 0.282 | 42.133 | 42.133 | 1,000 | 1 | 255,036 |
| 6.12.0 | 100 KiB mixed | 9.396 | 9.521 | 9.906 | 11.701 | 500 | 3,048 | 75,724 |
| 6.12.0 | 1 MiB mixed | 93.228 | 71.941 | 72.303 | 88.988 | 2,500 | 30,879 | 265,564 |
| 6.12.0 | 10 KiB dense | 3.401 | 0.247 | 49.751 | 49.751 | 1,000 | 1 | 265,564 |

All six layout gates passed. Peak queue depth was one for these serial runs.
No obsolete snapshots, evictions or warm preparations occurred during the
measured runs (ten 60-pixel scroll steps per document). Hits count lookups,
including visible geometry extraction. The mixed fixture repeats identical
content, so its cache reuse does not predict timings for unique prose.
A separate pressure test forces evictions and verifies retained heights and
visible reuse. The first Qt 6.8.0 scheduler trial repeated work on scroll.
Permanent worker event loops restored thread-local reuse on both SDKs.

#### M2 regression coverage

Local `task ci-minimum` and `task ci-development` both passed the Full profile
on the corrected source. The earlier runs were interrupted to include the
task-item correction. Each SDK passed all 35 CTest targets in each of four
shared/static × syntax OFF/ON combinations, plus 32 shared and 16 static
installed-consumer tests per syntax setting. QML lint, bundled symbol privacy,
the library-only build and both math-disabled linkage checks passed. The
development SDK also passed the existing Noto Release benchmark smoke and JSON
validation. These are local results. No hosted PR checks were run.
`task check` passed 94 Python tests, documentation links and storage checks.
`git diff --check` passed.

Full feature parity, M1 desktop evidence, graphics API/scaling presentation
qualification and release approval remain pending. These timings exclude
rasterization, GPU upload, first visible frame and compositor pacing.

### M3 cached tile renderer — 2026-12-19

The owner approved the [detailed M3 plan](m3.md) for the experimental path.
The package and module versions and production renderer remain unchanged.

#### Correctness and graphics

The focused document, layout, raster, tile-cache and surface targets passed on
Qt 6.8.0 and 6.12.0 offscreen. The raster target compares both stitched layers
against full-image painting at 1, 1.25, 1.5 and 2 times scale. It includes
nested tasks, links, strikeout, padded code, tables, notes, literal HTML,
an image and a supplied inline math recording. All pixels matched. The cache
test covers recency, byte limits and pins. The raster test supersedes 100
requests and rejects publication from older generations.

The final surface suite passed all 16 Xvfb combinations of both SDKs, OpenGL
and Vulkan, and `QT_SCALE_FACTOR` values 1, 1.25, 1.5 and 2. The Vulkan device
was a GeForce GTX 1660 SUPER. Run `qmarkdown-surface-test` with the build QML
import path, `QT_QPA_PLATFORM=xcb`, `QSG_INFO=1` and the selected
`QSG_RHI_BACKEND` under `xvfb-run -a`. The suite exercises the real reader and
embedded view, repeated window teardown, shared images and textures, clipped
groups of ten across 200 independent documents, resize and zoom bursts,
streaming, paint changes, suspension and fractional anchor preservation.

Initial runs exposed a clipped task check mark and fractional glyph differences.
Antialiasing the indicator and using temporary scratch space before cropping
restored pixel equality. At 2x the initial prefetch ended exactly at a tile
boundary. The warm check now primes that row before measuring movement from
10.25 to 20.25 logical pixels. A separate zoom stress run exposed Flickable
rounding and resubmission of anchor corrections. The corrected mixed run
retained block 192 at the same local offset. The clipped-feed check also
caught offscreen items retaining tiles above the window.

#### Release measurements

Use the M2 Release configuration above with the build's QML import path.
Run `tests/qmarkdown-render-benchmark` once offscreen and once per graphics
backend under Xvfb at 100% scale. The executable enables the private renderer,
sets DejaVu Sans and DejaVu Sans Mono at the fixed 16-pixel benchmark size
and drives a 480 × 640 reader. Each fixture uses two warmups and ten fresh
measured documents. Full CI was running concurrently. Dense is the 10 KiB
inline fixture. The mixed gates are 200 ms and 500 ms respectively.

Nearest-rank p95 times in ms are independent maxima of the ten samples.
Parse includes semantic publication. Layout and raster are worker times to
the first exact visible set. Create measures Qt texture creation calls.
Swap starts at GUI receipt of that set and includes creation. First starts
at source submission and ends at the first frameSwapped signal after exact
composition. Columns overlap. RSS is the process high-water mark in KiB.

| Qt | Backend | Fixture | Parse | Layout | Raster | Create | Swap | First | RSS |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6.8.0 | Offscreen | 100 KiB | 10.907 | 12.895 | 2.819 | 0.006 | 3.162 | 33.712 | 157,148 |
| 6.8.0 | Offscreen | 1 MiB | 103.636 | 82.942 | 2.397 | 0.007 | 3.744 | 186.495 | 409,952 |
| 6.8.0 | Offscreen | Dense | 4.399 | 63.750 | 4.589 | 0.008 | 5.666 | 77.835 | 410,080 |
| 6.8.0 | OpenGL | 100 KiB | 11.730 | 11.986 | 2.567 | 0.003 | 4.688 | 34.693 | 309,464 |
| 6.8.0 | OpenGL | 1 MiB | 120.092 | 95.980 | 3.130 | 0.006 | 5.080 | 208.612 | 564,212 |
| 6.8.0 | OpenGL | Dense | 5.302 | 61.130 | 5.664 | 0.009 | 7.761 | 78.458 | 564,212 |
| 6.8.0 | Vulkan | 100 KiB | 9.579 | 7.876 | 1.996 | 0.005 | 13.124 | 36.981 | 435,932 |
| 6.8.0 | Vulkan | 1 MiB | 105.369 | 91.495 | 2.007 | 0.004 | 13.146 | 202.366 | 693,188 |
| 6.8.0 | Vulkan | Dense | 31.402 | 125.451 | 23.148 | 0.039 | 38.491 | 249.519 | 693,188 |
| 6.12.0 | Offscreen | 100 KiB | 34.128 | 23.840 | 9.691 | 0.018 | 7.218 | 72.126 | 168,880 |
| 6.12.0 | Offscreen | 1 MiB | 117.272 | 120.221 | 2.400 | 0.007 | 3.638 | 205.834 | 424,300 |
| 6.12.0 | Offscreen | Dense | 6.488 | 69.795 | 4.671 | 0.008 | 5.715 | 91.668 | 424,428 |
| 6.12.0 | OpenGL | 100 KiB | 11.621 | 11.765 | 2.806 | 0.004 | 4.533 | 34.629 | 322,560 |
| 6.12.0 | OpenGL | 1 MiB | 101.574 | 74.097 | 2.601 | 0.003 | 5.033 | 181.378 | 577,908 |
| 6.12.0 | OpenGL | Dense | 3.508 | 39.344 | 3.214 | 0.004 | 6.844 | 53.980 | 578,036 |
| 6.12.0 | Vulkan | 100 KiB | 36.274 | 20.780 | 7.333 | 0.007 | 26.397 | 110.070 | 449,588 |
| 6.12.0 | Vulkan | 1 MiB | 102.772 | 73.268 | 2.121 | 0.003 | 18.872 | 195.688 | 707,880 |
| 6.12.0 | Vulkan | Dense | 6.792 | 42.311 | 3.147 | 0.003 | 20.927 | 71.089 | 708,008 |

All mixed gates passed. All 180 measured samples had zero obsolete tile
publications, block delegates, resident-scroll preparations, repaints and
additional texture creations. Each first visible set had four raster misses,
four texture creations, 4,260,096 texture pixel bytes and a peak queue depth
of one. The graphics backends requested four uploads per set and software
requested none. CPU image residency peaked at 134,193,024 bytes. Texture
bytes are image-based estimates. Actual GPU transfer duration, compositor
presentation, desktop captures and owner visual acceptance remain unmeasured.

The independent M2 Release benchmark with `--dejavu` also passed. Complete
layout p95 for 100 KiB, 1 MiB and dense was 9.475, 98.472 and 38.369 ms
on 6.8.0 and 10.117, 101.303 and 44.190 ms on 6.12.0. The original Noto CI
benchmark contract is unchanged.

#### M3 regression and delivery checks

Both local Full runs passed on the final code snapshot after the anchor,
scheduling and cache changes. Each of `task ci-minimum` and `task ci-development`
passed 38 tests per shared/static × syntax OFF/ON configuration, 32 shared
and 16 static relocated-consumer tests per syntax setting, both math-disabled
linkage checks, the library-only build, QML lint and symbol privacy checks
(146 bundled definitions). Qt 6.8 lint reported nonfatal type-resolution
warnings for existing color and font properties. Development CI also passed
the Noto Release smoke and advisory JSON check. The repository check passed
94 Python tests, documentation links and storage policy. Whitespace checks
passed. No hosted PR run or release was requested.

M3 automated gates are complete. M1 desktop baseline work, M4 interaction
parity, M5 presentation and visual acceptance and M6 release work remain open.

## Historical evaluation — 2026-11-05

> Storage cleanup: generated artifacts linked below were removed from Git history.
> See the [retention policy](../../docs/artifact-storage.md); historical results remain, raw-data revalidation requires regenerated inputs.

**Partial evaluation; no architecture selected.** This work establishes the
coordinate audit and a narrow public Qt adapter blocker. It does not complete
the owner's requested Skia comparison, authoritative Markdown demonstrator or
migration specification.

## Implemented and measured

- Standalone actual-source distance-field and curve controls build in Release on
  exact Qt 6.8.0 and 6.12.0. No shipping source/API/dependency changes.
- The nonuniform placement probe models code gutters and object advance in copied
  glyph runs. Both raster controls differ; rebuilding the original QTextLayout
  produces exact before/after images. This confirms copied positions do not feed
  back into QSGTextNode. It does not prove every alternative Qt design impossible.
- The independent runner checks observed Wayland/API/DPR/version and imposes a
  20-second process deadline, retaining flushed stage records and failures.
- Actual transform motion runs after captures. Swap notification samples are
  retained but are not presentation, CPU/GPU timing or performance acceptance.

| Exact SDK | OpenGL, both renderers × four DPRs | Vulkan, both renderers × four DPRs |
| --- | --- | --- |
| 6.12.0 | 8/8 placement/replay runs exit successfully | 8/8 exit successfully |
| 6.8.0 | 8/8 exit successfully | 8/8 record placement result then crash after motion sample; **failed** |

Observed DPRs: 1, 1.25, 1.5, 2. Observed screen refresh: 59.997 Hz. See
[development summary](evidence/development/summary.json),
[minimum summary](evidence/minimum/summary.json), and per-case PNG/JSONL siblings.
Binary/source/font hashes are included. Executable sizes at measurement: 73,160
bytes (development), 72,944 bytes (minimum); shared Qt/driver size is excluded.
Only the primary DejaVu Sans font is pinned; fallback font identity is not yet
qualified. QSG logging produced empty stderr in these runs, so no device details
are inferred from it. The separate [hardware record](evidence/hardware.txt) records
the system GPU; it is not proof of the render device chosen by each process.

The bounded debugger reproduction (removed artifact: `evidence/minimum-vulkan-backtrace.log`) stops
on SIGSEGV in `QSGRenderThread`, inside NVIDIA's `libnvidia-glcore.so.615.78.08`,
called through the minimum SDK's QtGui/QtQuick libraries. This locates the crash;
it does not establish driver versus Qt versus harness root cause. It occurs
before the process's `exit` stage. No failure is waived or hidden by forcing a
different backend. The earlier feature-065 stall remains a separate unresolved
incident.

The development curve DPR-1.25 actual-source screenshot was visually inspected:
complex-script/fallback text and the deliberately unreserved object position are
visible. That limited inspection is not quality approval. Full visual/motion
review remains pending.

## Failed preliminary attempts

Sandbox native launch failed before application initialization (exit -6); the
native matrix therefore required compositor/GPU access outside the sandbox.
Initial scale requests produced compositor-multiplied DPRs (1.25, 1.5625, 1.875,
2.5) and were rejected. Final runs explicitly account for compositor scale 1.25
and check observed DPR. Preliminary runs under `build-ci/073-development-*` are
not qualification evidence; only the `*-placement` runs are retained above.

## Unreached work and limits

Native Skia is not installed in inspected project/system paths and was not built.
No browser reference, padded full-document adapter, table/selection/object
renderer, flick/resize/scale-transition suite, captured-motion exact replay,
presentation feedback, CPU/GPU profiling or memory bounds have been implemented
in this revision. The interactive mode is a real Qt placement control, not the
requested authoritative full-document demonstrator. The [migration record](migration.md)
explicitly leaves unresolved decisions open. No production rewrite is authorized
by these results. Historical feature-065 files were left unchanged by this work.

Repository lightweight validation passed: `python3 scripts/check.py`, including
87 Qt-independent tests, document links and configuration/evidence syntax.
Python compilation and `git diff --check` passed. Shipping runtime/packaging
suites were not repeated because this change is a standalone experiment.
No commit, PR, merge or publication was performed.

## Demonstrator continuation — actual results

The runnable [demonstrator](demonstrator/README.md) now renders actual padded code,
objects, formatted text and measured document rows. The native SDL2/Skia control
uses independent SkParagraph shaping and both Ganesh APIs. This is usable
comparison tooling with explicit limitations, **not completed visual acceptance or
performance qualification**. The earlier “Unreached work” section describes the
previous placement-only revision and is preserved as historical evidence.

### Native matrix

| Control | OpenGL | Vulkan | Observed window DPR |
| --- | --- | --- | --- |
| Qt 6.12.0, distance + curve, 12 fixtures | 96/96 pass | 96/96 pass | 1, 1.25, 1.5, 2 |
| Qt 6.8.0, distance + curve, 12 fixtures | 96/96 pass | 96/96 crash at shutdown | 1, 1.25, 1.5, 2 |
| SDL2/Skia, 12 fixtures × 3 window cycles | 36/36 pass | 36/36 pass | 1 |

“Pass” means observed identity, captures, exact same-renderer pose replay,
clipping/settling, resize and zoom/reset replay, unchanged hashed inputs and clean
exit. It does not mean visual or composition acceptance. Qt scale multipliers
change the observed window DPR on the existing 1.25 compositor configuration;
they do not demonstrate changing the compositor's own configuration. SDL exposes
DPR 1 here. Its 1.25/1.5/2 cases are **unavailable**, not replaced by document zoom.

Both APIs identify NVIDIA GeForce GTX 1660 SUPER. Qt reports screen refresh
59.997 Hz; SDL reports 60 Hz. These are screen metadata, not presentation timings.
The initial Qt development sweep had one source-change rejection while Skia
implementation was ongoing; the final unchanged-input sweep passes all 192 cases.

Readable summaries:
[Qt development](evidence/continuation/qt-development.json),
[Qt minimum](evidence/continuation/qt-minimum.json),
[Skia](evidence/continuation/skia.json).
[Archive inventory](evidence/continuation/archives.json) contains hashes/sizes for
retained archives with every capture, pre/post identity record and raw log.
Representative actual-source captures:
Qt distance document (removed artifact: `evidence/continuation/qt-distance-document.png`),
Qt curve fractional pose (removed artifact: `evidence/continuation/qt-curve-fractional-pose.png`),
Skia GL (removed artifact: `evidence/continuation/skia-opengl-document.png`),
Skia Vulkan (removed artifact: `evidence/continuation/skia-vulkan-document.png`).
These were visually inspected for visible text, padding, objects and block layout.
Owner inspection and temporal quality acceptance remain pending.

### Crash isolation, error paths and lifecycle

All six Qt reductions (empty, rectangle, static text, capture, motion, combined)
were exercised on both exact SDKs with application quit and programmatic window
close. Minimum Qt fails even for an empty window on both paths. Development Qt
passes all reductions on both paths. This rules out text preparation, capture and
motion as necessary preconditions; it does not establish driver fault. A true
owner-operated window-manager close remains part of manual review.

Additional three-cycle document recreations pass on both development APIs and
minimum OpenGL; minimum Vulkan fails on all six renderer/cycle combinations.
Real image-write failures exit 4 both during capture and before the event loop.
See [lifecycle results](evidence/continuation/qt-lifecycle.json) and the retained
[lifecycle command](evidence/continuation/lifecycle-command.py).

The new Qt harness uses observed exposure/rendered frames, scoped window callback
receivers, stopped timers and explicit callback disconnection before destruction.
The original placement-only probe remains historical, including its fixed delays;
it is not the continuation's evidence runner.

Skia integration failures were reproduced and fixed in isolated harness code:
SDL-resolved GL functions replace the incompatible native loader; library ABI
defines are imported into the helper build; explicit fonts use the asset manager;
the Wayland client supplies an initial extent; the present queue is initialized
before failed-swapchain cleanup; and sRGB VkFormat maps to Skia's sRGB color type.
The retained initialization backtrace (removed artifact: `evidence/continuation/skia-initialization-backtrace.log`)
and before-fix archives document these changes. A driver frame alone was not used
to assign fault.

### Selection and composition limits

The geometry executables reuse each actual viewer implementation without a GPU
window. Both Qt SDKs pass full-source geometry and object edge/source-copy checks.
One formatted-selection check fails on both: the narrow bidi/object fixture's
reported code edges copy “ode” instead of “code”. That fixture is **unsupported
for Qt code-edge selection**; no shipping fix is implied.
See development geometry (removed artifact: `evidence/continuation/qt-selection-development.jsonl`)
and minimum geometry (removed artifact: `evidence/continuation/qt-selection-minimum.jsonl`).

Skia passes source-map monotonicity, formatted-range edge checks and object
edge/source-copy checks, including reversed visual edges in bidi. See
Skia geometry (removed artifact: `evidence/continuation/skia-selection.jsonl`).
Inserted reservations still do not implement padding on every wrapped code
fragment. The wrapping and narrow bidi/object fixtures are **unsupported for
per-line padding**; retain this capture (removed artifact: `evidence/continuation/skia-wrapping-unsupported.png`).
Other reservation cases remain unqualified, rather than silently making code
atomic or substituting Qt layout.

The [per-fixture support matrix](evidence/continuation/support.json) records these
statuses. Cross-paragraph drag selection and general table layout remain
unsupported; the document contains table rows with explicit separators.
Interactive slow movement, flick-like movement, reversal, reset, resize and zoom
are implemented. The separate motion matrix below covers sampled motion; owner
temporal quality review remains pending.

### Costs and verification

Skia pin: 00227028b0c3cb3052432a456af2027a49e598b2. Exact fetched dependency
revisions, system dependency versions, GN identity, build arguments and library
hashes are in [the build record](evidence/continuation/skia-build.json).
The library build took 459.572 seconds with two workers. The external checkout
including outputs occupied approximately 423 MiB, of which outputs were 56 MiB.
System shared libraries/toolchains and font files are additional costs.
Executable sizes: Qt development 127,728 bytes; minimum 123,360 bytes; Skia
11,524,464 bytes. Qt additionally links the isolated prepared library and SDK.

Preparation observations (median / maximum milliseconds across initial and
resize/zoom preparations): Qt development 0.207 / 4.308; minimum 0.199 / 3.391;
Skia 0.091 / 4.298. These are descriptive samples, not performance qualification.
For the document, warmed translated Qt content retains five native text nodes;
three fallback blocks account for six raster paints/uploads across initial and
translated poses. Counters are per current layout generation and reset on
repreparation; shutdown values are not lifetime totals. Skia retains paragraphs
and its GL surface during translation; resize/zoom sequence reports four surface
wraps and nine document paragraph resources. CPU/GPU allocation totals and
presentation pacing are not measured.

The supervisor/fixture suite passes nine tests, including timeout, crash,
malformed/truncated logs, wrong backend/DPR, failure status and source-span
validation. Selection executable status is deliberately failing for Qt's retained
bidi/object limitation; Skia selection checks pass. Adding these separate test
targets left all three viewer binary hashes unchanged. The later opt-in motion
branch was verified separately as described below; pre-motion source snapshots
are retained beside the original matrix archives.

No shipping source/API/dependency changes, merge, publication or backend selection
were performed. Owner visual review and the remaining qualification work are
required before calling the milestone accepted.


### Rendered-frame motion verification

The final motion runner executes 20 slow, 20 flick-like and 20 reversed rendered
steps, captures the sampled pose, and requires exact same-renderer replay.
All 102 cases record 60 steps and successful captured-pose replay:
48 development Qt, 48 minimum Qt, and 6 Skia cases. The three fixtures are padded
code, objects and the document. Qt covers both native APIs, both renderer choices
and DPR 1/1.25/1.5/2; SDL uses its observed DPR 1.

Process results: 78 clean passes and 24 minimum-Qt Vulkan shutdown crashes.
No new backend failure or input-change rejection occurred. Layout preparation
does not run between the first and last motion steps. Native resource retention
and fallback repaint/upload counters remain distinct. Skia's interactive speed is
time-based, so mailbox throughput does not determine movement speed.
These rendered-step samples are not compositor presentation feedback.

See [motion summary](evidence/continuation/motion.json) and
full motion evidence (removed artifact: `evidence/continuation/motion.tar.gz`). This opt-in extension
does not retroactively relabel the earlier static/pose matrix as motion evidence.

Final lightweight verification passed: repository documentation/configuration
checks and 87 Qt-independent tests; all nine supervisor/manifest tests; tracked
whitespace validation and explicit whitespace checks on all 83 feature-073 text
files (including untracked additions). The no-index whitespace wrapper initially
misclassified Git's ordinary difference exit code as an error; checking its
diagnostic output correctly reports zero whitespace errors.

[Current binary identities](evidence/continuation/current-binaries.json) record
the motion-capable viewers: development Qt 127,776 bytes, minimum Qt 127,504 bytes,
Skia 11,528,624 bytes. The Qt curve/OpenGL document viewer was opened for owner
review and reached observed readiness on Qt 6.12.0 at DPR 1.25. The generated
self-contained browser reference is available at /tmp/073-browser-reference.html
and can be regenerated with the documented command. Owner acceptance is pending.

## Bounded correctness continuation — 2026-11-05

The owner explicitly approved C1–C6, the updated design and mapped tasks before
implementation. Changes remain under Feature 073; shipping source, APIs,
dependencies, versions, releases, drivers and backend choices are unchanged.
Historical evidence above remains valid for its recorded inputs.

### Qt geometry and selection

Fresh baseline runs reproduce `bidi-objects` copying `ode` on both exact SDKs.
The retained cursor traces identify source line start 22, but no prepared cell
for source 22 (`c`); cells start at 23. Qt's two cursor affinities collapse to the
same x at this wrapped bidi boundary, while the same shaped line's glyph-run
bounds provide the missing nonzero-width cell. This distinguishes missing
geometry from an ambiguous expected string.

The stage-only [patch](demonstrator/prepared-cursor.patch) recovers such a cell
from the public shaped glyph run, preserving visual direction. It does not use
fixture strings, unshaped font advances or a test-only mapping. The original
source commit remains `43d6bba842bb5b7ab23889e49d5f138c6f22a7fb`. Staging checks
the patch before applying it and records its SHA-256 plus output hashes.
Two fresh stages have identical output identities; reapplying the patch fails
as expected. See [stage checks](evidence/correctness/stage-checks.json),
[original stage](evidence/correctness/stage-before.json) and
[patched stage](evidence/correctness/stage-after.json).

The initial native selection capture exposed a separate harness defect:
reversed drag endpoints copied correctly but yielded no painted selection,
because the preparer expects an ordered logical interval. Interactive selection
and automated capture now share endpoint normalization. Both selection directions
require exact copied source and nonempty selection geometry. The native verifier
also rejects selected captures identical to the unselected reset capture.
The interrupted run is explicitly **not accepted**; its
[record](evidence/correctness/interrupted-native.json),
before image (removed artifact: `evidence/correctness/qt-before-reverse-selection.png`),
after image (removed artifact: `evidence/correctness/qt-after-reverse-selection.png`) and
[source snapshot](evidence/correctness/qt-before-ordered-selection.cpp) remain.

The dense geometry scan covers 751 fixture/width combinations per SDK: integer
widths 60–240 for adjacent spans, wrapping, bidi/objects and the new combined
marks/surrogate-pair/bidi/code/object fixture, plus each other fixture's original
width and ±1. It brackets wrap changes within one logical pixel. Both Qt 6.8.0
and 6.12.0 pass 944 formatted-range checks, 1,888 directional copy checks and
368 object checks. Cursor traces preserve line membership, visual direction,
prepared cells, raw cursor affinities and hit-test results. Actual commands,
binaries, staged libraries, patch, manifests and font identities are in the
[geometry summary](evidence/correctness/geometry-lines.json) and
full geometry archive (removed artifact: `evidence/correctness/geometry-lines.tar.gz`).

### Skia reservation trial

The existing pinned SkParagraph layout remains authoritative. The opt-in geometry
trial recomputes source-indexed code-fragment cuts after whole-paragraph layout,
inserts paired padding reservations at new fragment boundaries and repeats until
the cut set stabilizes. Seen-state detection rejects cycles; an eight-pass limit
rejects non-convergence. The scan stabilizes within three passes, but **stability
is not acceptance**. Painting, selection and hit testing retain one final layout;
the rejected trial is not enabled in the native viewer.

The [single-paragraph reproducer](evidence/correctness/skia-minimal.json) shows
why the approach fails: reservations can remain on the preceding line, leaving
later visual code fragments without left padding. At width 190, cuts stabilize
at UTF-16 offsets 12, 25 and 40, yet fragment checks still fail. Tests require
actual padding placeholders, not adjacent ordinary text, on fragment boundaries.
Both original and trial layouts pass exact forward/reverse source-copy checks;
that does not qualify padding, shaping or bidi behavior. No synthetic spaces,
atomic code spans, dependency change or alternate layout engine is adopted.

Expanded object checks additionally observe a fractional top overhang: for
example `objects@679` places the placeholder top at approximately -0.19 with
bottom 35.81 and paragraph height 36. This fails the explicit 0.05 logical-pixel
containment tolerance while preserving its full source label and nominal height.
The next capability is reliable per-fragment horizontal/vertical reservation
and established placeholder baseline/bounds semantics in the authoritative
layout. Full shaping/bidi/wrapping acceptance remains open after these failures.

### Vulkan lifecycle reduction

The existing empty-window case was tested first, followed by a standalone
[empty-window executable](demonstrator/lifecycle.cpp) without text, capture or
motion. Default and basic render loops each exercise ordinary shutdown and
explicit hide/release with nonpersistent scene-graph/graphics resources while
the event loop remains active. Each combination is recreated three times.

All 18 minimum-Qt processes terminate with SIGSEGV; all 18 development-Qt
processes exit cleanly. Ready records verify Vulkan, Wayland and observed DPR 1.
Callbacks record scene-graph initialization, stopping/invalidation, shutdown,
event-loop return and window destruction where execution reaches them. The
minimum threaded live-release case reaches scene-graph invalidation during hide
and crashes before the later release call; the basic variant reaches release.
The faulting thread changes with the render loop. Bounded debugger stacks include
NVIDIA library frames; this does not by itself establish driver fault.
No diagnostic variant qualifies as a harness workaround.

See the [lifecycle summary](evidence/correctness/lifecycle-native.json) and
full callbacks/backtraces (removed artifact: `evidence/correctness/lifecycle-native.tar.gz`).
The initial sandbox attempt could not connect to Wayland and is retained
separately as environment-denied evidence (removed artifact: `evidence/correctness/lifecycle-sandbox-denied.tar.gz`);
it is not counted as a backend test. Native runs used authorized GPU access.


### Final native matrix and checks

The complete serial matrix ran 1,156 processes: 544 development Qt, 544 minimum
Qt and 68 Skia. All 544 development cases, all 272 minimum OpenGL cases and all
68 Skia cases exit cleanly. All 272 minimum Vulkan cases fail with SIGSEGV during
shutdown; no other process error or input-change rejection occurs. All cases
reach stationary, selected, resize/reset and pose/replay captures, and report
exact selected source. The selected images differ from the unselected images.
These observations do not turn a shutdown crash into a process pass.

Qt covers both renderers, OpenGL/Vulkan and observed DPR 1/1.25/1.5/2. Seven
affected fixtures each receive three ordinary process recreations plus a separate
motion process; all other fixtures run once per configuration. The 238 motion
processes complete 60 rendered slow/flick/reversal steps and exact captured-pose
replay. Skia observes DPR 1 only; 1.25/1.5/2 remain unavailable. Its original
reservation layout runs as a diagnostic control despite failed geometry; the
rejected trial is never enabled in GPU runs. Total supervised process time is
approximately 24.1 minutes, not a performance-qualification measurement.

See native summary (removed artifact: `evidence/correctness/native.json`),
full captures and input identities (removed artifact: `evidence/correctness/native.tar.gz`), and
[current viewer binary identities](evidence/correctness/current-binaries.json).
The representative before (removed artifact: `evidence/correctness/qt-before-bidi-cursor.png`) and
after (removed artifact: `evidence/correctness/qt-after-bidi-cursor.png`) stills show the `c` included
in the corrected code background. Automated replay and inspection of these stills
do not establish owner temporal visual acceptance.

A final test-only refinement groups Skia fragments by authoritative line bounds
and visual adjacency, rather than font-dependent ink centers. It preserves
separate bidi fragments and avoids splitting one line solely because of fallback
font metrics. The earlier checker evidence remains in
its archive (removed artifact: `evidence/correctness/geometry-final.tar.gz`). The final scan retains
1,785 original-layout padding failures versus 1,414 trial padding failures, plus
60 object-containment failures in each. All exact directional source checks pass;
no cycles/non-convergence are observed. The final geometry executables return 0
for both Qt SDKs and 1 for both Skia modes. Viewer binaries remain byte-identical
after this test-only refinement, so the native matrix remains applicable.

The pinned Skia checkout is clean at
`00227028b0c3cb3052432a456af2027a49e598b2`; current archive/build-record hashes are
retained in [library identities](evidence/correctness/skia-library-identities.json).
The existing [dependency build record](evidence/continuation/skia-build.json)
remains the dependency/provenance reference. No Qt SDK or system driver changed.

Supervisor tests pass (9 tests); repository lightweight checks pass (87 tests,
document links and configuration/evidence syntax); tracked and new-text whitespace
checks pass. These are standalone experiment checks, not shipping/runtime or
performance qualification. See supervisor log (removed artifact: `evidence/correctness/supervisor-tests.log`)
and repository check log (removed artifact: `evidence/correctness/repository-check.log`).
Owner visual acceptance, merge and publication remain separate gates.

Evidence packaging preserves all 15,267 native files. Identical files are stored
as tar hardlinks; safe extraction was checked against every original file's
SHA-256. See [archive round-trip check](evidence/correctness/native-archive-check.json),
[archive hashes](evidence/correctness/archives.json) and
[evidence index](evidence/correctness/README.md).

## Fragment-aware experiment planning — 2026-11-05

Updated requirements (F1–F7), design and mapped tasks for the isolated upstream
patch experiment. Explicit approval is pending as required by the supplied plan;
no patch, adapter change, staged build or new geometry/native evidence exists yet.
Historical failures and control artifacts are preserved.

Planning validation: `python3 scripts/check.py` passed (documentation links,
configuration/evidence syntax and Qt-independent tooling tests);
`git diff --check` passed. These checks validate the planning change only and do
not satisfy any proposed feasibility gate. The final verification-record append
was additionally checked with `python3 scripts/check-docs.py` and whitespace
validation.

## Fragment-aware upstream experiment — actual result, 2026-11-05

Owner approval of F1–F7, design and tasks was received as "approved" before
implementation. **Outcome: blocked**, using the approved design's explicit stop
condition for a span edge inside an indivisible shaped cluster.

### Isolated build and minimal blocker

Copied pinned revision `00227028b0c3cb3052432a456af2027a49e598b2` into a separate
stage; applied the hash-pinned 40-line patch to two private SkParagraph files.
Built independent patched/unpatched CPU adapters with the original GN/ABI
configuration and two workers. Both builds succeeded. The original libraries,
build configuration and existing Skia viewer/selection executables retained their
identities. No shipping or Qt-control source changed.

The [minimal manifest](demonstrator/fragment-experiment/minimal.json) uses Arabic
lam–alef with two adjacent code spans. UTF-16 offset 1 is a valid ICU grapheme
boundary mapping to UTF-8 byte 2. The pinned shaper produces glyph 3254, cluster
bytes `[0,4)`, advance 13.2451171875. Both identities report the same interior
edge. The patched preflight exits 1 with `blocked-intracluster-edge`. A whole-span
control produces identical glyphs and positions with no interior edge. Separately
shaped characters produce glyphs 1141 and 1117, demonstrating why reshaping would
violate this milestone. No line-fitting or paint-only workaround was introduced.

### Automated evidence and gate limits

The disabled-padding control comparison passes all 751 existing fixture widths,
775 blocks, with exact JSON equality of glyph IDs/fonts/positions, cluster ranges,
line ranges/metrics, object bounds, source maps, range rectangles and sampled
caret hit results. This establishes equivalence of the **preflight patch only**,
not of a fragment-aware formatter. Zero-padding metadata introduces no reported
boundary issues. Seven malformed-range cases reject noninteger, negative,
out-of-range, overlapping, grapheme-splitting and partial-object intervals.

The approved intact-cluster contract fails before padded candidate fit. No padded
751-case geometry pass, fractional transition scan, directional-copy consistency
pass or GL/Vulkan native run is claimed. Native stationary/selected, resize/reset,
motion/replay and recreation checks were gated off. Historical observed Skia DPR
remains 1; 1.25/1.5/2 remain unavailable. Qt 6.8 Vulkan shutdown remains independent.

The unchanged historical adapter reproduces `objects@679`: baseline 28, raw line
height 36.1884765625, rounded height 36, vertical delta −0.1884765625, and object
path bounds top −0.19 / bottom 35.81. `InternalLineMetrics::height`, `delta` and
`runTop` explain the adjustment. An isolated raster draw with the same round-rect
paint covers DPR-1 rows 0–35, but the logical top still violates the existing 0.05
tolerance. Disabled padding has no overhang in this scan; this is not evidence of
a corrected padded vertical reservation.

[Build identities and commands](evidence/fragment-experiment/build.json),
[regression summary/input-output hashes](evidence/fragment-experiment/summary.json),
historical object trace (removed artifact: `evidence/fragment-experiment/historical-objects.jsonl`),
and [support status](evidence/fragment-experiment/support.json) retain the results.
The [offline review launcher](demonstrator/fragment-experiment/README.md) displays
CPU images of unchanged joined shaping and separately shaped counterfactuals;
they are not successful before/after padding images. The joined image was visually
inspected for capture integrity; owner visual acceptance remains pending.

The diagnostic patch adds no data members or shipping API, but uses private
SkParagraph internals. Rebase and cluster-semantics checks are required on a new
pin. Full layout-patch maintenance and performance costs remain unmeasured.

Regression checks pass, including byte-identical CPU PNGs for the unpatched and
patched minimal cases. Supervisor tests pass (9 tests); repository lightweight
checks pass (87 tests, document links and evidence/configuration syntax). A final
patch whitespace normalization was checked by rebuilding a fresh stage: patched
source hashes match the preceding build exactly, and the regression suite passes
again. Final documentation/evidence syntax and tracked/new-file whitespace were
checked after evidence collection. Logs are retained alongside the summary.

## Explicit shaping-boundary continuation planning — 2026-11-05

Prepared B1–B8, revised design and mapped tasks for explicit code-span shaping
boundaries. These proposed semantics supersede the cross-span glyph-preservation
constraint for a new isolated stage; historical commit `d3b1f05`, its diagnostic
patch and failure evidence are unchanged. Explicit approval of these revisions
is pending, as required by the supplied continuation plan. No new stage, patch,
layout implementation, geometry result or native run is claimed.

Planning validation: `python3 scripts/check.py` passed documentation links,
configuration/evidence syntax and all 87 Qt-independent tests. `git diff --check`
passed. These checks validate the specification change only; they do not satisfy
the planned boundary, equivalence, geometry or native feasibility gates.

## Explicit shaping-boundary continuation — actual result, 2026-11-05

Owner approval received as "approved" for B1–B8, revised design and mapped tasks
before implementation. **Outcome: feasible for the tested isolated slice.**
This supersedes the earlier cross-span shaping constraint for the new experiment
only; commit `d3b1f05`, its diagnostic patch and all failures remain intact.

A checked five-file patch splits upstream shaping/context at code edges while
retaining paragraph bidi, script/fallback and Unicode breaks. Adjacent lam–alef
uses glyphs 1141/1117 in separate clusters; the whole-span control retains 3254.
The adapter validates UTF-16 grapheme/object intervals and maps them to UTF-8 with
no padding inserts. Metadata-bearing paragraphs bypass cache reads/writes;
metadata replacement/removal invalidates derived state and width-only layouts
reuse shaped runs. Identical round-trip geometry is checked.

A shared visual-fragment calculation drives candidate fitting and formatting.
Finite candidate scans bound the existing wrapper by cluster endpoint and
preserve original grapheme boundaries, upstream word stretches and trimming.
Visual traversal supplies the same translated positions to painting, rectangles,
carets, selection and objects. Baseline/height reservation is integral before
geometry publication; containment tolerance remains 0.05 pixels.

Actual gates passed:

- Exact metadata-free control equivalence: 751 fixture widths / 775 blocks.
- Separate boundary-enabled zero-padding baseline, Latin/Arabic ligatures and
  joining, adjacent identities, bidi, marks, surrogates, fallback, object edges,
  oversized units, zero width, hard breaks and whitespace: 14 added regressions.
- Nine invalid input/range cases rejected, including malformed surrogate input,
  grapheme splits, overlap and partial-object intervals. Unicode break flags
  match the unpatched control; padded shaped runs match the new zero-pad baseline.
- All 751 padded cases pass; 41 observed transition brackets refined to 1/64
  logical pixel and 147 below/at/above block probes pass. Interior hit tests and
  exact source copying in both selection directions pass. Zero-width newline
  boxes have no hittable interior; original source mapping retains them.
- Extent audit: 14,272 code cells and 2,901 visual fragments pass. Near-edge
  snapping remains diagnosed separately (95 probe differences); no containment
  tolerance was changed. Ghost whitespace retains upstream unpainted semantics.
- `objects@679`: baseline 31, line height 42, delta 0, logical object top/bottom
  3/39 and DPR-1 painted vertical bounds 3/39 pass. Raw metrics remain recorded.
- Native: 120 serial processes on OpenGL/Vulkan, including stationary/selected
  captures, resize/reset, 60-frame motion/replay and three normal recreations
  for every fixture/API. Observed DPR 1; 1.25/1.5/2 unavailable. Deadlines and
  input identities retained. Shared CPU/native construction and an interactive
  patched viewer are included. Representative captures were inspected for
  integrity; owner visual acceptance remains pending.
- Supervisor regressions: nine tests pass. Repository lightweight validation:
  documentation/configuration checks and 87 Python tests pass.

The inherited staging routine initially dereferenced a tracked Skia symlink.
Corrected staging preserves relative internal symlinks, rejects external links,
checks a clean copied tree and rejects modifications outside the patch. A fresh
build and CPU rerun passed; all libraries/executables are byte-identical to those
used for the native matrix, so those native checks were not repeated. Exact
reconciliation and original native-input snapshots are retained.

The patch adds 198 lines and removes 12 across private ParagraphImpl,
OneLineShaper, TextWrapper and TextLine internals. Candidate scans may be quadratic;
cache optimization and performance qualification are deferred. Original explicit
font availability/missing glyph limitations remain visible. No shipping dependency,
Qt-control, backend-selection, integration, merge or publication change occurred.
The Qt 6.8 Vulkan shutdown failure remains independent.

See [evidence and hashes](evidence/boundary-experiment/README.md),
[support](evidence/boundary-experiment/support.json), and
[reproduction and viewer](demonstrator/boundary-experiment/README.md).

Final review: normalized whitespace-only context lines in the stored patch, then
applied it to fresh pinned source files and verified byte-identical hashes against
the compiled five-file source set. The tested patch/pin and normalization record
are retained. Final lightweight checks and tracked/new-text-file whitespace checks
passed; this packaging normalization does not change runtime verification inputs.

## Scale/performance continuation — 2026-11-06

The owner explicitly approved implementation of the supplied measurement plan.
Requirements P1–P6, design and mapped tasks were recorded before implementation.
Owner visual review is accepted only for the cases inspected; this supersedes
previous pending-owner-review statements for those cases, without extending the
review to untested configurations. Historical automated results remain unchanged.

Separate serial OpenGL/Vulkan protocol diagnostics establish a 1.25 buffer/surface
mapping despite SDL's 800/800 drawable/window ratio. See the
[corrected scale explanation](evidence/performance-experiment/README.md).
Measurement implementation and runs are in progress; final results follow there.


## Approved recovery — 2026-11-06

The user explicitly instructed implementation of the supplied Feature 073 Recovery plan on 2026-11-06. This approves the recovery requirements, design and tasks recorded above before implementation. Existing dirty files and historical evidence are preserved. Recovery results will be recorded separately from planned checks.

Recovery preparation results (2026-11-06): 7,475 surviving files snapshotted and
all member hashes verified under `build-ci/073-performance-recovery`. Pinned Skia
`00227028b0c3cb3052432a456af2027a49e598b2`, all three dependency revisions and GN
identity were restored. All five patched source hashes, three counter source
hashes and surviving diagnostic executables match historical identities. Six
rebuilt upstream archives are byte-identical to the historical libraries. Original
build records remain unchanged; relocation and rebuilt prerequisites are recorded
in a separate recovery manifest. Original `/tmp` logs remain lost.

The clean prior directory contains 59 validated comparisons and 17 terminal
outcomes, leaving 116 variant/cases. Its interrupted mixed-480-65536 zero-padding
instrumented operation restarted successfully into a new output directory; its
unacknowledged original bytes remain preserved. No completed CPU/native matrix
was rerun. Independent inspection confirms complete measurement windows in all
323 completed original native processes and zero non-resize measured layout calls.
Current font hashes and the six checked system-library versions match available
historical records; facts collected now are explicitly post-reboot observations.

Recovery final result (2026-11-06): **measurement work and reporting complete;
performance is not qualified.** All 192 patched diagnostic variant/cases are
accounted for: 151 exact instrumented/headline comparisons, 23 timeouts and 18
skips. All 59 clean prior comparisons and 17 prior terminal decisions were reused;
116 remaining cases were accounted for without repeating the completed CPU or
native matrices. All 18 upstream counter comparisons, 82 variant source-mapping
comparisons, shaping reuse/invalidation checks and rebuilt control geometry gates
pass. No diagnostic RSS ceiling was reached.

The two serial post-reboot scale traces reproduce all retained protocol facts and
historical SDL fields. The sole native replacement (typical, padded, OpenGL,
settling, repetition 0, attempt 1) completes its full timing window with 300
presented frames, no feedback gap and zero measured layout calls. Its 16.799 ms
presentation p95 still fails the unchanged 16.6675 ms target. It remains a separate
post-reboot cohort; the original failure and four missing-feedback cases remain.
The corrected ten-paragraph, width-480 CPU smoke completes all three variants,
each with ten fresh-process samples and five discarded plus thirty warm samples.

Verification passed: nine recovery tests, eight measurement tests, nine supervisor
regressions, repository documentation/configuration/syntax checks and 87
Qt-independent tests. A full finished-phase resume with measurement/build calls
stubbed to fail passes without invoking either; indexes and comparisons remain
byte-identical. Tracked and private text-file whitespace checks pass. All six
regenerated chart PNGs, the original CPU summary and growth records are
byte-identical to their retained originals. All charts and representative typical
and span-dense captures were visually inspected.

Thirty-seven raw/build/identity archives and all 7,838 members passed independent
hash verification. Recovery records and logs are retained separately. The initial
chart generation failed because the temporary Matplotlib environment was lost;
the pinned tooling-only environment was restored and chart generation passed.
The first identity bundle preparation encountered the absent older adapter source
archive; that partial bundle is preserved and supplemented, not overwritten.
Five superseded v2 source-file byte sequences and original temporary logs remain
explicitly unavailable. Timed CPU source, boundary header, workload generator,
runner, executable identities and compiler/link build records are retained by
hash; unavailable historical source files were not invented or used for new runs.

See the [final performance report](evidence/performance-experiment/README.md),
[coverage audit](evidence/performance-experiment/recovery/diagnostic-summary.json),
[resume validation](evidence/performance-experiment/recovery/resume-validation.json)
and [archive verification](evidence/performance-experiment/recovery/archive-verification.json).
The CPU schema caveat, pacing misses, unavailable Vulkan GPU elapsed timing,
historical failures and independent Qt 6.8 Vulkan shutdown blocker remain. No
production API, dependency, rendering behavior, optimization, backend selection,
Qt integration, merge or publication change occurred.

Commit preparation: staged whitespace validation exposed Matplotlib trailing
spaces in six generated SVG files. Removed trailing spaces only and verified
equivalent normalized XML trees; chart PNGs and measurement evidence are unchanged.
Before/after hashes are retained in [SVG normalization](evidence/performance-experiment/svg-normalization.json).

## Phase diagnosis — planned checks (2026-11-06)

D1–D4 checks: all four operation mappings/geometries match; reflow/repeat reuse
shaping and metadata invalidates; counters reset independently of layout state and
exclude queries; interrupted-phase evidence survives new-directory resume;
historical complex-shaping/object/whitespace/zero-width/wrap gates pass; existing
measurement, recovery and supervisor regressions, task check and git diff --check.
Actual results will be recorded separately. Diagnostic clocks are observations,
not performance qualification or exact CPU-time shares.

## Phase diagnosis — actual results (2026-11-06)

D1–D4 completed in fresh durable workspace `build-ci/073-phase-workspace-v3`.
All 48 serial traces (24 instrumented/uninstrumented pairs, four phases each)
completed under the 60-second and 4 GiB ceilings, with exact paired geometry and
source mapping, width/repeat shaping reuse and metadata invalidation. Every repeat
has zero counted work. Counter reset preserves geometry and shaping generation.

Historical gates pass: 751 fixtures / 775 blocks, exact disabled equivalence and
zero failures; extent audit passes 14,272 vertical cells / 2,901 visual fragments.
Five focused phase/recovery tests, eight measurement tests, nine recovery tests
and nine supervisor tests pass. Completed new-directory resume preserves all raw
hashes and index bytes without remeasurement. Interrupted-phase unit tests preserve
partial records as terminal outcomes. Two preparation-only failures are retained;
neither reached measurements. Rebuilt headline libraries match historical hashes.

See [retained counts and provenance](evidence/phase-experiment/README.md) and the
[optimization proposal awaiting approval](optimization-design.md). Ownership
precomputation is selected as the first proposal; no optimization was implemented.
Historical gaps and commit `4b9fd4c` remain intact. No performance acceptance,
backend selection, merge or publication is claimed.

Repository `task check` and whitespace validation passed. No shipping inputs changed.

## Ownership optimization actual result — 2026-11-06

O-T1–O-T4 are implemented and verified in the isolated ownership experiment.
The owner-approved run revision/table mechanism retains metric-only reset/reflow
state, releases invalidated storage and falls back conservatively for unsplit or
stale entries. All 48 traces / 192 operation records match both peers and archived
baseline geometry/source data; historical boundary and extent gates pass. Existing
phase counters are unchanged. Ownership work totals 78,702,579,266 legacy comparisons
versus 1,756,528 build examinations and zero fallback comparisons. Width/repeat
have zero rebuilds; largest table payload is 9,800 bytes. Zero-padding paths add
preparation work where the baseline had no ownership searches; no benefit is claimed
for those paths. Detailed counts, memory limits, tests, retained preparation failure
and qualification boundaries are in [ownership evidence](evidence/ownership-experiment/README.md).
No speedup or production-performance acceptance is implied.

## Ownership runtime comparison — actual results, 2026-11-06

The owner-approved RT1–RT4 study is complete. Both identical-driver uninstrumented
Release builds passed 48 separate correctness processes (192 full geometry/shaping
records) and historical boundary/extent gates. All 480 timing processes completed:
24 variants × ten adjacent process pairs, alternating baseline/optimized first
by pass. All cells have ten pairs; none are incomplete, failed, limited or retried.
Shaping-reuse and metadata-invalidation guards passed throughout.

Dense-480-4096 padded initial medians are 2.781 s baseline / 0.437 s optimized,
median paired ratio 6.368; mixed is 5.934 s / 0.927 s, ratio 6.425. Single-span
improvements are smaller (long initial paired ratio 1.039; spans-1 1.020).
Zero-padding metadata has measured regressions, including dense-480-4096
+44.46 µs [20.38, 70.32] and mixed +177.54 µs [27.51, 376.53]; many other
zero-padding intervals include zero. All 24 repeat ratios are timer-limited and
suppressed; absolute timings remain. No aggregate speedup or performance threshold
is used. Per-cell medians/differences/ratios and descriptive 95% paired-bootstrap
intervals use 10,000 resamples and fixed seed 73073.

The completed-run resume initially exposed a mutable command-journal checkpoint:
gates appended commands after build checkpointing. Original runner, identities,
checkpoints and failure log are preserved; separate exact build/gate journals and
a focused regression correct this evidence-bookkeeping issue. Driver/CMake code,
binaries, libraries, fonts, fixture/schedule identities and raw measurements did
not change. Corrected new-directory resume validates without launching any sample;
its index and all 528 raw sample files match the completed run exactly.

Final audit checks paired/archived geometry, flags, dependency libraries,
instrumentation exclusion and all identities. Runtime harness tests (11), existing
measurement/recovery (17), supervisor (9), repository lightweight checks (87 tests)
and whitespace checks pass. Historical gates: 751 fixtures / 775 blocks exact,
775 scan blocks with zero failures; 14,272 vertical cells and 2,901 visual fragments
pass extent audit. Max sampled RSS 50,053,120 bytes; max process high-water RSS
90,292,224 bytes, neither an ownership-table allocation measurement.

Recommendation: retain the optimization as measured and target the remaining
candidate-scan/layout cost through a separate approved design, retaining the
zero-padding regressions as a constraint. Ten pairs on one non-isolated host give
descriptive uncertainty only; filesystem caches/frequency/background load are
uncontrolled. No independent warm-cache/native/Qt/backend qualification, further
optimization, merge or publication occurred. Earlier ownership diagnostics and
prior uncommitted work remain intact.

See [runtime evidence and limitations](evidence/runtime-comparison/README.md),
[all per-operation results](evidence/runtime-comparison/report.md), and
[verified archive manifests](evidence/runtime-comparison/archives.json).

## Candidate-scan proof actual result — 2026-11-06

C-T1–C-T5 are complete in the isolated sibling experiment. Final v3 has 72 fresh
serial diagnostic processes / 288 operation records with exact archived-runtime
and oracle geometry/glyph/slice/mapping/shaping equivalence. Shadow proves all
44,946,905 hypothetical skips fail. There are no endpoint/geometry counterexamples.
Initial padded long-span evaluations fall 3,842,986 → 16,852 and spans-32
3,346,678 → 16,468, with unchanged exhaustive preprocessing costs and up to 524,320
bytes of layout-local scratch. There is no speedup or performance acceptance claim.

56,235,842 exhaustive short-sequence checks, 10,000 seed-73074 numeric cases,
129 focused layouts/checks, ownership lifecycle tests, historical boundary/extent
gates and harness/recovery regressions pass. Final completed-run resume validates
all identities/checkpoints/raw comparisons into a new directory without processes.
Historical tolerances/near-edge observations remain unchanged. The preparation
failure and full v2 guard-audit history are retained separately from final v3.

See [actual evidence](evidence/candidate-scan-experiment/README.md),
[experiment/proof](demonstrator/candidate-scan-experiment/README.md) and
[separately approvable recommendation](candidate-scan-recommendation.md).
No retained optimization, runtime matrix, ownership change, Qt integration, merge
or publication is included. Existing zero-padding metadata regressions remain a
constraint for future implementation. Archive, lightweight and whitespace check
results are recorded with the final evidence.

## Retained candidate implementation — 2026-11-06

The owner-approved R1–R5 / R-T1–R-T5 isolated implementation is complete and ready
for review. [Clean patch and tools](demonstrator/candidate-scan-implementation/README.md)
and [evidence](evidence/candidate-scan-implementation/README.md) accompany the
[updated recommendation](candidate-scan-recommendation.md). No shipping source,
ownership implementation, proof experiment or previous archive was changed.

- Final v4: 96 fresh serial processes, 384 operation records; exact archived/oracle
  geometry, glyph positions, slices, mappings and shaping deltas match. Supported
  fixtures have no unexpected fallback. Zero padding has no cutoff guards,
  preprocessing, trimming or scratch allocation.
- Numeric: 56,235,842 exhaustive checks and 10,000 seed-73074 cases pass. All 134
  focused cases/checks and inherited ownership lifecycle tests pass. Actual
  unsupported C/MXCSR rounding, FTZ/DAZ, negative/nonfinite padding and envelope
  overflow use exhaustive fallback; fast-math and representation rejection pass.
- Clean source/symbol audit passes; only TextWrapper.cpp and added ScanBound.h
  differ from the verified ownership baseline. Both patches apply with zero fuzz
  and reproduce built sources byte-for-byte.
- Historical gates: 751 disabled-equivalence fixtures / 775 blocks, 775 scan blocks,
  14,272 vertical cells and 2,901 visual fragments pass. Containment tolerance stays
  0.05; the same 95 near-edge snap observations remain.
- Work reduction is retained on padded long-span (3,842,986 → 16,852 evaluations)
  and spans-32 (3,346,678 → 16,468), with maximum paragraph scratch payload 524,320
  bytes. Across retained operations: 60 padded guard-block visits, 45,220,272 cheap
  endpoint visits, 15,853,892 trimming subtractions and 45,213,218 suffix comparisons.
  Guard blocks perform platform checks, one span-padding pass and envelope checks.
- Harness/recovery/supervisor/ownership/runtime Python regressions: 40 pass and one
  optional prior-schema attribution test is skipped. Preparation v1 failed its
  diagnostic-removal audit; v2 exposed NaN JSON self-inequality in the new
  nonfinite-padding test; v3 had a test-message type error. All remain terminal,
  preserved separately. V4 checks exact serialized nonfinite geometry, matching
  the trace contract; no scanner algorithm correction or alternate optimization
  was substituted.

Completed-run resume, repository lightweight checks, whitespace validation and
verified archive details are recorded in the linked evidence. Runtime effect is
unmeasured and requires a later approved plan. No merge or publication was done.

## Candidate-scan runtime study — terminal outcome, 2026-11-06

The supplied-plan implementation request approved CR1–CR5 / CR-T1–CR-T5 before
coding. The sibling runtime harness, fixtures, fixed schedule, fresh uninstrumented
builds, audits, reporting and tests are implemented. **Retention is not established.**

48 historical-fixture correctness processes / 192 operations match paired and
archived exact geometry, glyphs, slices, mappings and shaping. Process 49, the
exhaustive small-prose-64 zero-padding baseline, exits 2 with `shaping invariant
failed`. The initial-generation assertion assumes every paragraph shapes; source
inspection shows identical metadata-free paragraphs can restore from shared
ParagraphCache without incrementing that generation. The aborted output does not
identify the exact triggering paragraph/delta. No runtime or fixture adjustment,
retry or additional samples followed. Thirty-nine correctness and all 1,760 timing
processes remain unlaunched. Benefit, regression and all performance gates are
unevaluated; the report lists every incomplete cell without estimates.

Archived proof/cutoff hashes and live input identities pass. Independent historical
boundary/extent gates pass at unchanged tolerances (751/775 disabled fixtures/blocks,
775 scan blocks, 14,272 vertical cells, 2,901 fragments, 0.05 tolerance and 95 snap
observations). Ten new tests and 40 existing tooling tests pass, with one optional
historical attribution skip. Terminal resume rejects under fatal process-launch
sentinels; completed-run resume and full validator are unavailable because no
completed run exists. Separate journals, raw failure, reports, sources and hashes
are retained in [runtime evidence](evidence/candidate-scan-runtime/README.md).
Repository lightweight checks, whitespace and full archive readback are recorded
with that evidence. No production/API/integration, ownership, merge or publication
change was made.

## Cache-aware runtime continuation — 2026-11-07

Owner-approved CC1–CC4 continuation uses sibling `candidate-scan-continuation`
with fresh `build-ci/073-candidate-continuation` and
`build-ci/073-candidate-continuation-evidence`. The terminal predecessor is intact.

Both diagnostic arms reproduced small-prose-480-64/zero: initial paragraph 0
reported missingParagraph/addedParagraph and shaping delta 1; paragraphs 1–31
reported foundParagraph and delta 0. All 128 paragraph/phase observations per arm
are retained, including metadata presence. Normal cache behavior explains the
original assertion failure. A diagnostic journal formatting error occurred after
the baseline completed; its raw outputs were preserved and verified without
rerunning the process. The retained diagnostic completed normally.

Focused Python suite: 11 tests pass. Real corrected driver: all 22 fixtures ×
zero/padded (44 processes) pass cache/lifecycle assertions, including metadata
identity invalidation and repeated identical paragraphs. Historical geometry and
extent gates pass. Recovery: 9 tests; supervisor/performance: 8 tests; repository
`task check`: 87 tests and documentation/configuration checks pass. Initial C++
compilation exposed a string/const-char assertion-message mismatch, corrected
before these successful checks; failed build logs are retained. A premature
regression invocation could not launch the missing binary; successful regression
evidence uses a separate directory. No study processes had started at that point.

The fresh study schedule was persisted before building: 88 correctness followed
by 1,760 timing processes; the closed outcome is recorded below.

Fresh study actual outcome: all 88 correctness and 1,760 timing processes completed
without retries. Completed validator passes 924 adjacent pairs, 252 null metadata
records and symmetric uninstrumented flags/libraries. Historical geometry gates
pass 751 fixtures / 775 blocks and 147 transition probes; extent audit passes
14,272 cells / 2,901 fragments. Peak sampled RSS is 43.94 MiB; maximum wall time
is 5.17 seconds. Exact paired output, historical traces, lifecycle assertions and
timing/correctness shaping signatures all pass.

The 10,000-resample seed-73075 report gives 162 pass / 8 regression-budget fail /
6 inapplicable cells. All six primary padded operations pass, with approximately
60% (long) and 92% (spans-32) median improvements. Forty-two nonprimary cells are
timer-limited; absolute overhead gates still apply. All applicable small cells
pass. Eight nonprimary confidence upper bounds exceed their overhead limits;
their intervals include zero. **Retention is not established**, despite primary
benefits. No additional samples or tuning. Full values and limitations are in the
[continuation evidence](evidence/candidate-scan-continuation/README.md).

Completed-run resume passes with fatal sentinels on supervisor and subprocess
launch APIs: all 1,848 records restored, zero new process launches, and build,
execution, gate and index journals byte-identical. The destination is the separate
`build-ci/073-candidate-continuation-resume` directory.

Archive closure: 4,343 files packed into three independent tar.gz archives; every
member was read back and hashed, every archive SHA-256 verified, and all original
source/build identities rechecked before packaging. The repository-owned
[archive index](evidence/candidate-scan-continuation/archives.json) retains the
full per-file/archive hashes. The complete report and summary are also directly
reviewable beside the archives. Final lightweight checks pass (87 tests plus
documentation/configuration); whitespace validation passes. No shipping renderer
or public API files changed. CC-T1–CC-T4 are complete; qualification is rejected
under the unchanged gates. No production integration, merge or publication ran.

## Candidate-scan diagnosis (2026-11-08)

CD1–CD4 implemented under the owner's supplied-plan approval. The new sibling
`demonstrator/candidate-scan-diagnosis` only reads the closed study and existing
binaries. No renderer changes, benchmarks, rebuilds, instrumentation, new samples,
threshold changes, integration, commits, merges or publication were performed.

- Integrity passes: three continuation archives / 4,343 members; all 2,605
  existing identities plus supplemental identities; the unchanged generated
  schedule matches 1,848 completed records, adjacent alternating pairs and every
  raw/fixture hash. Published and archived reports agree. The unchanged reporter's
  10,000-resample output agrees byte-for-byte for both summary.json and report.md.
- Complete outputs: 176 cells / 3,520 pairs, including six null metadata cells;
  original gates remain 162 pass / eight overhead failures / six inapplicable.
  All eight failed intervals include zero. Forty-two applicable cells remain
  timer-limited, with original ratio suppression. All observations are preserved.
- Binary inspection: nm/objdump versions, commands, symbol sizes and disassembly
  retained. False-padding wrapping still has an additional padding predicate,
  scratch-state initialization/cleanup check and a 48-byte larger stack frame.
  No heap scratch allocation on that path is inferred. These compiled differences
  establish plausible added work, not measured causal attribution. Prose remains
  metadata-free even in the nominal padded variant. Order/parity and drift remain
  confounded exploratory comparisons.
- Nine focused tests pass, covering pairing/alternation, missing/duplicate pairs,
  identity/raw/archive rejection, nulls, normalization, timer suppression,
  constant/extreme samples, order/halves and summary disagreement. `task check`
  passes. Matrix construction and report rendering are deterministic. Final
  checks revalidate all 4,343 historical evidence members and 2,605 identities
  unchanged. Existing uncommitted continuation work is preserved; only diagnosis
  sections are appended to its feature documents.

The [diagnosis report](evidence/candidate-scan-diagnosis/report.md) preserves
**retention not established**. Proposed follow-up: separately approved path
isolation with baseline-versus-baseline calibration controls before attribution
or another full qualification. Neither experiment was run. Reproduction commands
are in the [analysis README](demonstrator/candidate-scan-diagnosis/README.md).
Analysis sources, input hashes, machine-readable outputs, source copies and binary
inspection evidence are packaged separately; historical raw archives are unchanged.

Diagnosis final verification: `git diff --check`, explicit new-source whitespace
checks and final documentation/local-link checks pass. Independent packaging with
stable metadata produced byte-identical archives, and each archive/member hash
was read back and verified. The archive index records the final bytes; the output
is separate from all historical archives. No acceptance label was changed.

A fresh-directory execution of the final analysis tool also passes: all matrix,
original-report, presentation, integrity and binary-inspection outputs are
byte-identical to the initial analysis. Final packaging verifies 52 members in
one archive, independently generated twice with identical bytes. SHA-256:
`ad2417fd6463923540c6bef7a818826330bbb791035908777abb105038c0a496`.
Focused tests: 9 passed; repository lightweight tests: 87 passed, plus
configuration and documentation checks. Logs are included in the diagnosis archive.


## Candidate-scan calibration — 2026-11-08

The owner's supplied-plan implementation request explicitly approved CB1–CB4
requirements/design and CB-T1–CB-T5 tasks before implementation. The sibling
[calibration tool](demonstrator/candidate-scan-calibration/README.md) uses only the
existing continuation baseline executable, with identical commands/environment
for both logical arms. Renderer sources, historical tools and archives were not
modified; existing uncommitted continuation/diagnosis work was preserved.

- Preflight verified continuation (4,343 members) and diagnosis (52 members)
  archives, current recorded source/binary identities and exact fixture bytes.
  The authoritative schedule, runtime identity, commands, inherited environment
  fingerprints, source/input hashes and exact archived limits were persisted
  before launch. No build or input regeneration occurred.
- Exactly two correctness and eighty timing processes completed, in the fixed
  seed-73076 balanced adjacent-pair schedule. Correctness geometry/shaping matched
  archived baseline records, timing shaping matched current correctness, and
  lifecycle, timer, floating-point and affinity checks passed. All four operations
  were preserved, including null prose metadata. No failed/ambiguous launch,
  retry, extra sample, warm-up, cache flushing or affinity change occurred.
- Fourteen focused tests passed before measurement, including deterministic
  balance/adjacency/commands, single-reference lifecycle, nulls/normalization,
  timer suppression, extremes, percentile/envelope boundaries, missing/duplicate
  pairs, altered identity/raw/stderr/fixture/schedule/command rejection, synthetic
  prefix recovery and terminal interruption before output creation.
- `task check` passed (87 repository Python tests plus configuration/documentation
  checks), as did whitespace validation. Actual completed-run resume into a new
  directory validated 82 records with fatal supervisor/Popen sentinels: zero
  launches. Recomputed summary, observations and report were byte-identical.
- Supervised process duration totaled 10.104 seconds; maximum sampled RSS was
  34,697,216 bytes and maximum reported high-water RSS was 74,305,536 bytes.
  No deadline or sampled RSS ceiling was exceeded.

Calibration is **unresolved**. Prose reflow's median B-minus-A overhead was
−414.5 ns/paragraph, with 95% interval [−6,296.5, 2,560.0], outside the exact
archived ±4,819.525000000001 envelope. Dense metadata's median was −1,289.5,
with interval [−26,529.5, 13,065.5], within ±101,542.07500000001. Neither target
was timer-limited. Both unchanged-repeat cells were timer-limited and retained
ratio suppression; all eight cells and 160 paired operation observations remain
visible in the machine-readable outputs.

**Retention remains not established.** This result neither changes historical
gates nor establishes equivalence or permits subtracting control estimates from
historical timings. Propose a separately approved measurement-design revision
before path isolation or further qualification: review timing-window resolution
and variability using controls, with new requirements/design/tasks and a fixed
budget before any additional measurement. No such revision is implemented here.
Twenty pairs are not a power guarantee; CPU placement, frequency, thermals and
scheduling remain unmeasured, and order/chronological summaries are exploratory.


Calibration delivery verification: the separate [evidence archive](evidence/candidate-scan-calibration/README.md)
contains 4,589 hash-verified members, including tool/source snapshots, frozen
schedule and identities, historical inputs, environment, attempts/completion
journals, raw stdout/stderr, all observations/reports and verification logs.
Read-back verified every member and archive hash, then rechecked historical
identities unchanged. Archive SHA-256:
`8936d4c066669376cfce4bdacc0bee8dd7f1803d867ea9b0f9a90f755002864b`.
All CB-T1–CB-T5 delivery tasks are complete. No commit, merge or publication occurred.

## Calibration revision execution (MR1–MR4, 2026-11-08)

The owner's supplied-plan implementation request approved requirements, design
and MR-T1–MR-T5 before coding. Historical tools and existing uncommitted work were
preserved. No renderer, build, API, candidate, commit, merge or publication changes.

- Preflight verified continuation, diagnosis and calibration archives and member
  hashes, current source/binary identities, fixture hashes and exact archived
  target limits. No rebuilds or input regeneration were performed.
- All 322 scheduled processes completed once: two correctness processes followed
  by forty contiguous ABBA/BAAB groups per fixture. Each four-group block has two
  of each order; seed 73078 and the complete schedule were frozen before launch.
  Commands/environment were identical between arms. Parent monotonic timestamps,
  sampled RSS, durations and all raw outputs were retained.
- Summed supervised duration: 39.696 seconds. Maximum sampled RSS: 34,672,640 bytes;
  maximum raw high-water RSS: 80,932,864 bytes. No deadline/RSS/lifecycle failures,
  retries, tuning, warm-ups or additional samples.
- Fifteen focused tests passed before launch: deterministic schedule and all 322
  commands, balance/contiguity, constant offset and linear-position drift,
  normalization/nulls, group timer thresholds, extreme values, percentile and
  inclusive envelope boundaries; lifecycle/reference checks; corrupted identities,
  fixture/raw/stderr hashes, missing/duplicate/misordered records, failed and
  interrupted attempts, complete no-launch and valid-prefix recovery.
- Repository lightweight checks passed (87 Python tests plus documentation and
  configuration/evidence syntax checks). Initial whitespace check passed.

Outcome: **unresolved calibration; retention remains not established**. Prose
reflow interval [−7,180, 1,856.75] exceeds the exact archived envelope
±4,819.525000000001 ns/paragraph; median −3,493.5. Dense metadata interval
[−21,943.75, 21,681.25] fits ±101,542.07500000001; median 5,137.25.
Neither target is timer-limited. Both repeat cells are timer-limited and prose
metadata remains null. All eight cells and 320 group-operation observations are
retained. Whole-group bootstrap uses 10,000 resamples, seed 73079 reset per fixture,
shared indices across operations and historical percentile indexing.

Stop here and reconsider measurement procedure before another separately approved
experiment. No historical gates were revised, runs pooled, calibration estimates
subtracted or historical variability claimed explained. Balanced groups cancel
ideal equally spaced linear-position effects, not necessarily real elapsed-time
drift. Forty groups are a fixed budget, not a power/independence guarantee; CPU
placement, frequency, thermals and scheduling remain unmeasured.

Delivery checks completed: independent reanalysis produced byte-identical
observations.json, summary.json and report.md. Completed-run resume validated all
322 records with fatal supervisor/Popen sentinels and zero launches. The
[revision archive](evidence/candidate-scan-calibration-revision/README.md) contains
9,658 members; each was read back and hash-verified. Archive SHA-256:
`b92337dc58d390564870aa74b08b5b426a046daea3819dc7dd56406a4fe6e983`.
Historical archive, source, binary and fixture identities revalidated unchanged.
Check logs, reproducible sources, schedule, commands, fingerprints, parent timestamps,
raw outputs, observations and journals are archived. Final documentation and
whitespace checks cover the delivery records as well as the sibling tool.

## Workstation measurement procedure update (2026-11-08)

Documentation-only update requested by the owner after accepting characterization,
with the correction that all experiments run on this non-dedicated workstation.
Added measurement-procedure.md and appended MP requirements, design direction,
tasks and recommendation. Historical protocol sections, tools and archives remain
unchanged. The procedure records ordinary shared use, available telemetry and its
limitations, genuine reflow batching, separate fresh-process observations, fixed
pilot selection and whole-group analysis. Exact execution parameters remain planned.

Verification: `python3 scripts/check-docs.py` and `git diff --check` passed;
the new procedure also passed an explicit trailing-whitespace check. No runtime
tests, builds or measurements were needed or launched for this prose-only change.

## Offline workstation characterization — 2026-11-08

The owner's supplied-plan request approved WC1–WC4 and WC-T1–WC-T4 before
implementation: existing-evidence analysis and a decision-complete draft pilot only.
Added the isolated candidate-scan-characterization tool and batching-pilot-proposal.md.
Existing uncommitted prior work was preserved. No public API/renderer change, build,
new measurement, commit, merge or publication was performed.

Verified continuation, diagnosis, calibration and revision archives and member
hashes, original pinned identities, schedules, raw records and closed journals.
Validated 1,848 continuation, 82 calibration and 322 revision records; verified all
9,658 revision archive members. Missing or inconsistent inputs stop analysis without
regeneration. Reconstructed all eight archived revision cells, group differences,
summary, observations and Markdown report exactly before adding diagnostics.

The complete JSON/CSV output contains eight cell summaries, 320 group-operation
rows and 1,280 process-operation rows. It includes process duration/midpoint,
chronological position, group span/gaps, B−A midpoint imbalance, normalized timings,
order/half summaries and descriptive Spearman correlations with average tied ranks.
No operation timestamps are inferred. Prose metadata remains null and both repeat
cells remain timer-limited. No significance tests, sample exclusions or causal
attribution were added. Retention remains not established.

Twelve focused tests passed: timestamp arithmetic/unequal spacing, group identities,
normalization/nulls, tied/constant correlations, synthetic offsets and real-time
versus ordinal drift, full matrix/timer flags, all 297 draft commands and balanced
contiguous groups, identical A/B commands/environments, missing/duplicate/misordered
records, altered identities/raw/fixture/schedule/member/archive hashes, failed and
ambiguous journals, and fatal supervisor/process-launch sentinels. An initial test
fixture omitted environment.json; it was corrected before the successful run.
Analysis and focused tests use fatal launch sentinels and perform zero launches.

The draft fixes sizes 1/16/64/256, off/on operation telemetry and a separate original
reference, seed 73080, nine correctness plus 288 timing processes, shared-cache
preparation and the smallest-enabled-size duration/MAD/resource selection rule.
MP-T2 is complete; the proposal portion of MP-T3 is complete, but its approval gate
and MP-T4/MP-T5 remain pending. The new harness and all future measurements require
separate approval. A later calibration must use a separate approved dataset.

Repository lightweight checks (`python3 scripts/check.py`) passed: 87 Python tests,
documentation/local links and configuration/evidence syntax. `git diff --check`
and explicit whitespace checks on new tool/proposal files passed. All 49 files in
the four preexisting historical source/evidence directories match the pre-edit
SHA-256 snapshot; full pinned archive/source/binary/fixture identities also passed
validation. Check logs and the preservation snapshot accompany the analysis output.

Independent full reanalysis passed under fatal launch sentinels: matrix JSON,
process/group/cell CSV, report, pilot schedule, draft protocol, input identities
and integrity record were byte-identical (nine deliverables). Both analyses also
reproduced the archived revision summary, observations and report byte-for-byte.
The 297 proposed commands were serialized and tested only; none were executed.

Delivery: the analysis archive was read back and every member hash verified;
historical identities were revalidated unchanged after packaging. The
[characterization evidence](evidence/candidate-scan-characterization/README.md)
provides the final archive manifest/hash, diagnostic JSON/CSV, report, draft
schedule and read-back log. Archive self-verification is recorded alongside the
archive (not inside itself); the archive contains the completed focused,
lightweight, whitespace, reanalysis and historical-preservation checks. Feature
requirements, design, tasks and verification snapshots are retained with sources.

## Fixed prepared-state batching pilot — actual results (2026-11-08)

The supplied-plan request approved the requirements/design/tasks and exactly one
297-process pilot. The sibling `demonstrator/candidate-scan-batching-pilot` tool
built only its Release `prepared-reflow` target with two workers against existing
baseline archives. Build flags, definitions and include paths matched the original
baseline exactly. Historical validators, supervisor and recovery tools were imported
unchanged. Preflight verified the continuation/diagnosis/calibration chains (6,988
pinned historical identities), plus revision and characterization archive/member
hashes and identities. No dependency regeneration, benchmark smoke or warm-up ran.

Ten focused Python tests passed under fatal launch sentinels, including all 297
command identities, order/balance/contiguity, synthetic orchestration, selection
boundaries, normalization/nulls, offsets/drift, telemetry failures, timer boundaries,
malformed records/hashes/journals and completed resume without launches. `task check`
passed. Real lifecycle acceptance used the nine declared correctness processes.

All **297/297** processes completed validly: nine correctness followed by 288 timing,
with eight contiguous four-process groups per configuration, seed 73080. All nine
correctness outputs passed original-reference geometry, cache and shaping checks;
new configurations passed independent-instance mutation isolation. There were no
retries or extra processes. Affinity and frequency policy were inherited; no tuning,
cache flushing, unrelated workload termination or quiet-period selection occurred.
The first-to-last parent-observed span was 125.464 seconds; summed supervised process
durations were 109.856 seconds. Maximum parent process duration was 2.41336 seconds.

The deterministic result is **no size selected**:

| Enabled size | Median batch ns | Unscaled MAD / median | Maximum parent ns | Maximum sampled RSS bytes | Exclusion |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 133551 | 0.272843 | 71761998 | 28893184 | Duration below 10 ms; MAD ratio above 10% |
| 16 | 2287205 | 0.0286448 | 178398411 | 94572544 | Duration below 10 ms |
| 64 | 9521602 | 0.0116175 | 625396158 | 302641152 | Duration below 10 ms |
| 256 | 37507841 | 0.00512577 | 2413357677 | 1127469056 | Sampled RSS at/above 1 GiB |

All process resource evidence includes correctness. The 4 GiB terminal ceiling and
60-second deadline were respected. RSS observations cannot establish unobserved peaks.
The original's initial/reflow/repeat/metadata cells remain separate; metadata is null.
The report's reference row displays its initial-operation median, not batch reflow.

Raw and normalized process timings, all A/B group means and differences, medians,
unscaled MAD/range/signs, order and first-four/last-four summaries, matched-round
telemetry effects and collection durations are retained in `analysis.json`. The
median enabled-minus-disabled matched-round mean batch differences for sizes
1/16/64/256 were −3727.625/−40531/−19349.125/−37393.125 ns. These are descriptive,
non-simultaneous observations without causal, significance or calibration claims.
Parent snapshots and operation-boundary telemetry retain their sampling limits.

Retention remains **not established**. No provisional throughput size was selected;
this pilot neither qualifies historical results nor supplies a subsequent calibration
dataset. Later calibration requires a separately approved protocol and budget.

Completed-run resume and full reanalysis passed under fatal supervisor/Popen/OS
launch sentinels: **zero launches**, all 297 records revalidated, and `analysis.json`,
`selection.json` and `report.md` were byte-identical. Final lightweight and whitespace
check logs accompany the archive. Archive member read-back and final preservation
results are recorded in the pilot evidence directory's README.

Archive read-back completed successfully: **631 member SHA-256 values verified**,
followed by revalidation of historical pinned identities. See the
[evidence record](evidence/candidate-scan-batching-pilot/README.md) for the archive,
manifest, observations, no-selection decision and read-back log. All pre-existing
historical tools/evidence remained unchanged; specification updates append this
approval and the actual pilot outcome. No subsequent sampling is authorized.

## Fixed batching refinement actual verification — 2026-11-08

Approval: the supplied-plan implementation request, recorded in requirements,
design, tasks and [protocol](batching-refinement-protocol.md) before implementation.
Changed only the sibling `demonstrator/candidate-scan-batching-refinement/`, this
protocol, Feature 073 approval/recommendation/tasks/verification records and the
separate `evidence/candidate-scan-batching-refinement/` delivery. No historical tool,
archive, renderer or public interface was changed.

- Historical archive/member and pinned baseline source/library/binary/fixture/font/
  runtime identities passed pre-build verification, including the completed pilot.
- Isolated Release harness configured and built successfully with two workers and
  baseline compile definitions. Existing baseline dependencies were not regenerated.
  Existing header deprecation/ignored-attribute warnings remain in the build log.
- Ten inherited/adapted synthetic tests and three refinement tests passed under
  fatal launch sentinels. Schedule has exactly 231 unique identities, seven
  correctness first, balanced halves and contiguous four-process groups. Tests cover
  thresholds, normalization, drift/offsets, lifecycle/cache/timer source boundaries,
  optional telemetry, mixed ratio suppression, records/hashes/journals and recovery.
- Additional zero-launch checks rejected altered operation-boundary deltas, accepted
  explicit unavailable raw values/deltas, and archived an ambiguous journal plus
  partial output with incomplete/no-selection reporting. All 23 synthetic forensic
  archive members passed read-back hashes. Test source and logs are retained.
- The single fixed seed-73081 run completed **231/231 validly**: all seven full
  geometry/cache/mutation correctness processes passed before 224 timing launches.
  No smoke, warm-up, retry, replacement or adaptive measurements occurred.
- Selection is **96**, provisional prepared-state throughput among tested sizes.
  Median 14170985.5 ns; unscaled MAD 174587.5 ns; MAD/median
  0.012320068; maximum parent duration 907446534 ns;
  maximum sampled RSS 440905728 bytes, including correctness.
  Correctness and timing resource maxima are separately recorded in analysis.json.
- Full validation and completed-run resume into a fresh directory passed under
  fatal launch sentinels: zero launches and byte-identical analysis.json,
  selection.json and report.md. Every raw output, telemetry snapshot, attempt,
  command/environment identity, normalized observation and descriptive group/order/
  half/matched-round summary is retained in the archive.
- `task check` and `git diff --check` passed before delivery. Final archive read-back
  and post-delivery lightweight results are recorded beside the archive manifest.

Retention remains **not established**. The historical 297-process no-selection
result remains unchanged. No calibration, candidate comparison, commit, merge or
publication was performed or authorized. The work stops at evidence delivery.

Final archive delivery passed: **500/500 member hashes** read back successfully;
historical identities remained unchanged. The archive contains the specification
snapshot immediately before final packaging; this final checkpoint is recorded in
these repository records and the adjacent delivery log. Completed-run resume
launched nothing and reproduced all three deliverables byte-for-byte.

## Prepared-state calibration at 96 — 2026-11-08

Approval: the owner's supplied-plan implementation request covers PC1–PC5 and
PC-T1–PC-T5 in [the fixed protocol](prepared-calibration-protocol.md), including
one 483-process execution and evidence delivery. No shipping interfaces changed.
The sibling [experimental tool](demonstrator/candidate-scan-prepared-calibration/README.md)
reuses unchanged refinement and original executable bytes; nothing was rebuilt.

Actual results:

- Historical archive/member and pinned source, executable, libraries, fixture,
  font and runtime identities verified before launch. All historical tools and
  archives remain preserved. Frozen context includes exact tolerances, commands,
  schedule, Python/kernel/environment identities, inherited affinity and protocol.
- Thirteen offline tests passed under fatal subprocess/supervisor sentinels.
  They cover 483 unique identities, deterministic balanced contiguous groups,
  arm command/environment equivalence, lifecycle/cache/timing/normalization and
  optional telemetry/deltas; zero/offset/drift estimators, reproducible bootstrap,
  percentile indexing, inclusive boundaries, timer suppression and non-veto;
  corrupted hashes/records, terminal/resource/ambiguous/partial attempts,
  validated-prefix/completed recovery and forensic archive member read-back.
- Exactly **483/483 valid processes**, with 483 attempted-launch journal entries:
  three correctness first in generator order, then 480 timing processes (forty
  four-process groups per configuration). Correctness passed full reference
  geometry/generation and batch preparation/cache/geometry/mutation isolation
  before timing. No smoke, warm-up, retry, replacement or adaptive samples ran.
  Serial execution used the existing lock, inherited workstation policy, 60-second
  deadline and 4 GiB sampled-RSS ceiling during ordinary shared use.
- The required prepared-reflow interval is [-756.8932291666666,
  673.1276041666667] ns/paragraph, median -326.82552083333337; dense metadata is
  [3664.0, 25446.0], median 15477.5. Both fit the exact verified tolerances
  4819.525000000001 and 101542.07500000001 respectively, without timer limitation:
  **resolved-prepared-state-control**. Original prose reflow's descriptive
  [-26266.75, 6452.0] interval fails its envelope and cannot veto resolution.
- All nine cells, original prose metadata nulls, reference initial/reflow/repeat/
  metadata, every raw/normalized observation and group arm mean/difference,
  median/unscaled MAD/range/signs, order/half summaries, ratio null reasons/counts,
  operation telemetry, parent snapshots and resource evidence are retained.
  Ratios are descriptive and never bootstrapped; repeat cells are timer-limited.
- Correctness and timing resource maxima remain separate. For batch prose,
  maximum parent durations were 949142010 and 501321981 ns and sampled RSS maxima
  were 438665216 and 281038848 bytes respectively. The batch executable exposes
  no high-water RSS; this unavailable reason is explicit. Original reference
  high-water observations remain recorded separately from sampled RSS.
  Summed supervised duration for all 483 processes was 114.53244208400065 seconds.
- Completed-run resume into a fresh directory passed under fatal launch sentinels
  with **zero launches**. Full validation and reanalysis reproduced analysis.json,
  decision.json and report.md byte-for-byte. No completed observation was replaced.
- Focused tests and repository `task check` passed. These isolated experimental
  additions use the Light verification profile; shipping C++/Qt was unchanged.
  Final check logs and archive read-back are delivered with the new evidence.

Retention remains **not established**. Only design of a separately approved
prepared-state path-isolation experiment with contemporaneous controls is
recommended. No candidate comparison, renderer/public API change, further
measurement, commit, merge or publication occurred. Historical gates and findings
remain unchanged; no historical variability explanation is claimed.

Final delivery checkpoint: **1001/1001 archive member hashes** passed read-back;
all pinned historical identities were revalidated unchanged. The new archive
contains both reused executable bytes, new tooling, frozen context and identities,
483 raw outputs/stderr pairs, telemetry/journals, complete analysis/decision,
specification snapshot and check logs. Historical archive contents remain in their
original archives and are referenced by verified hashes; extracted historical input
copies are excluded from the new archive. The specification snapshot precedes this
final checkpoint and PC-T5 completion. The adjacent delivery log records archive
read-back and final document/whitespace checks. No additional process was launched.

Evidence: [report](evidence/candidate-scan-prepared-calibration/report.md),
[decision](evidence/candidate-scan-prepared-calibration/decision.json),
[archive manifest](evidence/candidate-scan-prepared-calibration/archives.json).

## Next path-isolation protocol drafting — 2026-11-08

The owner explicitly approved both committing the completed calibration and
**designing** the next experiment. Calibration was committed as `f7879b3`, with
staged whitespace validation and previously recorded functional/evidence checks
preserved. No push, merge or publication was performed.

Draft PI1–PI6, design and tasks are in the
[path-isolation proposal](prepared-path-isolation-proposal.md). Source-only
inspection confirmed C's pre-loop candidate state, its already-conditional guards
and reserve, and the read-only span predicate. The proposed private dispatch/split
makes compiler/code-layout effects an explicit limitation. None of the proposed
split, drivers, diagnostic copies, builds, functional checks or timing runs exists
as new implementation under this design-only authorization.

Actual draft verification: `python3 scripts/check-docs.py` passed; `git diff --check`
passed; new proposal final-newline/trailing-whitespace checks passed. Budget
arithmetic verified: six functional + 72 original-contract correctness + three
prepared correctness + (two modes × six configurations × forty groups × four
processes) = 2,001 proposed executable processes. These are planned counts, not
observations. Runtime tests were not rerun for these prose-only changes. PI-T1 is
complete; PI-T2–PI-T6 remain pending. Approval of this concrete protocol is required
before implementation or execution. Retention remains **not established**.

## Prepared-state path-isolation execution — 2026-11-09

The supplied-plan implementation request approved PI1–PI6, design, PI-T2–PI-T6 and
the unchanged 2,001-process budget. Source/tooling, build workspace, output and
evidence use the new `candidate-scan-prepared-isolation` sibling names. No shipping
source, public API, package version or historical evidence was changed.

Preflight verified 7,030 historical identities and the refinement's 7,046 pinned
identities, then froze 49,918 reused/new input identities. Historical archives were
read back before builds. The unchanged B/C original drivers and B prepared driver
were reused. Matched C/I prepared and I original drivers were built with two
workers; only I's changed SkParagraph archive was rebuilt for timed use. Separate
C/I diagnostic copies carry the scanner/fallback instrumentation. Driver flags
match; no LTO or unrelated flag changes were introduced.

The mechanical source audit confirms exact B false-wrapper body preservation,
including repeated predicates, and C padded-algorithm preservation modulo the
private helper and redundant outer predicate. ScanBound and other implementation
files remain unchanged. Final disassembly confirms an entry predicate branches to
a private out-of-line helper, with no candidate allocation/cleanup or numerical
guard instructions in the false wrapper. Measured fixtures were explicitly checked
against the actual predicate: prose has no spans; dense has spans with zero
horizontal/vertical padding, and metadata mutation changes identity only.

All six functional processes passed, including vertical-only padding and an
injected late fallback through the actual extracted scanner. All 72 original
correctness processes preserved archived geometry, glyph/source mappings,
generation and cache expectations. All three prepared correctness processes
preserved independent instances, geometry, cache sharing and mutation isolation.
The complete 81-result gate passed before any timing process.

Exactly **2,001 attempted and completed processes** were retained: six functional,
75 correctness and 1,920 timing. The schedule used seed 73084, twelve configurations
and forty balanced contiguous four-process groups each. No warm-up, retry,
replacement, discarded observation or adaptive extension occurred. Execution used
the existing lock and ordinary shared-workstation conditions. Per-process resource
maxima were:

| Stage | Processes | Maximum wall seconds | Maximum sampled RSS bytes |
| --- | ---: | ---: | ---: |
| Functional | 6 | 3.9847375440003816 | 25,976,832 |
| Correctness | 75 | 4.9911766370000805 | 443,731,968 |
| Timing | 1,920 | 0.5232672920001278 | 281,915,392 |

All were below the 60-second and 4 GiB limits. Sampling does not establish
unobserved RSS peaks. Parent telemetry and unavailable reasons are preserved.

Analysis used the fixed normalized four-process differences and 10,000 whole-group
bootstrap draws with seed 73085 reset per configuration. All six contemporaneous
self-target intervals fit their exact historical diagnostic tolerances, with no
target timer limitation. The outcome is **mixed diagnostic support**:

| Target | I−C median ns/paragraph | I−C 95% interval | I−B median ns/paragraph | I−B 95% interval | Diagnostic support |
| --- | ---: | --- | ---: | --- | --- |
| Prepared prose reflow, 96 | 317.5078125 | [-700.3125, 921.578125] | 173.75520833333334 | [-743.6328125, 945.1171875] | No |
| Original dense metadata | -48073.25 | [-63191.75, -24420.0] | -11001.5 | [-23239.0, -4792.75] | Yes |

Both residual intervals fit their respective envelopes, but prose's I−C interval
includes zero. This does not establish absence of an effect. Dense metadata meets
both diagnostic criteria. Dense repeat cells remain timer-limited and descriptive;
prose metadata nulls are retained in correctness observations. All thirty cells,
raw/normalized observations, order/half summaries, ratios and resource evidence
are preserved. No pooling, subtraction, equivalence or aggregate speedup is claimed.
Code layout and dispatch also changed; no stack-only causal attribution follows.

Fifteen focused offline tests passed under fatal launch sentinels before execution.
An initial offline-test adaptation had two stale calibration-specific expectations;
these were corrected before freezing. An initial audit-tool import name collision
was likewise corrected before audit evaluation. Neither involved an experimental
executable launch. The initial and passing test logs are retained. Completed-run
recovery, byte-identical reanalysis and final delivery checks are recorded below
when complete.

Result: stop this iteration. **Retention remains not established.** No additional
experiment, production integration, commit, push, merge or publication was performed.
Evidence: [report](evidence/candidate-scan-prepared-isolation/report.md) and
[decision](evidence/candidate-scan-prepared-isolation/decision.json).

Delivery checks completed before archiving: full-run validation passed;
completed-run resume launched zero executables and reproduced `analysis.json`,
`decision.json` and `report.md` byte-for-byte. A second independent reanalysis was
also byte-identical; deliberate archive/member corruption was rejected under fatal
launch sentinels. `task check` passed documentation, syntax and all 87 repository
Python tests. `git diff --check` passed. A supplementary scan found two
whitespace-only lines in the frozen offline test; its exact executed bytes will be
archived before presentation-only cleanup, with old/new hashes recorded alongside
the final delivery checkpoint. No executable or measurement changes are involved.
The complete 757 MiB analysis is retained inside the archive and as a compressed
sidecar, whose decompressed bytes are verified against the original.

Final delivery checkpoint: **4,257/4,257 member hashes** passed read-back across
ten archives using the historical 64 MiB member grouping convention. All 4,256
members of the first verified single archive remain byte-identical; the additional
member is the multipart packaging tool. The first archive is preserved in the new
build workspace. The compressed analysis sidecar's decompressed SHA-256 matches
the original analysis. Historical input identities were revalidated unchanged.
The archives include frozen context, attempted/completed journals, every raw output,
binary bytes, source/diagnostic patches and copies, build/audit logs, dependencies
or verified historical references, analyses and check logs. The specification
snapshot precedes this final checkpoint and PI-T6 completion.

After successful frozen-input recovery and archiving, only trailing spaces on two
blank lines in the delivered offline test were removed; AST equality was verified.
The exact frozen source remains in archive member `tool/test_isolation.py` and a
new workspace copy. [Cleanup hashes](evidence/candidate-scan-prepared-isolation/source-cleanup.json)
record both versions. Strict identity replay requires the archived source version;
current runtime executables, measurements and frozen manifests were not altered.
Final tracked and new-file whitespace checks passed. No additional experimental
process was launched. PI-T2–PI-T6 are complete.

Delivery: [archive manifest](evidence/candidate-scan-prepared-isolation/archives.json),
compressed full analysis (removed artifact: `evidence/candidate-scan-prepared-isolation/analysis.json.gz`),
[report](evidence/candidate-scan-prepared-isolation/report.md),
[decision](evidence/candidate-scan-prepared-isolation/decision.json).

## Architecture decision review — actual verification, 2026-11-09

The owner's supplied-plan request approved AR1–AR4, design and AR-T1–AR-T4.
Evidence cutoff and starting HEAD were `ba843e0`; the initial working tree was
clean. This review changes only the specification index and Feature 073
requirements, design, tasks, migration and this verification record.

Reviewed the original requirements, audit/decision history, correctness and
boundary support, scale/performance recovery, phase/ownership/runtime findings,
scanner diagnosis and latest path-isolation report. Cross-checks read existing
JSON rather than rerunning analyses:

- Boundary support records 751 fixtures/775 blocks, 120 native passes, historical
  drawable/window ratio 1, unavailable ratios 1.25/1.5/2 and no backend selection.
- GL/Vulkan scale records agree on desktop 1.25, 800×600 buffer/window and
  640×480 viewport. Historical “DPR 1” is reconciled as a ratio, not desktop scale
  or equal Qt physical font sizing. Compositor sampling remains unknown.
- Continuation summary has 176 cells: 162 pass, eight regression-fail and six
  not-applicable, with retention false. The latest decision is complete with
  mixed diagnostic support and retention false; report intervals preserve the
  distinction between dense metadata and prepared prose.
- Native summary contains 324 original processes (323 completed, one failed) plus
  one separate completed post-reboot retry. Four completed original processes
  have feedback gaps. The retry's 300 presented samples and p95 16.799 ms still
  fail the 16.6675 ms refresh target. It neither erases the original failure nor
  repeats the other four gaps. Vulkan GPU elapsed remains unavailable.
- Read frozen archive member `tool/test_isolation.py` from multipart archive 010;
  its SHA-256 matches both the archive file map and `source-cleanup.json`
  (`2a3de11b6c4a78bbc942be68ed48f25dc13fde4eac9e9ba8a0b259a9be0de691`).
  The delivered source hash also matches the cleanup record and parsed ASTs are
  equal. This was a targeted source-provenance check, not a complete archive
  revalidation. No frozen runner was imported or executed.

Apparent contradictions were resolved by mechanism (reservation trial versus
approved shaping boundaries), time (pending earlier visual review versus later
limited owner acceptance), configuration (SDL ratio versus desktop scale) and
cohort (original versus post-reboot). Genuine gaps remain blockers: minimum-Qt
Vulkan shutdown, missing feedback, full tables/cross-block selection, comparable
scale coverage and historical source unavailability. No new causal conclusion,
quality tolerance, support relaxation or production qualification was adopted.

Actual checks:

- `python3 scripts/check-docs.py`: passed current 1.18.0 documentation and local
  links. An additional read-only heading check resolved every fragment link in
  the updated migration record and index.
- `task check`: passed once, including documentation, configuration/evidence
  syntax and all 87 Qt-independent Python tests. No runtime tests were added or
  run; the test suite's publication messages are fixture output, not publication.
- `git diff --check` and a changed-tracked/new-file trailing-whitespace and conflict
  marker scan: passed. No new files were introduced.
- Manual gate review: every R1–R8 has explicit status, tested configuration,
  evidence and remaining limitation. The sole recommended milestone traces to
  unmet R2/R5 comparable-scale prerequisites and retains R3/R6 invariants.

The comparable-scale diagnostic-design milestone is **proposed and awaiting
approval**. This review performed no builds, new measurements, historical runner
execution, analysis regeneration, archive mutation, renderer changes, commit,
push, merge or publication. No broader check was repeated merely to record its
result; final verification-record edits received lightweight checks only.

## Coordinated scale study preparation — 2026-11-09

The supplied implementation plan approves SS1–SS5 and SS-T1–SS-T5. Exact Qt
6.8.0/6.12.0 and pinned explicit-boundary Skia instrumented viewers build with two
workers against retained libraries. Archived fixture/font/source checks and
historical Qt library hashes pass. Forty-five offline fixture observer checks
preserve checked geometry/shaping and pass coordinate, containment and source-copy
assertions; fourteen supervisor tests pass. The 690-command schedule is frozen.

[Evidence](evidence/scale-study/README.md) records original DP-1 scale 1.25 and the
preparation identities. No graphical study processes have launched; first-scale
coordination is pending. Fresh, transition and comparability results are untested.
No production qualification, backend selection, commit or publication occurred.

## Coordinated scale study terminal delivery — 2026-11-09

The owner confirmed desktop scale 1; read-back verified DP-1 before launch. Exactly
one graphical process ran: Qt 6.8.0, distance-field, OpenGL, document. It recorded
exit 0, 60 motion frames, exact captured-pose/replay/reset comparisons, passing
inverse-coordinate/object-containment checks and exact source in both selection
directions. Ten captures and complete stdout/Wayland traces are retained.

The frozen supervisor then raised `surface/output association missing or not DP-1`
because its parser accepts only wl_output names. Actual Qt 6.8 protocol names the
output through zxdg_output_v1. Offline read-back proves output identity using
get_xdg_output binding, name and surface enter; this does not turn the terminal
failed attempt into a pass. One cell is failed; 689 are untested. No retries,
replacement samples, later scales or transition windows were launched. Process
wall duration and sampled RSS were not persisted before the exception and remain
unknown; the viewer's monotonic exit record is retained separately.

The owner restored 1.25; wlr-randr read-back matches the complete original output
configuration. Frozen-input identities, historical evidence and raw captures were
verified; terminal resume rejects launch under a fatal process-launch sentinel.
The original validator failure reproduces offline. Raw evidence and frozen
sources/binaries/libraries/fonts have archive hashes and member read-back.
The agent inspected the contact sheet; owner visual acceptance, comparability and
transition qualification remain untested. See the [consolidated report](evidence/scale-study/README.md).

Final repository Light/document/link and whitespace results are recorded below.

Final checks: `python3 scripts/check.py` passed documentation/local links,
configuration/evidence syntax and all 87 repository Python tests. Tracked diff and
modified/new text-file whitespace checks pass. The check log (removed artifact: `evidence/scale-study/light-check.log`)
and [whitespace result](evidence/scale-study/whitespace-check.json) are retained.
No shipping files changed and no commit or publication occurred.

## Corrected scale-study preparation — 2026-11-09

Following explicit owner approval, a sibling supervisor fixes wl_output/xdg-output
identity resolution and persists process facts before validation. Eighteen offline
tests pass, including the entire retained first attempt, negative identity cases
and failed-result/terminal-recovery recording. Original frozen inputs and evidence
hashes are unchanged. Existing verified viewers/libraries are reused byte-for-byte.
The corrected 690-process schedule is frozen; one historical attempt plus this
study is bounded to 691 launches. Original output scale remains 1.25. The owner
confirmed 100%, read-back passed, and fresh execution began. See the
[corrected study](evidence/scale-study-v2/README.md) for actual set results.

### Corrected study: 100% fresh set

Completed and archived/read back: 136 passed, 30 Qt 6.8 Vulkan shutdown failures
(signal 11), four dependent document recreations skipped, 166 launched processes.
Every scheduled 100% cell is accounted for. Qt 6.8 OpenGL, Qt 6.12 all modes/APIs,
and Skia both APIs pass. Capture hashes, frozen identities and journal results
validate. Representative Qt/Skia document mappings at this desktop scale are 1:1.
The contact sheet was inspected by the agent; no owner visual acceptance is inferred.
See the [100% set](evidence/scale-study-v2/sets/100/set-validation.json).

### Corrected study: 125% fresh set

Owner handoff/read-back passed. All 170 cells are accounted for: 136 passes,
30 Qt 6.8 Vulkan shutdown failures and four dependent recreations skipped;
166 launches. Capture hashes, frozen identities and archived member read-back pass.
All ten stationary document cases establish unequal nominal physical sizes:
Qt 27.5 versus Skia 22 physical pixels for the nominal 22-unit font, with zoom 1.
The viewport/window/buffer mappings have exact integer dimensions, so rounding
cannot explain the difference. Comparability fails independently of the retained
correctness passes. Contact sheet inspected by the agent, not owner acceptance.
[Dimensional evidence](evidence/scale-study-v2/sets/125/physical-mappings.json)
and [set results](evidence/scale-study-v2/sets/125/set-validation.json) are retained.

### Corrected study: 150% fresh set

Owner handoff/read-back passed. All 170 cells are accounted for: 136 passes,
30 Qt 6.8 Vulkan shutdown failures (signal 11) and four dependent recreations
skipped, from 166 launches. Frozen inputs, capture hashes and archive read-back
validate. Qt 6.8 OpenGL, Qt 6.12 all configurations and Skia both APIs pass.
All ten stationary document cases retain a physical-size mismatch: nominal font
height 33 pixels in Qt versus 22 in Skia. SDL surface-width rounding accounts for
0.5 physical pixel horizontally, not the exact 50% vertical size ratio. No renderer
or font adjustment was made. Contact sheet inspected; no owner acceptance inferred.
[Set results](evidence/scale-study-v2/sets/150/set-validation.json) and
[dimensional evidence](evidence/scale-study-v2/sets/150/physical-mappings.json).

### Corrected study: 200% fresh set and live startup

Owner handoff/read-back passed. Final fresh set: 136 passed, 30 Qt 6.8 Vulkan
shutdown failures and four dependent recreations skipped; 166 launches. All fresh
cells across four scales are accounted for: 544 passed, 120 failed, 16 skipped.
Frozen identities, capture hashes and archive read-back pass. At 200%, stationary
document mappings in all ten configurations show nominal font height 44 physical
pixels in Qt versus 22 in Skia, with no rounding ambiguity. Agent inspected the
contact sheet. [Set evidence](evidence/scale-study-v2/sets/200/set-validation.json)
and [mappings](evidence/scale-study-v2/sets/200/physical-mappings.json).

Ten persistent bidi-objects windows launched once and reached live-0 at 200%.
Their initial inverse-coordinate, object-containment and bidirectional-source
checks pass. Windows remain alive awaiting live-1 at 150%; transitions and final
shutdown results remain pending. The original restoration setting remains 125%.

### Live handoff race, preservation and prepared repair

At live-5 the reader saw the confirmation file before JSON serialization completed.
The supervisor stopped and killed all ten windows. Fresh results are unchanged:
544 passed, 120 Qt 6.8 Vulkan shutdown failures and 16 skipped recreations. Ten
live attempts are failed due to harness interruption. Fifty checkpoints and ten
exact repeated-125% states are retained; twenty final checkpoints are untested.
Eight retained SDL checkpoint mappings differ in nominal physical size from fresh
windows at the same desktop scale. Full output restoration to 125% is verified.
Terminal evidence/archive read-back and the [checkpoint review](evidence/scale-study-v2/terminal/live-checkpoints.json)
retain these distinctions. No graphical retry ran.

The sibling atomic publisher passes eleven focused tests, including a deterministic
reproduction of the old race, paused writers and concurrent publication. Final
records are exposed only after serialization and file sync, with no overwrite.
The [live-only continuation](evidence/scale-study-live-recovery/README.md) is frozen:
ten proposed windows, 685 total launches including history, below the 691 ceiling.
Prior frozen identities, terminal journals, capture hashes and restoration validate.
The approval gate rejects execution under a fatal launch sentinel. Execution scope
approval remains pending; the already completed fresh matrix is not scheduled again.

## Completed coordinated scale study — 2026-11-09

The owner approved the ten-window replacement pass. Atomic handoffs completed all
seven checkpoints in all ten persistent windows. Seventy semantic/coordinate/
containment checks pass; all thirty repeated-state comparisons match exactly.
Eight processes shut down normally; Qt 6.8 Vulkan distance/curve exited with
signal 11. Original DP-1 scale 125% is restored, with complete output read-back
matching the original configuration. No windows were recreated during this pass.

Consolidated logical schedule: **552 passed, 122 failed, 16 skipped** across 690
cells. This uses the complete fresh matrix (544/120/16) and completed live pass
(8/2/0). Eleven superseded harness-failed attempts remain separate diagnostics.
Actual launches across all runs: **685**, below 691. Conservative automated time
including historical failure reservations is 1409.077 seconds, below four hours;
explicit human waits and builds are excluded. No performance inference is made.

Ten lower-scale SDL live checkpoints have different inferred nominal physical
sizes from fresh windows at the same settings. All traces retain their initial
fractional preference. Fresh comparability fails above 100%; semantic repeatability
does not close that gate. No owner visual acceptance, backend selection or
production qualification is claimed. See the [consolidated report](scale-study-results.md).

Frozen inputs, historical evidence, complete journal recovery and duplicate-launch
rejection under a fatal sentinel validate. Seventy final live capture hashes and
all archive members pass read-back. The agent inspected the raw-buffer contact
sheet; it is not a compositor screenshot. Final Light checks are recorded below.

Final Light verification: `python3 scripts/check.py` passes documentation/local
links, evidence/configuration syntax and all **87 repository Python tests**.
Final log (removed artifact: `evidence/scale-study-live-recovery/final-light-check.log`). Focused repair
coverage remains eleven passing tests; sources did not change after that run.
Tracked-diff and modified/new text whitespace checks pass. No shipping files,
commits, merges or publication were changed or performed.

## Scale-contract implementation — 2026-11-09, final execution pending

Owner-approved scope: [protocol](scale-contract-protocol.md). Implemented isolated
SDL3 3.4.18 integration and shared mapping, generation-tagged captures, exact-Qt
instrumentation, toolkit probes, bounded diagnostic/final supervisors and separate
physical/raster reporting. Shipping code and frozen historical inputs are unchanged.

Actual verification: C++ coordinate checks pass; eight new Python checks pass;
existing atomic-handoff and v2 runner tests pass. Exact Qt 6.8.0/6.12.0 and SDL3
candidate builds pass with two workers. All fifteen offline fixture checks pass
for each of the three builds (45 checks). Final implementation Light checks pass;
tracked and new-file whitespace checks pass. Mapped minimal probes also build for
both Qt versions and SDL2/SDL3.

Ten diagnostic launches are preserved. d005 exposed a one-frame stale-scroll
mapping in the initial adapter; the correction passed d006, then final OpenGL,
Vulkan and Qt instrumentation smokes d008–d010 exited cleanly with original replay,
reset and source assertions. A single mapped SDL3 probe received fractional-scale
updates through 125 → 150 → 125% with matching buffer extents and unchanged process.
This is diagnostic coverage, not completion of the four-scale matrix.

The final candidate and 690-cell schedule are frozen at
`build-ci/073-scale-contract-run`; no final cells have launched. The owner has been
asked to set DP-1 to 100%; execution awaits that handoff. Original 125% was read
back after the diagnostic reverse transition. All diagnostic windows are closed.
Complete matrix, ten-window transitions, final contact sheets/archive read-back
and final restoration remain pending. No commit, push or publication occurred.
See [evidence](evidence/scale-contract/README.md).

## Final 100% set — completed 2026-11-09

Owner confirmed DP-1 at 100%; identity and scale were read back before execution
and between cells. The frozen candidate was unchanged. All 170 scheduled cells
are accounted for: 166 launches, **135 passes, 31 failures, four dependent skips**.
Thirty failures are the known Qt 6.8 Vulkan signal-11 shutdowns with captures
retained. Cell 014 (Qt 6.8 distance/OpenGL, whole-lam-alef) stopped during motion
at frame 28 and hit the ten-second operation deadline; it retains its partial
trace and stationary capture, with no retry or replacement. All independent
cells continued. Both SDL3 Skia backends passed all fifteen fixtures and two
recreations. All Qt 6.12 configurations passed.

All **1,635 captured mapping observations** satisfy separate physical-mapping and
raster-density assertions at 100%. This covers obtained captures, not the missing
operations in cell 014. Frozen identity verification and completed capture-hash
read-back pass. The 125%, 150%, 200% and persistent-window sets remain unexecuted;
no all-scale comparability or transition gate is declared passed.

All windows are closed. The owner has been asked to set 125% for the next set;
latest verified scale after this set is 100%, so final restoration is not yet
claimed. See [cell accounting](evidence/scale-contract/fresh-100-summary.json).

## Final 125% set — completed 2026-11-09

Owner confirmed the requested 125% handoff; DP-1 identity/scale read-back passed
before and throughout execution. All 170 cells are accounted for: 166 launches,
**136 passes, 30 failures, four dependent skips**. All failures are Qt 6.8 Vulkan
signal-11 shutdowns; no operation deadlines occurred in this set. Both Qt 6.8
OpenGL configurations, all Qt 6.12 configurations and both SDL3 Skia backends pass
all fifteen fixtures and their two dependent document recreations.

All **1,644 captured mapping observations** pass separate physical-mapping and
raster-density assertions. Baseline Qt and SDL3 Skia records agree: 800 × 600
logical/surface extent, 1000 × 750 buffer, 1.25 forward scale (nominal 22 units →
27.5 buffer pixels). Frozen identities and completed capture hashes verify.
[Cell accounting](evidence/scale-contract/fresh-125-summary.json).

Cumulative final execution: 332 launches, 271 passes, 61 failures and eight skips.
The 150%, 200% and ten-window transition pass remain pending. All windows are
closed; latest verified scale is 125%, matching the original setting. The owner
has been asked for 150% next; this is not final restoration or all-scale acceptance.

## Final 150% set — completed 2026-11-09

The owner confirmed 150%; DP-1 identity and scale were read back before execution
and between cells. All 170 scheduled cells are accounted for: 166 launches,
**136 passes, 30 failures, four dependent skips**. All failures are the known Qt
6.8 Vulkan signal-11 shutdowns. Both Qt 6.8 OpenGL configurations, all Qt 6.12
configurations and both SDL3 Skia backends pass their fixtures and recreations.
No operation deadline occurred in this set.

All **1,644 captured mapping observations** pass separate physical-size and
raster-density assertions. Baseline Qt and SDL3 records agree on the 800 × 600
logical surface, 1200 × 900 buffer and 1.5 forward scale (22 nominal units → 33
buffer pixels). Frozen inputs and completed capture hashes verify.
[Cell accounting](evidence/scale-contract/fresh-150-summary.json).

Cumulative final execution: 498 launches, 407 passes, 91 failures and twelve
skips. The 200% fresh set and ten persistent windows remain pending. All windows
are closed; latest verified scale is 150%. The owner has been asked for 200% next.
Final restoration to the recorded 125% setting remains a required delivery step.

## Final 200% set and live start — 2026-11-09

200% completed: 166 launches, **136 passes, 30 failures, four dependent skips**.
All Qt 6.8 OpenGL, Qt 6.12 and SDL3 Skia configurations pass. Of the thirty Qt 6.8
Vulkan failures, cell 562 (curve/padded) also hit an operation deadline during the
selected capture, and cell 563 (curve/adjacent) failed motion replay before its
signal-11 exit. The latter trace includes a Space key event (keycode 57), and
scroll advances beyond the scripted steps; interactive motion contaminated that
attempt. Neither cell was retried. The other 28 failures are shutdown-only.
All 1,636 obtained mapping observations pass physical and density assertions.
[Accounting](evidence/scale-contract/fresh-200-summary.json).

Complete fresh matrix: **543 passes, 121 failures, sixteen dependent skips**, 664
launches. All 6,559 obtained capture mappings pass physical-size and density
assertions; incomplete capture sequences remain failures. Frozen inputs and
capture hashes verify. No replacement cells were launched.

Ten persistent windows started once at 200%. All initial checkpoints pass mapping,
selection and containment checks, and all ten captures exactly match the fresh
200% bidi-objects captures. [Initial audit](evidence/scale-contract/live-0-summary.json).

At live-1 (150%), all ten retain scale 2 and 1600×1200 buffers. Physical sizing,
inverse mapping, containment and exact copied-source checks pass, with unchanged
window IDs, but **raster density and exact fresh-capture equivalence fail**.
The raw Qt 6.8/6.12 and SDL3 traces show output logical-size updates to 2560×1440,
yet only the initial preferred_scale(240), with no new fractional preference.
This locates the missing notification at the protocol boundary in this run; it
is not yet a complete minimal-reproduction attribution. Continue all obtainable
checkpoints without replacing windows. [150% live audit](evidence/scale-contract/live-1-summary.json).

The live supervisor remains active (exec session 97299), waiting for live-2 at
125%. All ten windows must remain open. Original 125% restoration is still pending
completion of the live sequence; no final acceptance is claimed.

## Scale-contract bounded delivery — complete, acceptance blocked

All four fresh sets and all seventy checkpoints in ten unchanged persistent
windows have completed. All thirty repeated-scale comparisons pass. Final schedule:
551 runner-assertion/exit passes, 123 failures, sixteen dependent skips (674
launches). Eleven preserved diagnostics bring the total to **685/750 launches**.
Recorded automated time is **1,278.612 seconds**, within four hours.

Physical mapping assertions pass for all 6,629 obtained capture observations.
Fresh raster-density assertions pass for all 6,559 observations; live density
passes only twenty 200% checkpoints and fails fifty lower-scale checkpoints.
Exactly twenty live captures match their same-scale fresh counterparts; fifty do
not. All seventy inverse/source/containment checks pass in the same window IDs.
Three fresh cells have incomplete/contaminated correctness coverage (014, 562,
563). Lifecycle counts: 551 exit 0, 121 signal-11 exits, two deadline kills.
No failure was retried or relabeled successful.

Minimal SDL3-only diagnostic d011, starting at 200%, reproduces the missing
fractional preference after 150% and 125% output updates. Its incoming Wayland
trace retains preferred_scale(240); SDL queries retain density 2. The same probe
started at 125% in d007 received both fractional updates correctly. This supports
external compositor/protocol-path attribution on labwc/wlroots 0.20.2 with the
recorded NVIDIA runtime, without asserting a particular source-code cause.
No toolkit/compositor patch or rendering-scale override was introduced.

Original DP-1 configuration restored to 125% and compared exactly with its initial
record; all windows closed. Archive read-back verifies **9,599 members**, fourteen
parts and the concatenated SHA-256. Raw traces/captures, source/runtime identities,
failed attempts and contact sheets are preserved. The agent inspected fresh and
live contact sheets; owner visual acceptance remains separate.

[Final findings](scale-contract-results.md) record the external notification fix,
authorized follow-up verification, minimum-Qt Vulkan lifecycle and three incomplete
cells as remaining prerequisites. Architecture/backend selection and production
qualification remain blocked. No commit, push or publication was performed.

## Repository storage safeguards — actual verification, 2026-11-09

Base: refreshed `origin/main` at `a018b22`. The focused branch selectively ports
storage safeguards from `eeb0ce0`; the research branch and its unpublished work
remain unchanged. No scale-contract implementation, baseline or results are added.

- Focused storage suite: **7 tests pass**, covering all configured archive,
  binary, capture and raw-output extensions (including uppercase), `.tgz`,
  extensionless ELF, versioned libraries, exactly 1 MiB and one byte above it,
  permitted source fonts/images/reports, deleted paths and temporary Git repos.
- Git fixture checks pass: ignored outputs are excluded, non-ignored untracked
  archives fail, and a force-added `.tgz` fails from the exported staged blob
  even after the working file is removed.
- `python3 scripts/check.py`: **94 tests pass**, with repository storage,
  documentation links and configuration/evidence syntax checks passing.
- `git diff --check`: passes. Diff inspection finds no shipping source,
  dependency version, release asset or CI classification changes.
- Active GitHub ruleset requires a PR, resolved review threads and successful
  `packaging (minimum)` / `packaging (development)` checks with strict base
  freshness. No approving review count is required. Protections remain enabled.

Hosted Full verification and protected squash merge are pending at this commit.
Deleted SDKs were not rebuilt locally solely to duplicate hosted verification.
Prior cleanup statistics are historical; this change performs no history rewrite,
renderer experiment, external upload or release publication.

## Research branch integration — 2026-11-09

Merged `origin/main` at `e1dd3d2` into the published research branch without
rewriting history. Conflict resolution preserves the completed research records,
approvals and scale-contract baseline while retaining main's storage safeguards,
including `.tgz` rejection and staged-snapshot regression coverage.

Actual verification: `python3 scripts/check.py` passes all 94 Python tests,
documentation/local links, configuration/evidence syntax and storage policy.
`git diff --check` passes. No renderer code changed during conflict resolution;
historical graphical studies were not rerun. Checkout disk usage is about 43 MiB;
the check log is outside the repository in `/tmp`.

## Approved fractional-scale diagnosis continuation — 2026-11-17

See the [requirements, design, tasks and approval](fractional-scale-diagnosis-protocol.md)
and [actual results](fractional-scale-diagnosis-results.md). Historical records above
remain unchanged; live execution requires the accessible original workstation.

## Approved current-runtime renderer verification — 2026-11-17

See the [approved requirements, design and tasks](renderer-scale-verification-protocol.md).
The owner requested implementation of that approved plan on 2026-11-17.

Actual preparation, implementation and execution results belong in the
[renderer verification results](renderer-scale-verification-results.md). Planned
checks above are not claims of execution.

## Qt exercise reliability — 2026-12-18

The [approved exercise correction](qt-exercise-reliability.md) is confined to
the verification harness. All 34 focused tests passed, including the generated
Qt frame request, missing completion, timeout with a late marker, explicit
mismatch and independent shutdown.

Read-only replay with `report.read_result` on attempts 00–39 under
`build-ci/073-renderer-wayland-rerun` retained 9 equality passes and 1 failure.
30 prior passes became incomplete. All 31 timed-out attempts lacked completion,
including the preserved failure. All other gates matched the original records,
including 8 shutdown failures. No retained evidence was rewritten.

Wayland scheduling on exact Qt 6.8.0 and 6.12.0 remains unverified pending
separate graphical authorization. No cohort was launched or backend selected.

`task check` passed, including 94 repository tests. `git diff --check` passed.

## Bounded Qt exercise validation — offline phase, 2026-12-18

Completed items 1–3 of the [approved validation plan](qt-exercise-reliability.md).
The [reproduction commands](demonstrator/renderer-scale-verification/README.md#two-window-qt-scheduling-validation)
use fresh destinations. The retained prepared-caret-072 stage matched the pinned
commit, patches and recorded file hashes. Both rebuilt checkers loaded the
matching exact Qt libraries and offscreen plugin. All six font hashes matched.
The regenerated exercise requests a frame explicitly.

| Qt | Layout and input | Strict caret | Wayland dependencies | Historical timeout control |
| --- | --- | --- | --- | --- |
| 6.8.0 | 15/15 | 4/4 | EGL and generic resolved | 10, zero frames |
| 6.12.0 | 15/15 | 4/4 | Wayland resolved | 14, zero frames |

Read-only replay left both timeouts incomplete for equality with passing
shutdown. Control 11 completed frames 0–59, selection and all three replay
comparisons. Equality passed and shutdown failed independently. These controls
predate the rebuild. All 40 focused tests passed, including simulated serial
reservations, drift, interruption and late cleanup. `task check` passed with
94 repository tests and `git diff --check` passed.

SHA-256 values under ignored `build-ci/073-qt-validation` were verified again
against the preparation receipts.

| Artifact | SHA-256 |
| --- | --- |
| validation.json | `1bb07a4c97d32272e92792254455ee80e6c8d787a4c8364d6d11c16a2340e9cf` |
| source/qt.cpp | `2c89a934b465417cbabe9049e46c14079ec91f110c2139b6ac4f7e73faf015c8` |
| minimum/qt-compare | `b30f36316bdffd1138bfbb2a7f675f76e26687c92fddda735b6c64480dfaea2d` |
| minimum/study-layout-check | `5385e0964f4342c3974e8991c8159bc95efb3d9a1a266f746989c0e3b1c093d3` |
| development/qt-compare | `9a4a5fe4074446f1a4fd06e9f678f45b0c711ef08b200af2b8455f106672d25b` |
| development/study-layout-check | `c9c2f5d3d1ed2ab41d67b6de6b8df4791147a6678b0af1d28f2205a01d11329c` |

Item 4 awaits separate authorization. No live attempts were frozen, reserved
or launched. Unaided start, frame order, ten-second completion, replay,
equality and shutdown remain unverified on the rebuilt clients. Run only
the two planned Wayland controls next and review both before any wider run.

## Bounded Qt exercise validation — authorized Wayland phase, 2026-12-18

After [separate authorization](qt-exercise-reliability.md), item 4 passed on
both fresh Distance/OpenGL windows. The coordinator froze both identities and
attempts before launch. DP-1 alone was enabled at 1.25. The complete output
response matched at every check. The document viewport was 800 × 600 logical
with a 1000 × 750 buffer. Two serial reservations, no retries or scale writes.

| Attempt | Qt | First frame after checkpoint | Ordered frames | Exercise (10 s limit) | Replay | Pixel equality | Shutdown |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | 6.8.0 | 114 ms | 0–59 | 1.597 s | 3/3 | Passed | Exit 0 |
| 02 | 6.12.0 | 107 ms | 0–59 | 1.785 s | 3/3 | Passed | Exit 0 |

Both started unaided. Wire traces show only startup toplevel configurations
and no key or button input. First-frame intervals use client timestamps from
point-0 to motion frame 0. Both clients recorded clipping, resize, zoom, reset,
selection and completion before cleanup. Input, sizing, density and resource
continuity passed. Independent decoded comparisons matched within each attempt
for pre/post input, motion-pose/pose, pose/replay and settled/reset.

The [documented command](demonstrator/renderer-scale-verification/README.md#two-window-qt-scheduling-validation)
used the read-only observer for labwc PID 1480 with
`--runtime-snapshot build-ci/073-qt-validation-observer.jsonl`. The observer
stopped after validation. All 40 entries in the ignored
`build-ci/073-qt-validation-live/hashes.json` matched on read-back.

| Artifact | SHA-256 |
| --- | --- |
| hashes.json | `2cac75456118089e2603f2535b81bc17746e96cfb09b71c4c5b1d0420b85415c` |
| frozen.json | `4789ad86909eda9f82f26bd41896de155a7da8e5367efe74e2890175a26c02cd` |
| 01/stdout.jsonl | `0944a3b3eba2cbe8c2d42fa9bf6f51fbae9c72429f0a650791cda7d6b4f23680` |
| 02/stdout.jsonl | `b009d5bfef085d367a9948069abae256f61c474ec53622829be48ac41e315e6c` |

Accept the scheduling correction for these two configurations. Preserve the
historical failures. Assess wider coverage separately before authorizing
another cohort. Neither Vulkan shutdown nor other rendering failures were
investigated here.

## M4.1 reading and navigation — 2026-12-19

[Approved scope](m4.1.md). Local Release verification with private tile
activation. The default renderer remains in place.

### Reading and geometry

The host Qt 6.12.1 suite passed 29/29. The focused layout and surface suites
also passed offscreen on Qt 6.8.0 and 6.12.0. Tests exercise early distant
range publication during refinement, supersession, table cells, separator
fallback, code, nested headings, footnotes, zero-width deferral, unchanged
target suppression, independent shared views, Find case and wrap behavior
and streaming retention without a navigation signal. The reader test covers
fractional scrolling, resize, zoom and automatic navigation to the last match.
The embedded view stayed at its host-controlled position.

### Highlight pixels and reuse

All 16 full surface runs passed under Xvfb. Each of Qt 6.8.0 and 6.12.0 ran
OpenGL and Vulkan at 1, 1.25, 1.5 and 2 scale. Use the M3 command above with
QT_PLUGIN_PATH and QML2_IMPORT_PATH set to the respective SDK directories.
An initial 6.12.0 launch picked up the host 6.12.1 XCB plugin and failed
before tests. Explicit SDK paths resolved the private symbol mismatch.

Window grabs checked current and ordinary match colors on text, padded inline
code and a decoded opaque image, clearing, wrapping and a partial RTL run.
The highlight-only sequence preserved the layout generation and added zero
raster paints and zero texture creations. No block delegates were observed.

### Release performance

The M2 layout benchmark with --dejavu and M3 render benchmark passed on both
SDKs. These are the reported p95 times in milliseconds with the M3 fixtures,
two warmups and ten measured runs. Rendering used 100% scale. The full CI
builds ran concurrently for part of the measurements.

| Qt | Measurement | Mixed 100 KiB | Mixed 1 MiB | Dense 10 KiB |
| --- | --- | ---: | ---: | ---: |
| 6.8.0 | Layout | 17.30 | 155.70 | 58.15 |
| 6.8.0 | Render offscreen | 32.99 | 277.94 | 75.27 |
| 6.8.0 | Render OpenGL | 36.01 | 266.75 | 55.80 |
| 6.8.0 | Render Vulkan | 40.98 | 280.20 | 98.74 |
| 6.12.0 | Layout | 18.63 | 164.42 | 60.39 |
| 6.12.0 | Render offscreen | 34.52 | 126.75 | 40.93 |
| 6.12.0 | Render OpenGL | 29.05 | 131.20 | 45.66 |
| 6.12.0 | Render Vulkan | 30.91 | 140.19 | 65.72 |

### Local CI

Both task ci-minimum and task ci-development stopped during image preparation.
The KDE 6.10.0 archive download returned HTTP 403. Previously cached complete
images lacked ccache. Separate local verification images used the current
recipe through Qt installation and copied the matching SDK's cached KDE
installation and provenance. Both recorded archive checksums match kde.sh.
The fallback uses the repository full profile without changing its scripts
or assigning the images the canonical CI tags.

Both fallback full profiles passed on 2026-12-20. Each SDK passed all four
shared/static and syntax off/on combinations, including project tests,
QML lint, symbol privacy and relocated consumer tests. Both math-disabled
linkages passed on each SDK. The development advisory benchmark JSON passed.
The local images were qmarkdown-m41-local:6.8.0 (c315ef39cf60) and
qmarkdown-m41-local:6.12.0 (33e91f5a3597). Canonical provisioning remains
unverified. The repository task check passed. M1 desktop evidence and M5
qualification remain outstanding and outside this slice.

## M4.2 document selection and copy — 2026-12-20

The [approved plan](m4.2.md) was exercised locally with the experimental
renderer enabled in the surface suite. The focused selection and highlights
cases passed offscreen on both SDKs. Release CTest passed 29/29 on each SDK
with QT_QPA_PLATFORM=offscreen.

### Interaction and rendering

The surface cases exercised embedded and reader views, reverse mouse drag,
Select All and Escape, repeated selection units, UTF-16 grapheme edges,
RTL, padded code, table cells, blank code lines, references and image bounds.
They compared copy signals with selected text and the full projection,
checked isolation across views and streaming retention, rejected an endpoint
during reflow and checked the empty legacy model. A stationary drag moved
the reader and extended the selection. The embedded host received requests
without moving. Reversing direction reversed requests and cancellation
stopped them.

All 16 Xvfb runs passed 10/10 including setup and cleanup. Qt 6.8.0 and
6.12.0 each ran OpenGL and Vulkan at QT_SCALE_FACTOR 1, 1.25, 1.5 and 2.
QSG_INFO confirmed the requested backends. Window grabs verified selection
over Find on text and an opaque image, color override and reset, and Find
restoration. The selection sequence preserved the layout generation,
preparation count, raster paint count and texture creation count.

### Release benchmarks

Both qmarkdown-layout-benchmark --dejavu and qmarkdown-render-benchmark
passed their built-in gates. Times are p95 milliseconds. Rendering used
100% scale. The cached CI builds overlapped the measurements.

| Qt | Measurement | Mixed 100 KiB | Mixed 1 MiB | Dense 10 KiB |
| --- | --- | ---: | ---: | ---: |
| 6.8.0 | Layout | 5.21 | 56.84 | 22.24 |
| 6.8.0 | Render offscreen | 22.53 | 99.13 | 36.24 |
| 6.8.0 | Render OpenGL | 22.99 | 100.42 | 38.94 |
| 6.8.0 | Render Vulkan | 18.68 | 102.75 | 48.13 |
| 6.12.0 | Layout | 8.68 | 53.26 | 22.66 |
| 6.12.0 | Render offscreen | 18.94 | 96.92 | 34.04 |
| 6.12.0 | Render OpenGL | 25.67 | 97.81 | 38.64 |
| 6.12.0 | Render Vulkan | 18.36 | 101.19 | 39.43 |

### Local CI

Both task ci-minimum and task ci-development failed before compilation
when the KDE download in kde.sh returned HTTP 403. Canonical provisioning
remains unverified. Separate full-profile runs used the local M4.1 images
qmarkdown-m41-local:6.8.0 (c315ef39cf60) and qmarkdown-m41-local:6.12.0
(33e91f5a3597) with the current code and tests.

Both cached full profiles passed. Each SDK passed 38 project tests in each
shared/static and syntax off/on configuration, QML lint, symbol privacy,
32 shared and 16 static relocated consumer tests per syntax configuration,
and both math-disabled linkage checks. The development advisory benchmark
JSON passed. Repository task check and git diff --check passed. The M1
desktop baseline remains outstanding before M5 qualification.

## M4.3 links, keyboard navigation and accessibility — 2026-12-20

The [approved plan](m4.3.md) was exercised locally. The experimental renderer
remains opt-in through `QMARKDOWN_EXPERIMENTAL_TILES=1`.

### Provisioning

All five offline KDE cases passed, covering redirects, HTTP 403, network failure,
exhausted mirrors and immediate checksum rejection. Fresh canonical images for
Qt 6.8.0 and 6.12.0 both built. Both provenance records reported the following
final sources and SHA-256 values after KDE redirected the requests.

| Archive | SHA-256 |
| --- | --- |
| [Extra CMake Modules 6.10.0](https://ftp.icm.edu.pl/pub/unix/kde/Attic/frameworks/6.10/extra-cmake-modules-6.10.0.tar.xz) | `506989a0d400913403e669c1912238db053cd6b38dff74b17e2e6f879c79cca0` |
| [Syntax Highlighting 6.10.0](https://ftp.icm.edu.pl/pub/unix/kde/Attic/frameworks/6.10/syntax-highlighting-6.10.0.tar.xz) | `b5b5e343ff27bc5c95be0051d5606dfcb3295f835830e7fc6dac8d2863891699` |

Neither image needed the Easyname fallback. Both retained the pinned indexer patch.

### Interaction and rendering

Both Release trees passed 29/29 CTest cases. Focused surface tests then passed
with added shared-document, reentrant navigation and mixed-image checks.
The final Xvfb matrix passed 13/13 including setup and cleanup in each of 16 runs.
QSG_INFO confirmed OpenGL and Vulkan on both Qt versions at 100%, 125%, 150%
and 200%. Early runs caught unwanted reader scrolling for already visible links.
Two Qt 6.8 Vulkan processes crashed during a concurrent rebuild at 125% and
150%. Neither failure reproduced in the complete run with fixed binaries.

Both view hosts exercised pointer and touch activation, hover, distinct IDs,
keyboard boundaries, delayed activation, streaming focus and accessible roles,
actions and geometry. The window grabs verified focus color over text and a
selected linked image with Find active. Visible focus traversal retained the
layout snapshot and texture count. A separate local offscreen probe on both
SDKs checked double and triple clicks, Shift-click, drag, cancellation, pending
activation during replacement and focus through zoom. No physical stylus or
external screen reader was exercised.

### Release benchmarks

The built-in layout and render gates passed on both SDKs. Values are p95
milliseconds at 100% scaling with CI running concurrently. The first Qt 6.12
OpenGL 1 MiB run measured 517.39 ms against the 500 ms limit. The table reports
the complete repeat of that benchmark. Warm preparations, paints, uploads,
legacy delegates and obsolete results were zero in the rendering samples.

| Qt | Measurement | Mixed 100 KiB | Mixed 1 MiB | Dense 10 KiB |
| --- | --- | ---: | ---: | ---: |
| 6.8.0 | Layout | 6.06 | 59.61 | 24.01 |
| 6.8.0 | Render offscreen | 23.78 | 131.15 | 54.27 |
| 6.8.0 | Render OpenGL | 30.60 | 151.44 | 62.66 |
| 6.8.0 | Render Vulkan | 36.96 | 264.63 | 90.34 |
| 6.12.0 | Layout | 15.76 | 87.21 | 30.04 |
| 6.12.0 | Render offscreen | 25.35 | 136.00 | 43.43 |
| 6.12.0 | Render OpenGL | 23.36 | 113.59 | 42.05 |
| 6.12.0 | Render Vulkan | 24.87 | 115.70 | 51.50 |

### Canonical local CI

The preliminary Qt 6.8 provisioning run passed. Both `task ci-minimum` and
`task ci-development` then passed with matching renderer, provisioning and
test sources. On each SDK, all four shared/static and syntax off/on builds
passed 38 project tests each, QML lint and symbol checks. Each syntax setting
passed 32 shared and 16 static relocated consumer tests. Both math-disabled
linkage checks passed per SDK. Qt 6.12 also passed advisory benchmark JSON
validation. No canonical provisioning failures remain.

Repository checks passed with 99 Python tests and a clean `git diff --check`.
The separate M1 desktop baseline remains outstanding before M5 qualification.

## M4.4 — 2026-12-20

The owner approved [code-block interactions, syntax highlighting and resource parity](m4.4.md).
All acceptance runs were local. The tile path still requires
`QMARKDOWN_EXPERIMENTAL_TILES=1`.

### Interaction and rendering

- The Qt 6.8.0 and 6.12.0 Release builds passed the complete surface suite under
  Xvfb with OpenGL and Vulkan at 100%, 125%, 150% and 200% scale. All 16 runs
  reported 17 passes each, including setup and cleanup. The suite exercises
  both MarkdownView and MarkdownReader, link and selection overlays, navigation,
  shared documents and window teardown.
- Both hosts scrolled a clipped code block with both axes overflowing and
  line numbers enabled. Resident movement added zero preparations, paints and
  uploads. Checks covered two host bars, complete copy payloads, stale callbacks,
  bounded headers over 500 blocks, Find reveal and theme changes with one host
  provider request. A separate offscreen probe confirmed that panning one of
  two views of a shared document left the other snapshot and the next block
  unchanged on both SDKs.
- The code-block tests exercised wheel, Shift-wheel, trackpad and outer handoff
  with and without a parent wheel handler. The streaming cases covered bound
  and appended source, plain and numbered code, pause, resume, reflow and
  Find. Both legacy and tiled code-block suites passed three consecutive runs
  per SDK after synchronizing the test with header publication and navigation.
- Math checks covered inline and display atoms, fenced and standalone formulas,
  selection text, Find source presentation and restoration. Pixel checks covered
  linked image selection, mixed links, revocation, and replacement with a
  different color at the same dimensions. The first stitching comparison exposed
  missing baseline data in the synthetic recording. The fallback for recordings
  without metrics restored exact pixel equality on both SDKs at all four scales.

### Release benchmarks

The M2 layout and M3 rendering gates passed on both SDKs. These are p95 values
in milliseconds at 100% scale. The first Qt 6.8 Vulkan run during concurrent
builds measured 508.01 ms for 1 MiB against the 500 ms limit. The table includes
the full separate repeat for that backend. The 100 KiB limit was 200 ms.
All warm preparation, paint and upload counters were zero, as were legacy
delegate and obsolete-result counts.

| Qt | Measurement | Mixed 100 KiB | Mixed 1 MiB | Dense 10 KiB |
| --- | --- | ---: | ---: | ---: |
| 6.8.0 | Layout | 11.21 | 58.75 | 24.07 |
| 6.8.0 | Render offscreen | 23.33 | 103.84 | 34.95 |
| 6.8.0 | Render OpenGL | 21.67 | 107.19 | 37.99 |
| 6.8.0 | Render Vulkan | 20.63 | 102.55 | 41.34 |
| 6.12.0 | Layout | 30.77 | 296.63 | 115.24 |
| 6.12.0 | Render offscreen | 70.14 | 385.86 | 82.29 |
| 6.12.0 | Render OpenGL | 22.77 | 109.24 | 38.53 |
| 6.12.0 | Render Vulkan | 23.19 | 258.82 | 88.07 |

### Additional local probes and regressions

The first selection-edge probe found that the autoscroll walk skipped the
registered viewport itself. After correcting the walk, the code test covered
touch panning, internal selection-edge scrolling and dynamic header height
changes. Both hosts passed this expanded test on all 16 SDK, backend and scale
combinations. The final offscreen CTest runs passed 30/30 on each SDK.

Separate math-disabled Release builds passed the focused code, formula and
highlight tests on both SDKs. Initial scratch configurations mixed system Qt
tools and SDK headers. Selecting the full SDK prefix resolved those failures.
A Qt 6.12.0 build with KF6 SyntaxHighlighting enabled also passed the provider
test. An additional offscreen C++ probe on both hosts confirmed that built-in
C++ keyword colors changed pixels only in the clipped source area and a theme
change repainted without preparing text.

The graphics runs used Xvfb and synthetic input. Physical touch hardware,
an external screen reader and owner visual acceptance were outside these runs.
The separate M1 desktop baseline is still outstanding before M5.

### Canonical local CI

The first container runs caught the synthetic baseline issue and an early
navigation assertion in the streaming test. Both `task ci-minimum` and
`task ci-development` passed on the final implementation. Each SDK passed all
39 project tests per combination of shared/static linkage and syntax off/on,
QML lint and symbol checks. Each syntax setting passed 32 shared and 16 static
relocated consumer tests. Both math-disabled linkage checks passed per SDK.
Qt 6.12.0 also passed advisory benchmark JSON validation.

`task check` passed with 99 Python tests. `git diff --check` passed.

## M4.5 — 2026-12-20

See [approved scope and parity matrix](m4.5.md). Local Release builds with
Qt 6.8.0 and 6.12.0 passed 39/39 offscreen CTest cases each, including the
production renderer suite. Focused tiled extensions, code and links passed
on both SDKs for embedded and reader hosts.

### Findings and corrections

- Invalidating ordinary code geometry on selection enable initially broke
  selection hit testing. Limiting invalidation to measured renderers restored
  the immediate hit. The expanded test also restores a 32-pixel source pan
  after a custom presentation.
- Disabling the whole indicator changed Controls colors. A clipped focus
  scope with an empty hit mask preserved the active palette. With tiles
  enabled, the task presentation suite passed all 24 SDK, style and scale
  combinations (Fusion, Basic, Material at 1, 1.25, 1.5 and 2). Light/dark
  host artwork matched ordinary Controls pixel for pixel in both marker modes.
  The accessible document exposed two read-only checkbox children for two tasks.
- The first container runs failed in the new test. The grouped reader fixture
  had resolved its replacement component in the wrong context, and the test
  expected a source gutter after unregistering eligible native math. Binding
  the fixture context and disabling math for that final source-only check
  corrected both assumptions.
- Two legacy assertions run directly with tiles expected offscreen items in
  the implicit test window (nested matching and replacement after a paragraph).
  A local adaptation used a 480 × 620 viewport, checked the native source
  viewport instead of a legacy delegate and sampled the surface background
  pixel. All 23 renderer cases passed per SDK, including failed creation,
  synchronous document and component replacement, metadata and exact copying.
  This adaptation remains a local probe. The regular renderer suite is unchanged.
- A separate local probe on both SDKs and hosts checked a custom content pixel,
  style replacement, independent heights in shared-document views, no active
  syntax requests for custom content, invalid-item fallback with highlighting,
  exact action copy and stale copy suppression. Both hosts passed.

### M2 and M3 Release gates

The existing layout benchmark with DejaVu and render benchmark passed.
Numbers are p95 milliseconds for complete layout or first frame respectively.

| Qt | Path | 100 KiB | 1 MiB | Dense 10 KiB |
|---|---|---:|---:|---:|
| 6.8.0 | Layout | 12.69 | 75.43 | 27.06 |
| 6.8.0 | Offscreen | 15.90 | 118.85 | 39.22 |
| 6.8.0 | OpenGL | 23.34 | 97.84 | 45.17 |
| 6.8.0 | Vulkan | 19.60 | 102.72 | 42.45 |
| 6.12.0 | Layout | 9.33 | 53.25 | 19.80 |
| 6.12.0 | Offscreen | 13.58 | 93.32 | 42.81 |
| 6.12.0 | OpenGL | 22.04 | 98.76 | 37.67 |
| 6.12.0 | Vulkan | 28.37 | 104.37 | 38.32 |

Resident passes recorded zero preparations, paints and uploads. Peak reported
render CPU cache was 134,193,024 bytes, texture storage 4,260,096 bytes and
process RSS 673,508 KiB. These gates use the existing benchmark workloads.
The separate virtualization test checks bounded instances over 500 repetitions
of a fence and two tasks, visibility retirement and recreation.

Graphics checks used Xvfb and synthetic input. Physical touch, external screen
reader testing, owner visual acceptance and the M1 desktop baseline remain open.

### Integrated graphics and optional configurations

The full surface suite passed 19/19 per combination of Qt 6.8.0 and 6.12.0,
OpenGL and Vulkan, and 100%, 125%, 150% and 200% desktop scaling. This included
both hosts at document zoom 50%, 125%, 200%, 400% and back to 100%, a 28-pixel
list with 19 pixels of artwork, eight pixels of gap and one pixel for content,
plus the existing reading, selection, keyboard, touch, resource and cache tests.

Reusing old math-disabled scratch directories failed due to a missing Ninja
file and mixed SDK tools. Fresh Release configurations with the complete SDK
prefix and math disabled passed extensions, formulas and code on both SDKs
(8/8 each). Standalone local lint emitted Qt 6.8 type-resolution warnings
including QColor and match/current color metadata, and duplicate plugin
notices on Qt 6.12. Container lint is checked separately.

### Final local CI

Both `task ci-minimum` and `task ci-development` passed. Each SDK passed
39/39 project tests for each combination of shared/static linkage and syntax
off/on, QML lint and symbol checks. Each syntax setting passed 32 shared and
16 static relocated consumer checks per SDK. Math-disabled shared and static
checks passed on each SDK. Development CI passed advisory benchmark JSON
validation. `task check` passed with 99 Python tests, and whitespace checks
passed.

## M4.6 — 2026-12-20, complete

The [approved plan](m4.6.md) gates production replacement on equivalent
behavior. The pre-cutover gate passed on both SDKs. The development branch
now uses the tile renderer exclusively. The package, QML module and
SOVERSION are unchanged.

### Comparison method and findings

Both local Release SDK builds of `46b54c2` passed 39/39 project tests.
For each SDK, run `python3 scripts/compare-renderers.py REFERENCE CANDIDATE`
under the matching SDK environment. The reference directory is a separate
build from a Git archive of that commit. The candidate uses tiles. The runner
enumerates CTest commands and Qt Test data rows and writes
`renderer-comparison.json` under the candidate build directory. It reports
absent rows, unsuccessful exits, timeouts and skips. The Qt import suite stays
together because registration order affects Qt 6.8 revision checks.

An intermediate comparison on each SDK passed 3,153 of 3,154 reference
cases and 3,094 of 3,177 candidate cases. Both skipped the real syntax
backend lifecycle with KSyntaxHighlighting disabled. Candidate failures
comprised 71 view cases, ten keyboard cases and one selection case.
This inventory predates the subsequent fixes below.

| Classification | Evidence and response |
|---|---|
| Production defects | Fixed local URL and policy forwarding, attachment notifications, stale actions after option changes, footnote destinations, missing corner radii and grid modes, scroll position on wrap changes and lost parent transforms on software tile replacement. |
| Production defects | The HTML layout counted the parser's trailing newline as a fourth line. The retained semantics fixture now checks the source newline separately from the three displayed lines. Forward and reverse Tab traversal now includes the intervening native code action. |
| Asynchronous behavior | Immediate derived-state reads, blocking semaphore waits on the GUI thread and initial estimated heights raced publication. Fixtures now wait for publication, exact layout or the relevant resource and frame. Retained appends can reuse an image, so cancellation tests require a fresh decode. |
| Obsolete implementation assertions | The migrated cases use selection projection, accessible links, host signals, measured fragments, native control geometry and rendered pixels in place of text wrappers, individual link items and model resets. |
| Qualification observations | Qt 6.8 fractional offscreen captures could include pixels outside the view in the image bounds. Three repeated default runs at 125% passed all 77 selection checks after restricting the scan to the document. |

### Local development checks

- Installed linked and plugin streaming consumers passed in both renderer
  modes on Qt 6.8.0 and 6.12.0. Both SDKs passed the focused 14-test tiled
  CTest group. The streaming equivalence fixtures include all 652 pinned
  CommonMark examples and the supported GFM fixtures.
- Both renderer modes on both SDKs passed the focused 23-case view run
  covering retained semantics, code actions and decode teardown, the ten
  checks covering pointer links, scrolling and all 64 GFM switch combinations,
  and the 12 keyboard checks. These counts include Qt Test setup and cleanup.
- A development build passed 23/23 surface checks in each of 16 Xvfb runs
  across both SDKs, OpenGL and Vulkan, and scales 1, 1.25, 1.5 and 2.
  Initial sandboxed XCB startup failed. Local Xvfb access resolved it.
  Math-disabled shared builds passed the surface and atomic math checks,
  with 35 math checks passed and five skipped per SDK.
- The initial Release offscreen measurements below used the DejaVu fixtures.
  They precede the keyboard and HTML corrections. In both runs the resident
  preparation, paint, upload and ordinary delegate counters were zero.
  Peak reported CPU tile bytes were 134,193,024 and GPU cache bytes
  4,260,096. These observations alone do not verify the full working-set
  exception or physical presentation timing.

| SDK | 100 KiB layout / first frame p95 (ms) | 1 MiB layout / first frame p95 (ms) | Dense 10 KiB layout / first frame p95 (ms) |
|---|---:|---:|---:|
| 6.8.0 | 10.95 / 13.66 | 56.84 / 95.46 | 20.45 / 36.55 |
| 6.12.0 | 5.94 / 13.59 | 55.20 / 95.08 | 19.54 / 31.61 |

### Comparison follow-up

The next shared Release builds with math enabled and syntax disabled passed
39/39 CTest entries in each mode on each SDK. On both SDKs the isolated
reference passed 3,153/3,154 and the candidate 3,176/3,177. The only skip in
each was `realBackendLifecycle`. With syntax enabled and math disabled the
two syntax suites passed in both modes on both SDKs. The host KDE library
requires Qt 6.12. For the 6.8 run the matching library came from the local
minimum CI image.

The first comparison with both backends enabled passed all 3,154 reference
cases on each SDK. Rebuilding the candidate library during the run invalidated
the candidate counts with loader errors. Independent failures and follow-up
checks are recorded below.

| Area | Observation and regression |
|---|---|
| Keyboard | Reverse entry skipped the final link and forward entry skipped a leading native action. Added both boundary orders and entry from outside the document. All 14 keyboard checks passed on each tiled SDK after merging the logical and native orders. |
| Resources | A decode could publish between accepting replacement input and delivering the next snapshot. All four autolink and table cancellation cases failed the new synchronous idle assertion before the fix. Retire the old resource generation on incompatible input. |
| Syntax | With the real backend enabled the sharpness fixture still requested a legacy text item. Inspect the live request including the fenced source's final newline and wait for highlighting and layout before capture. |
| Retained state | A selection spanning an endnote cannot survive insertion of prose before that endnote as an unchanged contiguous range. The paired fixture compares full copy projections first and retains the stable heading while the other host clears selection. |
| Graphics harness | Concurrent Xvfb sessions reused displays, causing focus failures and XCB startup errors. Discard incomplete sessions and assign unique displays per SDK, backend and scale. |

The comparison inventory follows the [M4.5 capability matrix](m4.5.md#118-parity-matrix).
The following mappings describe the observations used to replace private
implementation checks.

| Fixture family | Observable behavior |
|---|---|
| Parser, CommonMark, GFM and footnotes | Keep existing oracle and parser fixtures. Compare completed streaming projections, references, destinations and backlink activation. |
| View, layout, styling, raster and lines | Check exact block and cell coordinates, visible colors, separator bands, rounded backgrounds, table modes and row fills. The negative legacy table sequence fixture still constructs the old model explicitly while that component ships. |
| Selection, reading and keyboard | Compare ranges and copy payloads, link bounds, accessible actions and focus, drag scrolling, Find matches and navigation requests. |
| Code, renderers, providers and syntax | Inspect native viewport geometry, copy actions, renderer ownership, highlighter requests and painted foreground colors. |
| Resources and math | Observe policy changes, cancellation, painted fallback, hit regions, source projection, Find precedence and formula selection. |
| Tasks and extensions | Check native host placement, read-only semantics, theme captures and virtualization in both embedded and scrolling hosts. |
| Document, surface and installed streaming | Compare accepted input and eventual publication independently. Exercise local ownership, shared document attachment, per-view state, cache reuse and anchoring. |

### Pre-cutover gate

The combined Release configuration with math and KSyntaxHighlighting enabled
passed **39/39 CTest entries and 3,180/3,180 isolated candidate cases** on
both 6.8.0 and 6.12.0. Both archived references passed 3,154/3,154. There
were no missing entries or skips. The first cancellation fix reset Find
when a GFM setting was masked. Suppressing publication broke the switch
contract. Comparing effective options at invalidation preserves Find while
retaining publication. The four synchronous cancellation assertions, nested
table modes, atomic formula overlay pixels and paired host checks passed.

Local Xvfb runs with separate display numbers passed 24/24 surface checks
for each SDK, backend and scale combination, plus 16 preset runs and 48
Basic, Fusion and Material runs. These runs preceded the final masked option
correction. The earlier local Docker runs passed both roles after the
fractional selection correction. They predate the cutover.

The prepared layout replacements passed the layout, view and styling suites
on both SDKs. The translated surface fixtures initially compared fractional
clip edges and cumulative upload counts as if they were per-frame counts.
They now compare the inside of the viewport and measure upload deltas after
warming the same range. Both styling suites passed on each SDK.

| Retired private observation | Replacement |
|---|---|
| Stock Qt Quick Text node and scene graph child switching | Native tile lifecycle across content changes, mixed shaping and edge contrast. The old node backend and its exact Qt Quick Text pixel comparison apply only to that backend. |
| Overlay child and layout signal counts | Unchanged generation, tile identity and restored frame after removing selection or Find. |
| Raster surface smoothing, paint count, unsupported transform fallback | Translation at fractional positions, DPR transitions, scaled atom geometry, window reattachment, actual flicking and resident scroll preparation, paint and upload deltas. |
| Private span setters and paint offsets | Exercise shared prepared text fields, hit regions, geometry, glyph painting and decoration endpoints directly. Table alignment remains covered in the layout and view suites. |

### Production renderer and regression results

After removing activation and the recursive rendering implementation, both
Release builds with math and syntax enabled passed 39/39 project tests and
32/32 linked and plugin consumer tests. The separate comparison repeated
3,154/3,154 reference and 3,180/3,180 candidate passes on each SDK. The
installed tests use ordinary module imports. Both SDKs validated full
schema 2 advisory reports, including the 1 MiB workload.

| Classification | Post-cutover observation and disposition |
|---|---|
| Production defect | A shared document change could leave exact geometry visible to QML until the next result. Invalidation now signals the transition out of exact layout. The shared-document regression passed on both SDKs. |
| Asynchronous behavior | One Qt 6.12 code scrolling run read the previous line geometry. Wait for all 20 lines around the scroll. Twenty isolated repeats per SDK and both complete host suites passed. |
| Obsolete implementation assertions | The private table sequence can no longer be constructed. Its negative test checks absence of both retired resources. Private API import rejection and public table behavior remain covered. |
| Obsolete implementation assertions | Display math uses painted tiles. Formula counts and ink coverage replace child-item antialiasing and smoothing flags. The syntax fixture checks keyword, type and number colors. |
| Fixture correction | Both initial container runs failed the code-only heading test. A monospace line inherits heading size and weight but can have different metrics from the heading face. Check its resolved font at all six levels and the live h3 edit. Both containers passed the corrected view suite. |

### Graphics and Release measurements after replacement

All 16 Xvfb combinations of 6.8.0 and 6.12.0, OpenGL and Vulkan, and
scales 1, 1.25, 1.5 and 2 passed 24/24 surface checks apiece, the preset
fixture and Basic, Fusion and Material task fixtures. There were no skips.
Coverage includes embedded and reader viewports, 0.5–4 zoom, mixed shared
content, native extensions, scrolling, resize, resource completion and
window recreation. The playground started on each SDK and API with the
requested QRhi backend. The first benchmark harness reused an X display
too soon and the second launch failed. Rerunning with distinct display
numbers succeeded.

Release DejaVu fixtures, milliseconds p95 over ten measured samples.
Complete layout uses the independent offscreen layout benchmark. First
frame uses the render benchmark's first composed swap under Xvfb.

| Qt | Complete 100 KiB | Complete 1 MiB | Dense 10 KiB | OpenGL first 100 KiB / 1 MiB | Vulkan first 100 KiB / 1 MiB |
|---|---:|---:|---:|---:|---:|
| 6.8.0 | 5.41 | 57.73 | 21.74 | 26.41 / 114.74 | 28.06 / 123.35 |
| 6.12.0 | 6.00 | 58.44 | 20.60 | 30.32 / 137.56 | 33.14 / 138.22 |

Across all 120 graphics samples, resident scroll preparations, paints,
uploads and ordinary delegates were zero. Maximum reported CPU raster and
per-window texture residency were 134,193,024 and 4,260,096 bytes.
The 128 MiB prepared budget is divided among layout workers. The eviction
test verified eviction, warm reuse and cold preparation. The CPU and GPU
caches use the same 128 MiB default and pin-aware trimming. The small-budget
test retained an oversized pinned entry and evicted it on release.
These are cache accounting checks. They do not measure total device memory
or compositor presentation latency.

### Final local acceptance for M4.6

Both local Full tasks passed on 2026-12-20. The minimum run was
`6.8.0/20261220T191314Z-ysut0qjk` and the development run was
`6.12.0/20261220T191314Z-2k4rbua0`.

- Each SDK passed 39/39 tests in each shared and static configuration with
  syntax OFF and ON. Relocated consumers passed 32/32 per shared build and
  16/16 per static build. Library-only builds, symbol checks, QML lint and
  both math-disabled linkage tests passed. The development benchmark smoke
  report passed schema validation.
- Host lint exited successfully. Qt 6.8 still reported unresolved QColor
  metadata and Qt 6.12 reported duplicate QtDesignStudio and Quick plugins.
- While the container jobs were running, the styling and syntax fixtures
  were tightened to require a surface and exercise alignment through GFM
  cells. Both SDKs passed all three affected host suites and the full
  isolated comparison again. The earlier container configurations used
  the preceding test fixtures. Production code was unchanged.
- `task check` passed 99 tests and `git diff --check` passed.

M4 is complete. The outstanding M1 released 1.18 desktop baseline is due
before M5. Live compositor timing, physical devices, extended stress and
owner visual acceptance remain qualification work. Versioning, release
preparation and publication were outside this change.

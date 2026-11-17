# Benchmark report 002 -- M2 codecs and decoder strength (`fenc.codecs`, `fenc.decoder_stats`, `scripts/m2_decoder.py`, m1 + m2 acceptance suites)

- Date: 2026-11-17 (runs 00:17-00:45 local)
- Git commit measured: `d8588ef5` (clean detached worktree `scratchpad/wt_m2bench`; the main tree, HEAD `4949798b` at the time of writing, carries uncommitted M3 work and was not used). A second worktree at tag `fenc-milestone-1` (`84bba771`) was used only as the A/B control for the M1 regression check. Both worktrees were removed at the end (`git worktree remove --force`).
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md`, section 11 (expected cost)
- Mode: benchmark (gate: tester full PASS `reports/tests/010-m2-gate-full.md`, audit PASS WITH NOTES `reports/audits/002-m2-gate.md`)
- Related: previous benchmark `reports/benchmarks/001-m1-references.md`; `reports/tests/010`, `reports/audits/002`.
- Raw numbers: `scratch/tester/bench_m2_002.json` (consolidated: both micro-benchmark sets, A/B, M1 vs 001), `bench_m2_002_micro.json` / `bench_m2_002_micro_set2.json`, `bench_m2_002_ab.json`, `bench_m2_002_m1regress.json`, `bench_m2_002_m1regress_q.json`; per-run JSON/logs and all scripts in `scratch/tester/bench002/` (`bench_codec.py` worker, `agg.py`, `drive*.sh`, `ab.sh`, `run_pt.sh`, `busy.log` = contention log). Seed: study `SEED` = 20261116 (random keys: `numpy.random.default_rng(20261116)`; 2x4 labels: same generator, `choice(dim, 2000, replace=False)`).

## Machine and settings

| item | value |
|---|---|
| host / CPU | omnicommander, 12th Gen Intel Core i7-12700KF, 20 logical CPUs; every run pinned `taskset -c 9-17`; `OMP/OPENBLAS/MKL_NUM_THREADS=1`; frequency governor `powersave` |
| what 9-17 is | logical CPU 9 = hyper-thread sibling of CPU 8 (other session's range), 10-15 = both threads of P-cores 5-7, 16-17 = E-cores (max 3.8 GHz vs 4.9-5.0 GHz). Timings on this set depend on which logical CPU a process lands on |
| GPU | none (CPU only, exact numpy/scipy/pure-python paths) |
| software | Python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2 (imported by the package only), pytest 9.2.0, pytest-xdist 3.8.0; conda env `coding`; `FENC_SRC` unset (test header path = worktree `src`) |
| process wrapper | vendor `tools/run-capped` and `tools/pytest-safe` (shared `su2qc.slice`) |
| memory | peak RSS from `resource.getrusage(RUSAGE_SELF).ru_maxrss` in the worker; for pytest/scripts a 0.1 s psutil poll of the process tree (sum and largest) |
| repeats | 3 fresh processes per (encoding, lattice) for items 1-3, done twice (set 1 and set 2, about 20 min apart); script and suites 3 times; slow tests once |
| **noise (important)** | During this benchmark cores 9-17 were NOT free. A second tester process (`scratch/tester/spinnet_013.py`, plus its xdist workers) ran on cores 9-17 for most of the time: mean busy cores of 9-17 in `busy.log` = 3.3 of 9 over 249 four-second samples, of which only a part is my own load (minimum 0.54 busy, so an idle window was reached only for a few seconds). The other Claude session loaded cores 0-8 (0.1-3.1 busy). Load average 7-12. All timings below carry this noise; the interleaved A/B in section 6 is the clean comparison |

Problem sizes ($j_{\max}=\tfrac12$): basis dimension 82 / 1727 / 37165 for 2x2 / 2x3 / 2x4; sector dimensions ($2B=0/2$) 38/20, 677/426, 12843/8934. Qubits: twelve 20/33/46, spinnet 8/13/18, LSH (12/24/36 register) 12/24/36.

## 1. `get_codec(name, Lx)` construction (cold process; medians of 3; set 1)

`ks.model(Lx)` (the package `Model`, identical to M1) is built first and timed separately; the codec times are for the first `get_codec` call after it.

| encoding | 2x2 | 2x3 | 2x4 | peak RSS after construction (2x2 / 2x3 / 2x4) |
|---|---|---|---|---|
| `ks.model(Lx)` (shared) | 0.052 s | 0.486 s | 3.351 s | 65 / 67 / 102 MiB |
| `twelve` | 2.1 ms | 2.3 ms | 2.1 ms | same (no extra) |
| `spinnet` (codeword table of all labels, injectivity check) | 5.4 ms | 11.7 ms | 165 ms | same |
| `lsh` | 5.1 ms | 11.2 ms | 183 ms | same |

Plan section 11 has no codec-construction figure; the only plan item is `Model` (0.05 / 0.4 / 3 s): 0.052 / 0.486 / 3.35 s here, i.e. +4 % / +21 % / +12 % over the rounded plan figures (noise-level; M1 benchmark 001 gave 0.047 / 0.444 / 3.03 s, see section 6). A codec adds at most 6 % to the model at 2x4.

## 2. `encode`, `decode`, `accepts`

Medians of 3 processes (set 1); set 2 agrees to within 13 % on every `encode`/`decode` entry (largest deviations: `accepts` warm throughput, up to 24 % for spinnet 2x2, 19 % for LSH 2x4; these are 2^20-key calls of 20-500 ms and the most contention-sensitive items).

| encoding | lattice | `encode`, labels (time; per label; keys produced) | `decode` per valid string / per random key | `accepts` 2^20 random keys, warm (cold) | keys/s (warm) | accepted of 2^20 | process peak RSS |
|---|---|---|---|---|---|---|---|
| twelve | 2x2 | all 82 (1.0 ms; 12.7 us; 752) | 8.9 us / 0.9 us | 0.180 s (0.210) | 5.8 M | 739 | 150 MiB |
| twelve | 2x3 | all 1727 (32.7 ms; 18.9 us; 117824) | 10.6 us / 0.6 us | 0.327 s (0.338) | 3.2 M | 11 | 153 MiB |
| twelve | 2x4 | 2000 (71.9 ms; 36.0 us; 995949) | 14.7 us / 0.6 us | 0.487 s (0.435) | 2.2 M | 0 | 193 MiB |
| spinnet | 2x2 | all 82 (0.15 ms; 1.1 us; 82) | 3.2 us / 2.8 us | 0.027 s (0.022) | 38.6 M | 336286 | 92 MiB |
| spinnet | 2x3 | all 1727 (1.6 ms; 1.0 us; 1727) | 4.2 us / 3.0 us | 0.036 s (0.040) | 29.1 M | 221358 | 95 MiB |
| spinnet | 2x4 | 2000 (1.9 ms; 0.9 us; 2000) | 5.9 us / 3.5 us | 0.043 s (0.044) | 24.6 M | 148978 | 130 MiB |
| lsh | 2x2 | all 82 (0.10 ms; 1.2 us; 82) | 3.3 us / 1.5 us | 0.198 s (0.208) | 5.3 M | 20783 | 190 MiB |
| lsh | 2x3 | all 1727 (1.8 ms; 1.0 us; 1727) | 5.4 us / 1.6 us | 0.317 s (0.316) | 3.3 M | 101 | 274 MiB |
| lsh | 2x4 | 2000 (1.9 ms; 1.0 us; 2000) | 8.0 us / 1.8 us | 0.418 s (0.463) | 2.5 M | 0 | 354 MiB |

Reading: `encode` of a unit codec is a table lookup (about 1 us); the twelve-qubit `encode` builds a superposition (about 500 keys per label at 2x4, 36 us per label). `accepts` is vectorised: spinnet is a sorted-array membership test (25-39 M keys/s); twelve and LSH evaluate local rules and cost 2-6 M keys/s. The accepted counts are the same in all three repeats of both sets (deterministic given the seed). Twelve decode of a random key is cheaper than of a valid one because most random keys are rejected at the first (link-code) rule. Decode inputs "valid" = first key of the codeword set of each label (2000 strings at most), "random" = 2000 uniform keys.

### 2b. twelve `accepts` on $2^{24}$ random keys (chunks of $2^{20}$; one process per call)

| lattice | qubits | set 1 time (3 runs) | set 2 time (3 runs) | keys/s (set 1 median) | accepted | peak RSS (max of 6) | RSS before the call |
|---|---|---|---|---|---|---|---|
| 2x2 | 20 | 3.29 s (3.69, 3.29, 2.70) | 2.78 s (2.78, 2.01, 2.98) | 5.1 M | 12120 | 288 MiB | 192 MiB |
| 2x3 | 33 | 4.78 s (5.36, 4.78, 4.66) | 4.68 s (4.29, 4.71, 4.68) | 3.5 M | 136 | 288 MiB | 195 MiB |
| 2x4 | 46 | 6.45 s (9.13, 6.38, 6.45) | 7.17 s (6.32, 8.24, 7.17) | 2.6 M | 2 | 327 MiB | 229 MiB |

Memory is bounded (the $2^{24}$ int64 key array is 134 MiB; the call itself adds about 100 MiB). Plan section 11 has no figure for this call; the plan's "LSH exhaustive scan of $2^{24}$ codes, about 1 min, < 1 GB" is the locked test `test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x3` and ran in 3.7 s (section 5).

## 3. `support_count` per sector (cold; warm = cached second call)

| encoding | lattice | $2B=0$ value (cold / warm) | $2B=2$ value (cold / warm) |
|---|---|---|---|
| twelve | 2x2 | 358 (0.5 ms / 1 us) | 180 (0.1 ms / 1 us) |
| twelve | 2x3 | 30460 (4.5 ms / 2 us) | 18351 (2.6 ms / 1 us) |
| twelve | 2x4 | 2704486 (82 ms / 8 us) | 1795632 (70 ms / 5 us) |
| spinnet = LSH | 2x2 | 38 (< 0.1 ms) | 20 (< 0.1 ms) |
| spinnet = LSH | 2x3 | 677 (< 0.1 ms) | 426 (< 0.1 ms) |
| spinnet = LSH | 2x4 | 12843 (0.2 ms spinnet, 0.1 ms LSH; warm 0.17 ms spinnet) | 8934 (0.1 ms) |

Unit codecs: `support_count` equals the sector dimension of M1 in every cell (38/20, 677/426, 12843/8934), as it must. All cells are below 0.1 s.

## 4. `scripts/m2_decoder.py` end to end (writes 9 JSON files; output inside the worktree, copied to scratch)

| quantity | set 1 (contended) | set 2 (less contended) |
|---|---|---|
| wall time, 3 runs | 8.93 s, 13.32 s, 13.35 s | 5.82 s, 5.92 s, 5.82 s |
| CPU time (user, single thread) | 8.2, 11.0, 11.9 s | 5.6, 5.7, 5.6 s |
| peak RSS | 148 MiB (tree = one process) | 148 MiB |
| returncode / status in the files | 0 / `DONE` | 0 / `DONE` |

The spread (2.3x between best and worst run) is contention, not the algorithm; the cleanest figure is 5.8 s. Per-file in-script wall (set 2 run 1): twelve 2x2/2x3/2x4 0.16/0.93/3.57 s, spinnet 0.01/0.07/0.52 s, LSH 0.00/0.01/0.20 s (the twelve 2x4 sampled flips dominate). The committed files have 0.29/1.48/3.63 s for the twelve rows (written when the machine was also busy). Plan section 11 has no figure for this script.
Physics output: all 9 files, in all 6 runs, are identical to the committed `results/decoder/*.json` in every field except provenance and wall times (0 of 54 file comparisons differ: `strings_tested`, `flips`, `detected`, `detected_by`, `random_acceptance`, `n_qubits` all equal; seed 20261116). The worktree files carry `git_dirty_study: true` only because my procedure deleted `results/decoder/` before each run; that is an artefact of the benchmark, not of the script.

## 5. Test suites (`vendor/.../tools/pytest-safe`, absolute paths, separate invocations, `FENC_SRC` unset)

| run | plan 11 | got (3 runs unless noted) | peak memory | verdict |
|---|---|---|---|---|
| m2 non-slow, `-n 4` (43 tests) | (see next row) | 43 passed; 16.71, 16.12, 14.00 s, median 16.1 s; CPU user 52-59 s | tree 750 MiB (5 processes), largest 237 MiB | PASS |
| m1 + m2 non-slow together, `-n 4` (61 tests) | 17.6 s, < 2 GB per worker | 61 passed; 19.27, 17.04, 14.94 s, median 17.0 s | tree 885 MiB, largest 266 MiB | PASS, ratio 0.97 of the plan figure (noise-equivalent) |
| m2 slow, `-n 2` (4 tests, one run) | (the plan's slow row is M2 + M3: 76 s for 33 tests; only 4 are M2) | 4 passed in 11.7 s (wall 11.9 s): T1 twelve 2x4 (40 columns) 7.7 s, L2 LSH exhaustive 2^24 scan at 2x3 3.7 s, D2 twelve 2x3 exhaustive 1.15 s, D2 LSH 2x3 0.01 s | tree 423 MiB, largest 281 MiB | PASS; the 2^24 LSH scan costs 3.7 s against the plan's "about 1 min" |
| m1 non-slow, `-n 4` (18 tests) | 12.7 s in benchmark 001 | 18.47, 14.46, 12.89 s, median 14.5 s | tree 813 MiB, largest 273 MiB | PASS (time: see section 6) |

Slowest m2 non-slow tests (`--durations`): `C2_layouts[4]` 12.7 s, `C1_qubit_counts[4-twelve]` 12.1 s, `S1_spinnet_is_the_package_dedup_codec[4]` 12.0 s, `C1_qubit_counts[4-lsh]` 11.1 s; each is dominated by building the 2x4 `Model` (3 s) plus codec in a worker that has not cached it.

## 6. Regression check of the M1 rows against benchmark 001

First, against the stored numbers of benchmark 001 (same worker scripts, `bench_one.py` / `run_m1_refs.py` pointed at the M2 worktree; 3 fresh processes, medians):

| M1 item | 001 | now | change | > 10 %? |
|---|---|---|---|---|
| `Model` 2x2 / 2x3 / 2x4 | 0.0469 / 0.4442 / 3.0285 s | 0.0508 / 0.4659 / 3.0873 s | +8.5 / +4.9 / +1.9 % | no |
| `ks.reference` all 4 cells 2x2 / 2x3 / 2x4 | 0.0018 / 0.489 / 0.606 s | 0.0019 / 0.511 / 0.779 s | +5.4 / +4.6 / **+28.7 %** | 2x4 |
| `ks.step` 2x2 / 2x3 / 2x4 | 1.7 / 4.7 / 57.8 ms | 1.8 / 4.8 / 71.3 ms | +7.5 / +2.0 / **+23.3 %** | 2x4 |
| `ks.coarse_states` 2x2 / 2x3 / 2x4 | 0.0367 / 0.162 / 2.842 s | 0.0398 / 0.165 / 3.345 s | +8.5 / +2.0 / **+17.7 %** | 2x4 |
| `scripts/m1_references.py` wall | 4.66 s | 5.74 s | **+23.3 %** | yes |
| m1 non-slow suite wall | 12.73 s | 14.46 s | **+13.6 %** | yes |

Five rows exceed the 10 % threshold, all of them the memory-bandwidth-bound 2x4 sparse work or runs that contain it; the CPU-bound `Model` rows do not. A repeat of these rows at 00:33-00:34 during sustained contention was worse (2x4 `reference` sum 1.06-1.14 s, `step` 75-80 ms, `coarse_states` 3.75 s, `m1_references.py` 5.6-5.8 s, m1 suite 15.0-18.9 s; `scratch/tester/bench_m2_002_m1regress_q.json`), which shows the machine state and not the code drives them.

To decide this I ran a clean A/B: the M1 compute path is **byte-identical** between the M1 tag `84bba771` and `d8588ef5` (checked with `cmp`: `src/fenc/ks.py`, `params.py`, `paths.py`, `util.py`, `src/fenc/__init__.py`, the whole package `src/skqd/`, `tests/acceptance/m1/test_ks_reference.py`, `tests/acceptance/conftest.py`; only `provenance.py` and `scripts/m1_references.py`, the step 2.6 provenance fix, differ). I then ran the same workers on both worktrees interleaved (tag, M2, tag, M2, ... 4 pairs; suites 3 pairs) in the same 5-minute window:

| M1 item (2x4 unless stated) | tag `84bba771`, median (runs) | `d8588ef5`, median (runs) | change |
|---|---|---|---|
| `Model` | 3.234 s (3.39, 3.16, 3.22, 3.25) | 3.236 s (3.28, 3.18, 3.19, 3.35) | +0.1 % |
| `ks.reference`, 4 cells | 0.957 s (0.90, 1.01, 0.69, 1.15) | 1.041 s (0.88, 1.04, 1.04, 1.09) | +8.8 % (run-to-run spread of one build is 0.69-1.15 s; unseeded ARPACK start vector) |
| `ks.step` | 74.0 ms (70, 85, 65, 78) | 73.2 ms (71, 76, 72, 75) | -1.1 % |
| `ks.coarse_states` | 3.641 s | 3.677 s | +1.0 % |
| `scripts/m1_references.py` wall | 5.549 s (5.57, 5.53, 5.53, 5.77) | 5.630 s (5.58, 5.54, 5.79, 5.68) | +1.5 % |
| m1 non-slow suite wall (3 pairs) | 15.83 s (15.83, 16.10, 14.41) | 15.71 s (15.71, 15.23, 16.10) | -0.8 % |

Within the same machine state the M2 commit is indistinguishable from the M1 tag (all changes within the run-to-run spread, largest +8.8 % on the noisiest row). So the 001-vs-now deltas of the table above are a property of today's loaded machine (a guess consistent with the numbers: the baseline ran at load 3-8 with the neighbour session only; this run shared cores 9-17 with another tester), not a code slowdown. Absolute M1 timings on this machine today are about 20-30 % above the 001 baseline for the 2x4 sparse work; a clean re-baseline needs an idle machine.
Physics output of M1: `m1_references.py` written by the M2 worktree vs the committed `results/models/ks_references.json`: max $|\Delta|$ = $4.3\cdot10^{-14}$, $5.7\cdot10^{-14}$, $8.5\cdot10^{-14}$ over 301 numbers (3 runs; tolerance $10^{-12}$); tag vs M2 output: $6.0\cdot10^{-14}$ (the 2x4 differences are the unseeded ARPACK start vector, as in 001). Unchanged.

## Comparison with plan section 11 and verdict table

| item | plan | measured | ratio | flag |
|---|---|---|---|---|
| `Model` 2x2 / 2x3 / 2x4 | 0.05 / 0.4 / 3 s, 0.1 GB | 0.052 / 0.486 / 3.35 s, 65-102 MiB | 1.04 / 1.21 / 1.12 | none (M1 code, byte-identical to tag; section 6) |
| M1 + M2 non-slow tests, `-n 4` | 17.6 s, < 2 GB/worker | 17.0 s median (14.9-19.3), largest process 266 MiB | 0.97 | none |
| LSH exhaustive 2^24 scan (test L2 at 2x3) | about 1 min, < 1 GB | 3.7 s, 281 MiB largest process | 0.06 | faster than plan |
| M1 rows vs benchmark 001 (> 10 %) | -- | 5 rows +14 to +29 % on the raw comparison; A/B against the M1 tag: all within -1.1 to +8.8 % | -- | flagged, attributed to machine contention (A/B), not code |
| physics output | -- | decoder JSON 0/54 differ; M1 references $\le 8.5\cdot10^{-14}$ vs committed | -- | unchanged |
| nothing needs the cluster, GPU or desktop | -- | longest M2 item: 12 s (slow suite) / 13 s (decoder script); 2^24-key accepts 7 s | -- | confirmed |

## Notes and caveats

- Contention is the main caveat (section "Machine and settings"): a second tester process ran on cores 9-17 and the other session on 0-8. The decoder script varied 5.8-13.4 s and the 2x4 M1 items by 20-30 % between runs; medians and the interleaved A/B were used for that reason. A fully clean timing needs the machine to the benchmark alone.
- `accepts` for twelve 2x2 (20 qubits) and spinnet 2x2 (8 qubits) on 2^20 or 2^24 random keys revisits the same keys many times; the throughput is valid, the accepted fraction is the exact acceptance probability (e.g. twelve 2x2: 739 / 2^20 = $7.0\cdot10^{-4}$, 12120 / 2^24 = $7.2\cdot10^{-4}$).
- Nothing in `src/`, `tests/`, `vendor/`, `prompts/`, `notes/`, `results/` of the main tree was touched; scratch only in `scratch/tester/`.
- Audit-002 notes N2/N4 (exact 2x4 detection for spinnet/LSH, binomial error bars; `TwelveCodec` refusing static charges) are still open (step 2.7) and not benchmarked here.

## Verdict

PASS. M2 costs are within or below plan section 11; no physics output changed (decoder files identical to the committed ones, M1 references within $10^{-13}$). The M1 rows exceed the 10 % threshold against benchmark 001 on today's loaded machine (+14 to +29 %), but the interleaved A/B against the M1 tag with byte-identical M1 code shows no difference (-1.1 to +8.8 %, inside the run-to-run spread), so no regression is attributed to the codec work.

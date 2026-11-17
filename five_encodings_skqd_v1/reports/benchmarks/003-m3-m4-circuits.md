# Benchmark report 003 -- M3 + M4 term and step circuits (`fenc.terms`, `scripts/m3_counts.py`, `scripts/m4_counts.py`, `fenc.sim`, m3 + m4 acceptance suites) and the cost projection of M5

- Date: 2026-11-17 (runs 07:18-08:00 local)
- Git commit measured: `2ef0b50f` (audit-003 commit; clean detached worktree `scratchpad/wt_bench003`, created from master HEAD at the time, removed at the end). `git diff d3ff0eff 2ef0b50f` touches no `src/`, `scripts/` or `tests/` file, so this is the code of the gate (`e97810c0` + the M5 step 5.1 decoder change). Two supplementary worktrees were also removed: `27a1a619` (master HEAD at the end of the session, step 5.2 `fenc.skqd_run.sample`; used only for the M5 sampler measurement of items 4b/5) and tag `fenc-milestone-2` (used only for one A/B of `m2_decoder.py`).
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md`, section 11 (expected cost), and `prompts/002-ks-encodings-ladder-detailed-plan.md`, section 11 (for the M3 rows plan 003 refers to).
- Mode: benchmark (gate: tester full PASS `reports/tests/029-m3-m4-gate-full.md`, audit PASS WITH NOTES `reports/audits/003-m3-m4-gate.md`)
- Related: previous benchmark `reports/benchmarks/002-m2-codecs.md` (and `001-m1-references.md`); `reports/tests/029`, `reports/audits/003`.
- Raw numbers: `scratch/tester/bench003/bench003.json` (consolidated: commit, parameters, seeds, machine; every table below), plus `bench003_item1_build.json`, `bench003_item2_scripts.json`, `bench003_item4_sim.json`, `bench003_item5_projection.json`, `seedspread_sizes.json`; per-run raw output in `scratch/tester/bench003/raw/` (`build_*`, `script_*`, `sim_*`, `sample_*`, `proxy_*`, `proxytw_*`, `phase_*`, `pytest_*`, `dec_*`, `ab_dec.txt`), script outputs in `out/`, contention log `busy.log` (4 s samples), all scripts in the same folder (`bench_build.py`, `bench_sim.py`, `bench_sample.py`, `proxy_m5.py`, `proxy_twelve.py`, `probe_phase.py`, `seedspread.py`, `agg*.py`, `proj5.py`, `drive*.sh`, `env.sh`). Seeds: build and simulator items are deterministic; the M5 proxies use the study `SEED` = 20261116 with `numpy.random.default_rng([20261116, shots, c])` (plan 003 section 3.2), the seed-spread check uses the five study seeds 20261116..20261120. Nothing was written to `results/`, `src/`, `tests/`, `scripts/`, `vendor/` or `~/Projects/su2qc-encoding`.

## Machine and settings

| item | value |
|---|---|
| host / CPU | omnicommander, 12th Gen Intel Core i7-12700KF, 20 logical CPUs. Logical CPUs 10/11, 12/13, 14/15 are the two threads of P-cores 5, 6, 7 (max 4.9-5.0 GHz); 9 = sibling of 8 (other session's range). Single-process items pinned to one thread of a free P-core (`taskset -c 10`, `-c 12`, `-c 14`; the sibling threads were not used by me); suites `taskset -c 9-14` |
| GPU | none (CPU only, exact numpy/scipy, pure-Python circuit builders, Qiskit transpile) |
| software | Python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2, pytest 9.2.0, pytest-xdist 3.8.0; conda env `coding`; `OMP/OPENBLAS/MKL_NUM_THREADS=1`; `PYTHONDONTWRITEBYTECODE=1`; `FENC_SRC` unset (worktree `src` on the path) |
| wrappers | suites through `vendor/.../tools/pytest-safe`; the heavy simulator and M5-proxy runs through `tools/run-capped` (`PER_JOB_MEM=8G`, shared `su2qc.slice`); wall and peak RSS of scripts and suites by `scratch/builder4/peakrun.py` (wall time and `ru_maxrss` of the LARGEST single descendant process, not the sum over a process tree) |
| memory of the build and simulator workers | `ru_maxrss` of the worker itself |
| repeats | items 1: 3 fresh processes per (encoding, lattice, variant, mode), medians; item 2: one run each; item 3: one run each; item 4: 3 fresh processes for the headline cell (k = 1, reference 0), 1 for the others; M5 proxies: 1 seed per cell, seed spread checked separately |
| **noise** | `busy.log` (381 samples of 4 s, 07:18:43-07:44:03): mean busy logical CPUs of 9-14 = 1.75 (median 2.01, max 4.04), of 15-17 = 1.04 (median 1.01, max 2.28; the step tester of the other agent), of 0-8 = 0.05 (max 1.58), of 18-19 = 0.02; load average mean 2.8. Almost all of the load on 9-14 is MY OWN (items 1 and 2 ran concurrently on cores 12 and 10 from 07:18 to 07:25, item 2 and the M5 proxy / item 4 concurrently on 10 and 12 until 07:36, the suites alone on 9-14 from 07:37:26 to 07:38:55, 3.05 busy during the suites). The other Claude session (cores 0-8) was idle. Benchmark 002 had 3.3 of 9 cores busy from other agents; this one was much quieter. The only item whose timing was run strictly alone on 9-14 is item 3. Run-to-run spread of item 1: median relative max-min spread 3 % (largest 15 %, `lsh` 2x4 compressed term-sum) |

Problem sizes ($j_{\max}=\tfrac12$, $g^2=4$, $m=0.75$ unless stated, angle $\theta=\Delta t$ of the $B=0$ sector): basis dimension 82 / 1727 / 37165 for 2x2 / 2x3 / 2x4; sector dimension ($2B=0$ / $2B=2$) 38/20, 677/426, 12843/8934; references per sector (circuits per cell = 4 x references): 5/3 at 2x2 (not needed), 8/3 at 2x3, 11/4 at 2x4. Qubits: twelve 20 / 33 / 46, spinnet 8 / 13 / 18, LSH 12 / 24 / 36. Terms per step: 6 / 10 / 14 (diag + hops + plaquettes), LSH step 8 / 12 / 16 circuits (transcoder $T$ and $T^\dagger$).

## 1. `build_term` and `build_step` construction (fresh process, medians of 3)

Each process imports `fenc`, builds the cached `Model` and `ks.reference` (timed separately below), then either times every `build_term(enc, Lx, kind, index, theta, g2, None, variant)` of `term_sequence(Lx)` (mode "term": cold, in sequence) or one `build_step` call (mode "step"). Time to build the circuit objects only (no T-count, no transpile).

Reference cost, same in all rows: `import fenc` 0.13 s; `ks.model(Lx)` 0.046 / 0.431 / 2.90 s for 2x2 / 2x3 / 2x4 (benchmark 002: 0.052 / 0.486 / 3.35 s, i.e. -11 / -11 / -14 %: quieter machine; plan 002 section 11: 0.05 / 0.4 / 3 s); `ks.reference` 0.6 ms / 0.2 s (2x4).

| enc | lattice | variant | `build_step` median (min-max) s | circuits | gates | sum of `build_term` (median) s | diag / hops sum (largest) / plaquettes sum (largest) s | peak RSS step / term MiB | RSS before build (Model + reference) MiB |
|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | general | 0.175 (0.174-0.177) | 6 | 1851 | 0.175 | 0.113 / 0.059 (0.031) / 0.002 (0.002) | 121 / 120 | 66 |
| twelve | 2x2 | compressed | 0.256 (0.252-0.260) | 6 | 1912 | 0.253 | 0.112 / 0.059 (0.030) / 0.082 (0.082) | 122 / 121 | 66 |
| spinnet | 2x2 | general | 0.323 (0.322-0.327) | 6 | 576 | 0.326 | 0.121 / 0.020 (0.006) / 0.186 (0.186) | 192 / 192 | 66 |
| spinnet | 2x2 | compressed | 0.330 (0.327-0.342) | 6 | 583 | 0.349 | 0.121 / 0.022 (0.007) / 0.206 (0.206) | 192 / 192 | 66 |
| lsh | 2x2 | general | 0.339 (0.336-0.351) | 8 | 640 | 0.330 | 0.125 / 0.021 (0.007) / 0.184 (0.184) | 191 / 194 | 66 |
| lsh | 2x2 | compressed | 0.365 (0.365-0.376) | 8 | 647 | 0.347 | 0.126 / 0.022 (0.007) / 0.191 (0.191) | 192 / 194 | 66 |
| twelve | 2x3 | general | 0.203 (0.197-0.206) | 10 | 3299 | 0.201 | 0.110 / 0.089 (0.031) / 0.003 (0.002) | 123 / 123 | 103 |
| twelve | 2x3 | compressed | 0.280 (0.279-0.282) | 10 | 3421 | 0.280 | 0.108 / 0.089 (0.031) / 0.083 (0.080) | 124 / 124 | 103 |
| spinnet | 2x3 | general | 0.571 (0.570-0.574) | 10 | 3253 | 0.581 | 0.123 / 0.215 (0.040) / 0.239 (0.219) | 201 / 202 | 103 |
| spinnet | 2x3 | compressed | 0.572 (0.568-0.588) | 10 | 3267 | 0.575 | 0.121 / 0.218 (0.040) / 0.236 (0.217) | 202 / 202 | 103 |
| lsh | 2x3 | general | 0.582 (0.577-0.587) | 12 | 3363 | 0.596 | 0.131 / 0.225 (0.042) / 0.234 (0.214) | 202 / 204 | 103 |
| lsh | 2x3 | compressed | 0.580 (0.577-0.580) | 12 | 3377 | 0.589 | 0.133 / 0.220 (0.040) / 0.238 (0.217) | 202 / 204 | 103 |
| twelve | 2x4 | general | 0.227 (0.226-0.228) | 14 | 4737 | 0.226 | 0.107 / 0.116 (0.030) / 0.003 (0.002) | 159 / 159 | 123 |
| twelve | 2x4 | compressed | 0.320 (0.317-0.322) | 14 | 4920 | 0.317 | 0.105 / 0.116 (0.030) / 0.097 (0.090) | 160 / 159 | 124 |
| spinnet | 2x4 | general | 8.225 (8.214-8.310) | 14 | 8196 | 8.245 | 0.277 / 4.384 (0.535) / 3.578 (2.165) | 454 / 454 | 123 |
| spinnet | 2x4 | compressed | 8.232 (8.009-8.256) | 14 | 8217 | 8.275 | 0.279 / 4.376 (0.534) / 3.605 (2.185) | 456 / 455 | 124 |
| lsh | 2x4 | general | 8.517 (8.285-8.838) | 16 | 8352 | 8.082 | 0.434 / 4.301 (0.531) / 3.252 (1.908) | 457 / 461 | 123 |
| lsh | 2x4 | compressed | 8.125 (8.038-9.297) | 16 | 8373 | 8.418 | 0.439 / 4.364 (0.524) / 3.622 (2.188) | 459 / 460 | 125 |

Reading:
- Every `build_step` takes at most 8.5 s and at most 460 MiB peak RSS (of which 123 MiB is the `Model`). The twelve builds cost 0.18-0.32 s at all sizes (the 2x4 `Model` build of 2.9 s is 10-16 times larger). The spin-network and LSH builds cost 0.3 / 0.57 / 8.2 s: the 2x4 hopping terms (4.4 s for 10 terms, largest 0.53 s) and the three plaquettes (3.6 s, largest 2.2 s, the plaquette with three-valent corners) dominate.
- Compressed vs general: spinnet and LSH are indistinguishable (ratio 1.00 to 1.08 at 2x2, 1.00 at 2x3, 1.00 / 0.95 at 2x4, all within the spread). Twelve compressed costs 1.38-1.46 times the general build (+0.08 s: the archive entry is loaded and its sha256 checked); the diag term of every row (about 0.11-0.12 s, 0.28-0.44 s for 2x4 spinnet / LSH) includes the one-time lazy import of Qiskit in that process.
- Plan 002 section 11 lists "spin-network block synthesis of all 2x4 hopping terms about 2 min": measured 4.4 s for the whole hopping set of the step (ratio 0.04; the structured construction of plan 003 is faster than the plan figure). Plan 003 section 11 has no construction-time row; nothing here exceeds any plan figure.

## 2. `scripts/m3_counts.py` and `scripts/m4_counts.py`

Commands (per (encoding, lattice), one run each, strictly one after the other on core 10, `--out` below `scratch/tester/bench003/out/`, worktree `results/` untouched; `python peakrun.py ...` in front):
- `python scripts/m3_counts.py --enc <enc> --lattice <L> --what both --out out/m3_<enc>_<L>` (general circuits: counts + verify)
- `python scripts/m4_counts.py --only <enc>,<L> --what all --out out/m4_<enc>_<L>` (compressed: counts + verify, and for twelve the `r05-F2-005` verdicts, plus `table_variants.json`; the `general_*` counts are read from the committed `results/counts`)

All 18 runs: exit 0, every `status` PASS, every step transpile in `cz_mode: whole_step` (no timeout fallback). Wall and peak RSS from `peakrun.py`; the other columns from the written JSON files (`summary.wall_s`, and the sum of `wall_s` over `terms` and over `steps`). "counts" = build + logical count + T-count (pygridsynth, $\epsilon=10^{-6}$) + CZ transpile (Qiskit level 3, seeds 7/8/9, all-to-all) per term, then the same per step plus the whole-step transpile; "verify" = exactness against the exact simulator on the FULL local cover of every term (both sectors, both points) and on the references of the step (k = 1..4 at 2x2 / 2x3, k = 1 at 2x4).

| script | enc | lattice | wall s | peak RSS GiB | counts s (terms / steps) | verify s (terms / steps) | `r05-F2-005` s | max verify error |
|---|---|---|---|---|---|---|---|---|
| m3 | twelve | 2x2 | 15.0 | 0.23 | 10.3 (3.0 / 7.3) | 4.4 (1.1 / 3.2) | - | 3.2e-13 |
| m3 | spinnet | 2x2 | 4.8 | 0.27 | 3.5 (1.2 / 2.2) | 1.0 (0.1 / 0.6) | - | 1.8e-14 |
| m3 | lsh | 2x2 | 5.0 | 0.27 | 3.6 (1.3 / 2.3) | 1.1 (0.1 / 0.8) | - | 2.2e-14 |
| m3 | twelve | 2x3 | 28.1 | 0.27 | 13.6 (3.9 / 9.0) | 14.2 (3.3 / 10.4) | - | 1.7e-12 |
| m3 | spinnet | 2x3 | 15.6 | 0.29 | 6.4 (2.4 / 2.8) | 8.9 (1.1 / 7.4) | - | 1.0e-13 |
| m3 | lsh | 2x3 | 15.8 | 0.29 | 6.1 (2.6 / 2.8) | 9.5 (1.3 / 7.6) | - | 1.2e-13 |
| m3 | twelve | 2x4 | 158.0 | **4.37** | 18.7 (4.9 / 10.7) | 139.0 (82.8 / 55.1) | - | 7.8e-13 |
| m3 | spinnet | 2x4 | 102.8 | 1.03 | 29.9 (12.0 / 3.7) | 72.6 (57.4 / 14.2) | - | 1.0e-13 |
| m3 | lsh | 2x4 | 126.4 | 1.03 | 19.6 (12.3 / 4.0) | 106.2 (89.3 / 15.6) | - | 1.1e-13 |
| m4 | twelve | 2x2 | 13.9 | 0.24 | 5.3 (1.5 / 3.7) | 7.3 (0.3 / 6.6) | 0.8 | 3.1e-13 |
| m4 | spinnet | 2x2 | 6.5 | 0.27 | 4.8 (1.5 / 3.3) | 1.0 (0.0 / 1.2) | - | 1.3e-14 |
| m4 | lsh | 2x2 | 6.9 | 0.26 | 5.2 (1.6 / 3.6) | 1.2 (0.0 / 1.5) | - | 1.7e-14 |
| m4 | twelve | 2x3 | 45.8 | 0.35 | 6.8 (1.7 / 4.3) | 31.2 (2.2 / 28.9) | 7.3 | 1.6e-12 |
| m4 | spinnet | 2x3 | 17.1 | 0.28 | 7.0 (2.8 / 3.5) | 8.9 (0.5 / 7.7) | - | 7.5e-14 |
| m4 | lsh | 2x3 | 17.3 | 0.29 | 7.4 (3.0 / 3.7) | 9.4 (0.7 / 7.8) | - | 8.9e-14 |
| m4 | twelve | 2x4 | 260.6 | 2.60 | 10.1 (2.0 / 4.7) | 143.0 (62.7 / 79.4) | 107.2 | 7.6e-13 |
| m4 | spinnet | 2x4 | 87.1 | 1.03 | 19.0 (11.9 / 3.8) | 56.9 (37.6 / 14.4) | - | 8.8e-14 |
| m4 | lsh | 2x4 | 92.5 | 1.03 | 21.0 (13.2 / 4.5) | 71.2 (50.9 / 15.3) | - | 9.6e-14 |

(The "max verify error" of the three 2x2 spinnet / LSH rows is the file's `summary.max_error`; all are far below the tolerance $10^{-10}$; the physics output is that of the committed files, see "Physics output" below.)

Which phase dominates:
- **Verification dominates every 2x4 wall time**: 139 of 158 s (twelve m3), 73 of 103 s (spinnet m3), 106 of 126 s (LSH m3), 143 of 261 s (twelve m4, plus 107 s for the three `r05-F2-005` verdicts), 57 of 87 s (spinnet m4), 71 of 93 s (LSH m4). Inside the verification, the term checks (full local cover, 400 columns per chunk with `expm_multiply`) are the larger part for spinnet / LSH (e.g. 89 s of 106 s), the step checks (the twelve reference states are wide: 1.9 million keys at 2x4) for twelve m4 (79 s of 143 s).
- **Counts** are cheap: 10-30 s at 2x4. Separate probe `probe_phase.py` (one process, the same functions as the scripts, all 14-16 terms of the 2x4 step, $g^2=4$; raw in `raw/phase_*.out`), compressed variant: spinnet build 7.9 s, logical count 0.72 s, T-count 3.1 s, CZ transpile of the three seeds 0.60 s; LSH 8.0 / 0.69 / 2.9 / 0.77 s; twelve 0.33 / 0.45 / 0.36 / 0.81 s (general variant the same within 0.5 s). So for spinnet / LSH the circuit construction (block synthesis) dominates the counts, then the T-count; the CZ transpile is below 1 s for all terms together. The whole-step transpile attempt took 0.9-1.3 s per seed (twelve block-hopping step 1.3 s), far below the 600 s limit. The JSON timing fields alone do not split build / T-count / transpile per term; the probe does.
- The three `r05-F2-005` verdicts of the twelve 2x4 step (107 s, plan: "gauss" rewiring and "zero" outer variants, full local cover) are 41 % of the m4 twelve 2x4 run.
- Peak RSS: at most 1.03 GiB except twelve 2x4: **m3 4.37 GiB** (the 1.9-million-key twelve states of the step check together with the 400-column term blocks) and m4 2.60 GiB. Plan 003 section 11 gives "< 4 GB" for `scripts/m4_counts.py` (met, 2.60 GiB) and "as step 3.9" for the whole-step CZ; plan 002 section 11 gives no memory figure for `m3_counts.py` itself, only "< 4 GB" for the M3 tests. 4.37 GiB $=$ 4.69 GB is the only figure above a plan memory number (see the comparison table; it is far below the 22 GB `run-capped` cap).
- Total wall of the 18 runs: m3 471.5 s, m4 547.7 s (sum 1019 s = 17.0 min, run back to back on one core). The committed gate files were produced under heavier contention (e.g. committed `general_twelve_2x4` counts + verify wall 323.8 s against 157.7 s here, `compressed_spinnet_2x4` 178.4 s against 75.9 s); these are not a regression criterion.

## 3. Acceptance suites m3 and m4 (slow included), `-n 3`

Commands: `taskset -c 9-14 python peakrun.py vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 3 -q -rfE --durations=10 -m "slow or not slow" $WT/tests/acceptance/m3` (and `.../m4`), one run each, after the other items, with nothing else of mine running.

| suite | tests (slow) | result | wall (pytest) | wall (peakrun) | peak RSS (largest process) | plan | ratio | gate run (reports/tests/029, `-n 4`) |
|---|---|---|---|---|---|---|---|---|
| m3 | 125 (45 slow) | 125 passed, 0 skipped / xfailed / deselected | 52.47 s | 52.7 s | 1.17 GiB | plan 002 s11: non-slow twelve + spinnet 21 s plus 33 slow 76 s (slowest 28 s), `-n 4`, < 4 GB | 0.54 of 97 s (sum, with the LSH tests now included) | 60.8 s |
| m4 | 68 (15 slow) | 68 passed | 36.13 s | 36.3 s | 1.13 GiB | plan 003 s11: 79 s (slowest 30 s), `-n 2`, < 4 GB | 0.46 | 38.2 s |

Slowest 10 tests ($\ge$ 3.4 s, "call" phase):

| m3 (s) | test |
|---|---|
| 10.23 | `M3_S1_coarse_step_equals_the_package_coarse_state[4-ks2-1-lsh]` |
| 9.89 | `M3_S1_...[4-ks2-1-spinnet]` |
| 7.58 | `M3_T1_term_exact_on_the_local_cover[2x4-diag0-twelve]` |
| 6.70 | `M3_T1_...[2x4-hop3-lsh]` |
| 5.37 | `M3_T1_...[2x4-diag0-spinnet]` |
| 5.16 | `M3_T1_...[2x4-diag0-lsh]` |
| 5.03 | `M3_T1_...[2x4-plaq1-spinnet]` |
| 4.18 | `M3_T1_...[2x4-hop1-spinnet]` |
| 3.53 | `M3_S1_...[4-ks2-1-twelve]` |
| 3.43 | `M3_T1_...[2x4-hop3-spinnet]` |

| m4 (s) | test |
|---|---|
| 12.87 | `M4_S1_compressed_step_equals_the_package_coarse_state[4-ks2-1-spinnet]` |
| 9.48 | `M4_C1_compressed_plaquette_exact_on_the_local_cover[2x4-plaq0-spinnet]` |
| 8.85 | `M4_C1_...[2x4-plaq2-twelve]` |
| 8.63 | `M4_C1_...[2x4-plaq0-twelve]` |
| 5.97 | `M4_F1_archive_best_r05_F2_005_needs_the_gauss_law_rewiring[2x4-plaq1]` |
| 4.95 | `M4_F1_...[2x4-plaq2]` |
| 4.88 | `M4_N2_step_counts[4-spinnet]` |
| 4.40 | `M4_S1_...[4-ks2-1-twelve]` |
| 4.00 | `M4_C1_...[2x4-plaq1-spinnet]` |
| 3.75 | `M4_F1_...[2x4-plaq0]` |

Regression check against benchmark 002 (the m1 + m2 non-slow suites that overlap with 002; HEAD has 8 more m1 tests than at 002, v2 file): `taskset -c 9-14 ... pytest-safe -n 4 -m "not slow" m1 m2`, 3 runs: 69 passed in 13.7, 14.1, 17.4 s (median 14.3 s wall), largest process 0.27 GiB. Benchmark 002: 61 tests, median 17.0 s, 266 MiB. Ratio 0.84 for 13 % more tests, i.e. no regression (quieter machine).
`scripts/m2_decoder.py` (M2 content; `--statistic known` = the nine files of 002, `nosector` = the nine new step 5.1 files), 3 runs each on core 10: known 6.4 s (3 times), nosector 9.0 s (3 times), both (default; first attempt of the session) 8.8 s (3 times), peak RSS 0.22 GiB; benchmark 002: 5.8-5.9 s (set 2), 8.9-13.4 s (set 1). The 10 % comparison is ambiguous against 002 (6.4 s vs 5.82-5.92 s, +9 to +10 %), so I ran an interleaved A/B against the `fenc-milestone-2` tag (`m2_decoder.py` without arguments) on core 10: tag 7.2, 6.7, 6.6, 6.6 s; HEAD (`--statistic known`) 6.5, 6.6, 6.5, 6.5 s, i.e. HEAD is not slower (median 6.65 vs 6.55 s); the difference to 002 is the machine state. Physics output: 54 file comparisons (the 18 decoder files x 3 runs, ignoring `provenance`, any `wall_s*` timing key and the key `sector_known` that the step 5.1 script adds to the nine "known" files) against the committed `results/decoder/*.json`: 0 differ.

## 4. Simulator throughput (`fenc.sim.apply`): one compressed step on one encoded reference at 2x4

Command: `taskset -c 12 tools/run-capped python bench_sim.py <enc> 4 <twoB> <k> <refpos>`; $g^2=4$, $m=0.75$, variant `compressed`; reference = `skqd.krylov.references(basis, twoB)[refpos]` encoded with `verify.encode_columns`, the step `terms.build_step(enc, 4, k*dt, g2, None, "compressed")` applied term by term with `sim.apply(tc, keys, cols, amps, 1)` (the code path of `verify.step_error`). Fresh process per measurement; "apply" excludes the build of the step and the encoding; each process also pays a one-time warm-up of about 0.4-0.5 s in its first hopping term (the first call into the vendored batched simulator).

| enc | qubits | sector (refs) | circuits in step | apply, median of 3 (runs) s | keys after the step | peak RSS (before build) MiB | build_step s (for the step at this k) |
|---|---|---|---|---|---|---|---|
| twelve | 46 | $B=0$ (11) | 14 | 3.12 (3.22, 3.12, 3.04) | 1 948 836 | 1008 (124) | 0.39 |
| twelve | 46 | $B=1$ (4) | 14 | 1.61 (1.59, 1.61, 1.61) | 606 743 | 454 (122) | 0.40 |
| spinnet | 18 | $B=0$ | 14 | 0.77 (0.77, 0.79, 0.76) | 10 493 | 456 (124) | 8.68 |
| spinnet | 18 | $B=1$ | 14 | 0.67 (0.77, 0.66, 0.67) | 3 470 | 457 (122) | 7.76 |
| lsh | 36 | $B=0$ | 16 | 0.81 (0.72, 0.81, 0.94) | 10 493 | 459 (125) | 8.61 |
| lsh | 36 | $B=1$ | 16 | 0.84 (0.74, 0.84, 0.84) | 3 470 | 455 (122) | 9.03 |

Other cases (one run each): $k=2,3,4$ at $B=0$, reference 0: twelve 3.26 / 2.60 / 2.26 s, spinnet 0.79 / 0.75 / 0.79 s, LSH 0.72 / 0.70 / 0.76 s (the support of the output is identical for all k: 1 948 836 keys / 10 493 labels; the time does not depend on $k$ beyond the run-to-run scatter, which for twelve is 2.2-3.3 s over all twelve runs); $B=1$, $k=4$: twelve 1.20 s, spinnet 0.64 s, LSH 0.74 s; $B=0$, $k=1$, reference 5 (a one-meson reference): twelve 2.19 s (1 736 110 keys), spinnet 0.68 s, LSH 0.80 s (9 374 labels). In every run the output norm is 1 to within $5.5\cdot10^{-13}$ (squared norm), and the dirty-ancilla / pruning slack bound of `sim.apply` is $\le 1.2\cdot10^{-12}$ (twelve, growing with $k$: $2.1\cdot10^{-13}$, $3.9\cdot10^{-13}$, $7.3\cdot10^{-13}$, $1.2\cdot10^{-12}$ for $k=1..4$ at $B=0$; spinnet and LSH below $10^{-13}$); spinnet and LSH give the same label support (10 493 and 3 470; 9 374), as they must.

Reading: the twelve-qubit state spreads to 1.95 million basis strings after one step (about 190 strings per label), and the simulator then costs 2-3 s per application and about 1 GiB; the unit codecs carry one key per label and cost 0.7-0.8 s per application (about 0.3-0.4 s without the first-call warm-up), 460 MiB (of which 124 MiB is the `Model`). Building the 2x4 spinnet / LSH step costs 8-9 s per angle $k\,\Delta t$ (no cache across angles: 7.6-9.0 s at $k=1..4$), about ten times the application, twelve 0.3-0.4 s.

**Is `fenc.sim` the M5 cost driver?** Not under the plan: plan 003 section 3.2 defines $|\psi_c\rangle = S(k\Delta t)|b_{r_i}\rangle$ as the exact `ks.coarse_states` state and samples it with `rng.multinomial`; the committed `fenc.skqd_run.sample` (step 5.2) takes the label-basis vector `psi`, not a circuit. The circuit simulator is only needed if M5 were to sample from the simulated circuit output. For that alternative the cost would be: per $(g^2, \text{encoding})$ at 2x4, 44 applications at $B=0$ plus 16 at $B=1$, plus 8 step builds, i.e. twelve 44 x 3.12 + 16 x 1.61 = 163 s + 3 s, spinnet 45 s + 69 s of builds, LSH 49 s + 69 s; both $g^2$ points: twelve 332 s, spinnet 228 s, LSH 236 s, about 13 min on one core in total, at most about 1 GiB (twelve, one reference column; four columns at once would be about 4 GiB). Nothing there is close to 30 minutes.

### 4b. What M5 actually calls (supplementary, commit `27a1a619`)

Step 5.2 landed after the measured commit. I timed the committed `fenc.skqd_run.sample` (twelve two-stage sampler; the per-class overlap tables stay cached between records, as in a job) on all 44 / 16 circuits of one 2x4 cell at $g^2=4$ (`bench_sample.py`, 1 seed, core 12): one record of the twelve sampler for all circuits takes 0.04 / 0.12 / 0.17 / 0.27 s at $10 / 10^4 / 3\cdot10^4 / 10^5$ shots at $B=0$ (107 417 distinct strings at $10^5$; RSS 175 MiB), 0.03 / 0.05 / 0.07 / 0.12 s at $B=1$; the unit-codec sampler is 0.02-0.03 s. So the sampler itself is negligible; the cost of a record is the decode and, above all, the Ritz solve (section 5).

## 5. Projection of the full M5 grid of step 5.5 (estimate, not a measurement)

`fenc.skqd_run.subspace`, `solve` and `run_cell` are stubs at the measured commit (steps 5.3 / 5.4 are not done), so no production record can be timed. I built a proxy from the package functions and the committed sampler (scratch code, `proxy_m5.py` and `proxy_twelve.py`, not production code):
- unit codecs (spinnet = LSH): `ks.coarse_states` once per cell; per record, for circuits $c=4i+(k-1)$, `skqd.krylov.sample_counts` with `default_rng([20261116, shots, c])`; $B$ = union of the drawn labels and the references; solve = `skqd.skqd.ritz` (dense `eigh`, with the exact residual) for $|B|\le4000$, otherwise `scipy.sparse.linalg.eigsh(k=2, which="SA", tol=1e-10)` and the exact residual, the plan's own rule. No codec encode / decode (a few microseconds per label) and no certificate bookkeeping.
- twelve: `skqd_run.sample("twelve", ...)` at `27a1a619`, then `codec.decode(key, twoB)` (overlap rule: all labels with non-zero overlap) of every distinct merged string, then the same solve. The overlap rule makes the twelve subspace larger than the unit one (2x4, $g^2=4$, $B=0$, $10^5$ shots: $|B| = 3190$ against 2812; $g^2=2$, $B=0$, $3\cdot10^3$ shots: 3841 against 3245), and the dense solve scales as $|B|^{3.4}$ (log-log fit of the 13 dense 2x4 unit-codec records with $|B|>1000$: $t_{\rm solve}\propto |B|^{3.40}$, 14 s at $|B|=2185$, 51 s at 3245, 59 s at 3567; extrapolated 105 s at 4000).

**Formula.** For one job $(e, L, g^2)$,
$$T_{\rm job}(e,L,g^2)=\sum_{B\in\{0,1\}}\Big[T_{\rm states}(L,g^2,B)+N_{\rm seed}\sum_{s\in\mathcal S} t_{\rm rec}(e,L,g^2,B,s)\Big],\qquad N_{\rm seed}=5,\;\mathcal S=\{10,30,100,300,10^3,3\cdot10^3,10^4,3\cdot10^4,10^5\},$$
with $t_{\rm rec}=t_{\rm sample}+t_{\rm decode}+t_{\rm solve}$ measured for ONE seed (20261116) per cell, $T_{\rm states}$ = `ks.coarse_states` (3.3 s at $B=0$ and 1.1 s at $B=1$ for 2x4; 0.1-0.2 s at 2x3), and $T_{\rm grid}=\sum_{e,L,g^2}T_{\rm job}$ (36 cells $\times$ 45 records = 1620 records). 2x2 records are not measured (the plan's "< 0.5 s"; the unit proxy gives about 0.01 s) and are set to 0.

Seed spread (needed because only one seed is timed): the subspace size $|B|$ of the unit sampler at 2x4 over the five study seeds (`seedspread.py`, 15 cells) varies by at most 6.1 % (max-min over mean), typically 1-4 %; with the $|B|^{3.4}$ law the dense solve of the worst seed is at most 1.10 times the mean. So the one-seed sums are good to about $\pm5$ %.

Measured per-record times of the proxies at 2x4, one seed (s; $|B|$ in brackets; "sparse" = `eigsh`, tens of milliseconds):

| cell | enc | $10^3$ | $3\cdot10^3$ | $10^4$ | $3\cdot10^4$ | $10^5$ | sum over the 9 shot values (1 seed) |
|---|---|---|---|---|---|---|---|
| $g^2=4$, $B=0$ | unit | 0.2 (670) | 1.0 (1002) | 4.0 (1465) | 12.3 (2017) | 37.3 (2812) | 55.0 s |
| $g^2=4$, $B=0$ | twelve | 0.4 (736) | 2.3 (1090) | 6.7 (1611) | 17.1 (2229) | 49.2 (3190) | 76.1 s |
| $g^2=4$, $B=1$ | unit | 0.1 (441) | 0.2 (703) | 0.8 (1027) | 3.6 (1497) | 11.6 (2068) | 16.3 s |
| $g^2=4$, $B=1$ | twelve | 0.1 (461) | 0.3 (756) | 1.0 (1120) | 4.1 (1670) | 15.3 (2349) | 20.9 s |
| $g^2=2$, $B=0$ | unit | 14.0 (2185) | 51.3 (3245) | 0.1 sparse (4687) | 0.1 sparse (6208) | 0.1 sparse (7918) | 67.8 s |
| $g^2=2$, $B=0$ | twelve | 21.5 (2596) | 84.6 (3841) | 1.1 sparse (5492) | 2.0 sparse (7142) | 3.3 sparse (8943) | 116.2 s |
| $g^2=2$, $B=1$ | unit | 3.6 (1513) | 14.5 (2350) | 58.7 (3567) | 0.0 sparse (4751) | 0.0 sparse (6017) | 77.3 s |
| $g^2=2$, $B=1$ | twelve | 5.7 (1762) | 29.2 (2833) | 0.5 sparse (4247) | 0.9 sparse (5629) | 1.5 sparse (6921) | 38.7 s |

Projection (one core; the times of one job include both sectors and 5 seeds; formula and inputs in `bench003_item5_projection.json`, script `proj5.py`):

| job $(e, L=4, g^2)$ | $B=0$ | $B=1$ | job total | over 30 min? |
|---|---|---|---|---|
| spinnet, $g^2=4$ | 278 s | 83 s | 6.0 min | no |
| spinnet, $g^2=2$ | 342 s | 388 s | 12.2 min | no |
| LSH, $g^2=4$ / $2$ | (same as spinnet) | | 6.0 / 12.2 min | no |
| twelve, $g^2=4$ | 384 s | 106 s | 8.2 min | no |
| twelve, $g^2=2$ | 585 s | 194 s | 13.0 min | no |
| all 2x3 jobs | | | $\le 0.3$ min each | no |
| all 2x2 jobs | | | about 0 | no |

| total CPU of the grid (one core) | spinnet | LSH | twelve | sum |
|---|---|---|---|---|
| projected | 18.3 min | 18.3 min | 21.5 min | **58.2 min = 0.97 h** |

Longest single job 13.0 min (twelve, 2x4, $g^2=2$); longest single record 84.6 s (twelve, 2x4, $g^2=2$, $B=0$, $3\cdot10^3$ shots; the worst case of the dense route, $|B|=4000$, is about 105 s). With the 18 jobs of plan 003 (encoding $\times$ lattice $\times$ point) on the 6 allotted cores the wall time is bounded below by the longest job (13 min) and is about 10-15 min. **No job needs more than 30 minutes.**

Sensitivities (all single-core):
- If `ks.coarse_states` is NOT cached between records (it is not `lru_cache`d; `ks.reference` is), every 2x4 record pays 3.3 s ($B=0$) or 1.1 s ($B=1$) more: about +3.3 min per 2x4 job, 6 jobs, +19.4 min in total (grid 1.29 h, longest job 16.3 min).
- Seed spread of the dense solve: at most +10 % of the dense part (about +0.1 h).
- The proxy omits the certificate bookkeeping, `indices_sha256` and JSON output of the production `solve` (each below a second per record by the size of the data) and the unit-codec encode / decode (microseconds per label); the twelve decode time (about 14 us per distinct string: 2.05 s at $10^5$ shots, $B=0$, $g^2=2$, 151 120 strings) is included.
- Worst combination of the three, for the longest job: 13.0 min -> about 17-18 min. The plan's rule (a job stays below 30 min; split by sector or shots if needed) is met with a factor of at least 1.7 in the worst case I can construct, and a factor 2.3 in the central estimate.

Dense-solve share (advisory, not a defect): 99.7 % of the unit-codec record time is the dense `eigh` of $\mathrm{ritz}$ (98.3 % from records with $|B|>1000$), while the sparse `eigsh` route needs 0.02-0.1 s on the same Hamiltonian at $|B|\approx4000$-$9000$. The plan's threshold $|B|\le4000$ (dense, to reuse `skqd.skqd.ritz` and its certificates) is what makes the grid cost about an hour instead of a few minutes. I did not change anything; this is information for the planner if M5 turnaround matters.

## Comparison with plan sections 11 (002 and 003), benchmark 002, and verdict table

| item | plan | measured | ratio | flag |
|---|---|---|---|---|
| `Model` 2x2 / 2x3 / 2x4 (shared, M1 code) | 0.05 / 0.4 / 3 s, 0.1 GB (plan 002) | 0.046 / 0.431 / 2.90 s, 66-124 MiB | 0.92 / 1.08 / 0.97 | none; -11 / -11 / -14 % against benchmark 002 |
| `build_step` / `build_term` | no figure in plans 002 / 003 | 0.18-0.58 s at 2x2 / 2x3; 0.23-0.32 s (twelve) and 8.1-8.5 s (spinnet, LSH) at 2x4; at most 460 MiB | -- | none |
| spin-network block synthesis of all 2x4 hopping terms | about 2 min, < 1 GB (plan 002) | 4.4 s (hop sum of the step), < 0.5 GiB | 0.04 | faster than plan |
| `m3` tests, all (125, 45 slow), `-n 3` | 21 s + 76 s (twelve + spinnet only, `-n 4`), < 4 GB | 52.5 s, 1.17 GiB largest process | 0.54 (and now includes LSH) | none |
| `m4` tests, all (68, 15 slow), `-n 3` | 79 s (slowest 30 s), `-n 2`, < 4 GB | 36.1 s (slowest 12.9 s), 1.13 GiB | 0.46 | none |
| `scripts/m4_counts.py` (all 9 runs) | "as step 3.9", < 4 GB | 6.5-260.6 s per (enc, L), 0.24-2.60 GiB (largest twelve 2x4) | -- | none |
| `scripts/m3_counts.py` twelve 2x4 | (no figure; plan 002 M3 tests < 4 GB) | 158.0 s, **4.37 GiB** | 1.09 of 4 GiB | **memory above the plan's "< 4 GB" for the M3 family** (soft: the cap in `run-capped` is 22 GB; the largest process holds the 1.9 M-key twelve step states) |
| SKQD record, 2x2 / 2x3 | < 0.5 s, < 1 GB | 2x3: unit up to 0.24 s, twelve up to 0.61 s per record (max over the grid; $g^2=2$, $B=0$, $10^5$ shots); 2x2 about 0.001 s; RSS < 130 MiB | 0.5 (unit) / 1.2 (largest twelve 2x3 record) | marginal on one twelve record, none |
| SKQD record 2x4, $g^2=4$, $B=0$, $10^4 / 3\cdot10^4 / 10^5$ shots, twelve | 7 / 34 / 58 s | 6.7 / 17.1 / 49.2 s | 0.96 / 0.50 / 0.85 | none (the plan's twelve times are explained by the larger overlap-rule subspace) |
| same, unit codecs | 5-8 / 20 / 34 s | 4.0 / 12.3 / 37.3 s | 0.5-0.8 / 0.62 / 1.10 | none |
| SKQD record 2x4, $g^2=2$, $B=0$, $10^3$ shots | 21 s (twelve), 12 s (unit), dense | 21.5 s, 14.0 s | 1.02 / 1.17 | none |
| SKQD record 2x4, $g^2=2$ at larger shots | "sparse route, to be measured in step 5.5" | dense records up to 84.6 s (twelve, $3\cdot10^3$ shots, $|B|=3841$), sparse records 0.0-3.3 s | -- | information |
| full M5 grid, one core | about 2 h in 18 jobs, each below 30 min | 0.97 h projected (0.97-1.29 h with the sensitivities), longest job 13.0 min (16.3 min), estimate | 0.49-0.65 | none; estimate, not a measurement |
| m1 + m2 non-slow tests, `-n 4` (vs benchmark 002) | 17.0 s, 61 tests | 14.3 s, 69 tests | 0.84 | none |
| `m2_decoder.py` (vs benchmark 002 and the tag) | 5.8-5.9 s (002) | 6.4 s; interleaved A/B against tag `fenc-milestone-2`: HEAD 6.5-6.6 s, tag 6.6-7.2 s | 1.09 vs 002 / 0.98 vs the tag | none (machine state; A/B clean) |
| physics output | -- | decoder: 0 of 54 file comparisons differ; the 18 m3 / m4 runs end PASS with max error $\le1.7\cdot10^{-12}$ against the tolerance $10^{-10}$; simulator output norm 1 to $5.5\cdot10^{-13}$, slack bound $\le1.2\cdot10^{-12}$ | -- | unchanged |
| nothing needs the cluster, GPU or desktop | -- | longest M3/M4 item: 261 s (m4 twelve 2x4); longest suite 52 s; longest projected M5 job 13 min | -- | confirmed |

## Notes and caveats

- This is a quieter machine than at benchmark 002 (other session idle, one other agent on cores 15-17), but items 1, 2 and 4 / the proxies ran concurrently with each other on separate P-cores, so their absolute times may carry a few percent of memory-bandwidth contention. Item 3 (suites) and the A/B ran with nothing of mine alongside.
- Item 1 medians are of 3 fresh processes (deterministic builders); item 2 and item 3 are single runs as requested; item 4 shows the scatter of 3 runs for the headline cells (twelve 3.04-3.22 s) and a 2.2-3.3 s range over all twelve runs.
- The M5 numbers are a projection from proxy code, with one seed, not from `run_cell`. The proxy omits the production bookkeeping, and the twelve decode loop is a plain Python loop over distinct strings (as `subspace` is specified). Re-measure with the real `run_cell` at step 5.4 / 5.5 (the first 2x4 job per encoding already gives the check).
- `peakrun.py` reports the largest single descendant, not the tree sum: under `-n 3` the three workers together use up to about 3 x 1.1 GiB.
- Nothing was run on the main working tree; its uncommitted step-5.2 / M4 work was not measured. The 2x2 M5 jobs and the twelve 2x2 proxies were not run (negligible by the plan).

## Verdict

PASS. M3 / M4 construction, count / verify scripts and acceptance suites are at or below plan section 11 (suites 0.46-0.54 of the plan time, 2x4 hopping synthesis 0.04 of the plan time), every run reproduced the PASS status with errors $\le1.7\cdot10^{-12}$, the decoder outputs are identical to the committed files, and no regression against benchmark 002 was found (M1/M2 overlap rows -11 % to -16 %; `m2_decoder.py` +9 % against 002 but -1 % against an interleaved A/B with the milestone-2 tag). Two soft flags, neither a regression: (1) `scripts/m3_counts.py` for twelve 2x4 peaks at 4.37 GiB, above the plan's "< 4 GB" for the M3 family (plan 003's own "< 4 GB" for `m4_counts.py` is met at 2.60 GiB); (2) plan 003's 2 h estimate for the M5 grid is a factor of about 2 high: projected 0.97 h on one core (up to 1.29 h if `coarse_states` is recomputed per record), no job over 13 min (16 min), while 99.7 % of it is the dense Ritz diagonalisation, an advisory for the planner. The M5 projection is an estimate from proxy code, not a measurement of `run_cell`.

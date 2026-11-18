# Benchmark report 006 -- M7 gate: compression-loop evaluator, variant `m7` build, `scripts/m7_counts.py`, report renderer with `--with-m7`

- Date: 2026-11-18
- Git commit: `498f8617` (measured in a clean `git worktree` created from it, `git status --short` empty before and after; removed at the end; `git worktree list` no longer shows it)
- Prompt in force: `prompts/004-m7-pattern-complete-cover-evaluator-amendment.md` (amends `prompts/003`), section 12 "Expected cost"
- Mode: benchmark (gate: tester full `reports/tests/062-m7-gate-full-m1-m7.md` PASS, audit `reports/audits/006-m7-milestone-audit.md` PASS WITH NOTES, T8 prose fix `reports/tests/064-m7-gate-t8-prose-recheck.md` PASS)
- Related: `reports/benchmarks/005-m6-report.md` (template and previous benchmark), `003-m3-m4-circuits.md` (build and counts times of the same quantities)
- Raw numbers and harness: `scratch/tester/bench006/` (`bench.py`, `bench_build.py`, `bench_worker.py`, job lists `jobs_*.json`, results `res_*.json`, logs `logs/`, consolidated `bench006.json`, outputs `out/`). Nothing written to `results/`; no source edited; no commit.

## Verdict: PASS

Everything stays within the stated budgets and the 30-minute rule: the longest single run is 205.9 s (12 % of 1800 s; the `m4_counts.py` comparison run of twelve 2x4) and the longest M7 item is the twelve 2x4 `m7` verification, 144.7 s with 4.48 GiB peak memory (plan 004 section 12: 4.4 GiB). No evaluator build comes near its wall limit (largest ratio 0.067). The `m7` step circuits cost more to build cold than the `compressed` ones (about +9 to +10 s for the spin-network and LSH steps, +0.6 to +1.0 s for twelve), which is the one-time price of running the frozen programs; warm builds cost 0.02 to 0.23 s. Every `m7` counts and verify file that I regenerated equals the committed one (0 differences outside provenance and timing), and the `m4_counts.py` outputs equal the committed compressed files, so the physics output did not change. No regression against benchmarks 003 or 005 was found; two comparisons look slower and are explained in section 5 (`m7` jobs do more work than `m4`).

## 1. Machine, load, software

| item | value |
|---|---|
| host / CPU | omnicommander, i7-12700KF (20 logical CPUs), 31 GiB RAM, no GPU used |
| cores | jobs pinned by `sched_setaffinity`, one job per core: cores 13 and 14 (P-core threads; 14's sibling 15 left idle, 13's sibling 12 belongs to another session) for all timings; cores 16 and 17 (E-cores, 3.8 GHz against 4.9 to 5.0 GHz) only for the first pass of the `m7` bulk jobs, which I repeated on 13 and 14 (the E-core times are about 2 times longer and are kept in `res_m7_bulk.json`, not used below) |
| software | Python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2, pygridsynth present (conda env `coding`), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`, `FENC_SRC` unset |
| harness | `bench.py`: each job is a fresh child process; wall by `perf_counter`; CPU time (user + sys) and peak RSS from `os.wait4` rusage of that child (for `run_candidate` and the build worker: the largest process of the tree); a job is killed after 1800 s (never needed); memory cap by `RLIMIT_AS`: 6 GB for evaluator, build and 2x2/2x3 jobs, 12 GB (`ulimit -v 12000000`) for the three 2x4 jobs of each script; the 2x4 jobs ran one at a time on core 14 |
| load | `/proc/loadavg` at job start 0.2 to 3.5 (the harness itself accounts for 1 to 2 of this; other sessions on other cores); logged per job in `res_*.json` (`loadavg_start`) |
| randomness | none: evaluator, builders and renderer are deterministic; no seeds. (The `m7` verify files use the fixed seeds recorded in their provenance; the regenerated files equal the committed ones.) |

## 2. Item 1: evaluator cost per task (`python -m fenc.compress.run_candidate <program> --task <task> --trial|--full`)

Each row: 3 repeats, each a fresh process, from `compress/programs/<task>/...` of the worktree; the four adopted programs (twelve-hop `r05-F1-005`, spinnet-hop `r05-F4-005`, lsh-transcoder `r02-F1-002`, lsh-diag `r02-F1-002`, from `results/compress/<task>.json` `adopted`) and the four seeds. "Evaluator wall" is the whole command. The spec's limit `build_timeout_s` = `BUILD_STARTUP_S` (30 s) + `BUILD_PER_JOB_S` (5 s) x (number of builds) bounds only the build worker (`evaluate._build_in_subprocess`), not the lattice/verification part that follows; therefore I also timed the build worker alone (`bench_worker.py`, the same jobs as `evaluate_program`, 3 fresh-process repeats) and compare that with the limit.

| task | program | mode | evaluator wall, min / median / max (s) | CPU median (s) | peak RSS (GiB) | build worker wall, median (s) | build limit (s, jobs) | build / limit | key (CX, T, depth, wires) | worst error | exit |
|---|---|---|---|---|---|---|---|---|---|---|---|
| twelve-hop | r05-F1-005 | trial | 1.95 / 1.96 / 1.96 | 1.95 | 0.124 | 0.88 | 40 (2) | 0.022 | (76, 1048, 116, 8) | 5.5e-15 | 0 |
| twelve-hop | r05-F1-005 | full | 2.82 / 2.84 / 2.84 | 2.83 | 0.144 | 1.23 | 75 (9) | 0.016 | (76, 1048, 116, 8) | 3.5e-14 | 0 |
| twelve-hop | seed | trial | 2.23 / 2.25 / 2.26 | 2.24 | 0.187 | 1.27 | 40 (2) | 0.032 | (544, 1932, 975, 12) | 3.9e-14 | 0 |
| twelve-hop | seed | full | 3.22 / 3.25 / 3.25 | 3.24 | 0.185 | 1.43 | 75 (9) | 0.019 | (544, 1932, 975, 12) | 2.1e-13 | 0 |
| spinnet-hop | r05-F4-005 | trial | 7.42 / 7.44 / 7.51 | 7.42 | 0.195 | 4.69 | 140 (22) | 0.034 | (377, 9336, 88, 9) | 6.7e-15 | 0 |
| spinnet-hop | r05-F4-005 | full | 39.24 / 39.33 / 39.41 | 39.26 | 1.023 | 16.79 | 345 (63) | 0.049 | (843, 21344, 92, 11) | 1.1e-14 | 0 |
| spinnet-hop | seed | trial | 4.62 / 4.64 / 4.65 | 4.63 | 0.200 | 2.18 | 140 (22) | 0.016 | (1712, 57920, 2150, 8) | 8.1e-14 | 0 |
| spinnet-hop | seed | full | 51.82 / 52.73 / 52.93 | 52.61 | 0.975 | 23.14 | 345 (63) | 0.067 | (5596, 209760, 8412, 9) | 2.7e-13 | 0 |
| lsh-transcoder | r02-F1-002 | trial | 0.81 / 0.81 / 0.81 | 0.81 | 0.115 | 0.48 | 50 (4) | 0.010 | (22, 16, 22, 6) | 1.2e-15 | 0 |
| lsh-transcoder | r02-F1-002 | full | 56.79 / 56.82 / 57.29 | 56.66 | 1.010 | 0.57 | 60 (6) | 0.009 | (22, 16, 22, 6) | 2.5e-14 | 0 |
| lsh-transcoder | seed | trial | 1.17 / 1.18 / 1.27 | 1.17 | 0.178 | 0.71 | 50 (4) | 0.014 | (29, 27, 33, 6) | 1.2e-15 | 0 |
| lsh-transcoder | seed | full | 55.01 / 55.13 / 55.48 | 54.97 | 1.011 | 0.71 | 60 (6) | 0.012 | (29, 27, 33, 6) | 2.6e-14 | 0 |
| lsh-diag | r02-F1-002 | trial | 2.17 / 2.18 / 2.21 | 2.17 | 0.122 | 0.94 | 50 (4) | 0.019 | (2, 1186, 3, 24) | 1.9e-14 | 0 |
| lsh-diag | r02-F1-002 | full | 10.18 / 10.20 / 10.20 | 10.17 | 0.268 | 5.00 | 75 (9) | 0.067 | (2, 2294, 3, 36) | 1.8e-13 | 0 |
| lsh-diag | seed | trial | 2.42 / 2.48 / 2.48 | 2.46 | 0.185 | 1.33 | 50 (4) | 0.027 | (240, 2572, 76, 24) | 1.1e-14 | 0 |
| lsh-diag | seed | full | 9.94 / 10.04 / 10.04 | 10.01 | 0.245 | 4.57 | 75 (9) | 0.061 | (504, 5220, 84, 36) | 1.6e-14 | 0 |

Commands: `python -m fenc.compress.run_candidate <program> --task <task> --trial|--full --json out/<id>.json` (`jobs_rc_r1.json`, `jobs_rc_r23.json`); `python bench_worker.py <program> <task> <mode>` (`jobs_bw.json`).

Reading:
- All 48 evaluator runs exit 0 (valid), and every key equals the archived one: (76, 1048, 116, 8), (843, 21344, 92, 11), (22, 16, 22, 6), (2, 2294, 3, 36). Worst error $2.7\times10^{-13}$ against the tolerance $10^{-10}$ (seed spinnet-hop full).
- Build worker against its limit: the largest ratio is 0.067 (spinnet seed full 23.1 s of 345 s; lsh-diag adopted full 5.0 s of 75 s). The spinnet 345 s budget is used to 5 % by the adopted program (16.8 s) and 7 % by the seed. The 75 s cited by report 060 (full limit of twelve-hop and lsh-diag, 9 builds) is used to 1.6 % and 6.7 %. No build comes within a factor 14 of its limit.
- The long wall of `lsh-transcoder` full (56.8 s adopted, 55.1 s seed) is the task-level lattice run after the build (build worker 0.57 s of 60 s); it is not governed by the 60 s limit. Likewise spinnet full is 39.3 s (adopted) and 52.7 s (seed) of which 16.8 and 23.1 s are the build.
- Spread over 3 repeats is below 3 % everywhere. Peak RSS at most 1.02 GiB (spinnet and lsh-transcoder full), plan 004 section 12 gives "< 2 GB".
- Plan 004 section 12 and plan 003: `evaluate_program`, spinnet-hop seed, mode full, "52 s with the label cover" (plan 003) and "77 to 94 s" inside test E9 (with other work): measured 52.7 s alone; mode trial "about 9 s": measured 4.6 s.

## 3. Item 2: build of the whole step, variant `m7` against `compressed` (`terms.build_step(enc, Lx, theta, 4.0, None, variant)`, theta = dt of the B=0 sector)

`bench_build.py <enc> <Lx> <variant>`: a fresh process imports `fenc`, builds `ks.model(Lx)` and `ks.reference(Lx, 4.0, 0)` (timed separately: model 0.05 / 0.43 / 2.9 s for 2x2 / 2x3 / 2x4, equal to benchmark 003: 0.046 / 0.431 / 2.90 s), then calls `build_step` three times. "Cold" = first call (includes loading the archive entry and the frozen program, building the programs on their contexts, checking the sha256); "warm" = median of the second and third call in the same process. 3 repeats per row (54 processes), min / median / max of the cold times.

| enc | lattice | circuits / wires / gates (m7) | compressed cold: min / median / max (s) | 003 compressed (s) | m7 cold: min / median / max (s) | m7 / compressed cold | m7 minus compressed cold (s) | compressed warm (s) | m7 warm (s) | peak RSS compressed / m7 (MiB) |
|---|---|---|---|---|---|---|---|---|---|---|
| twelve | 2x2 | 6 / 16 / 1108 | 0.257 / 0.257 / 0.257 | 0.256 | 1.258 / 1.261 / 1.263 | 4.9 | 1.00 | 0.042 | 0.085 | 121 / 196 |
| spinnet | 2x2 | 6 / 11 / 334 | 0.329 / 0.330 / 0.332 | 0.330 | 9.142 / 9.154 / 9.187 | 27.8 | 8.82 | 0.003 | 0.019 | 192 / 306 |
| lsh | 2x2 | 8 / 12 / 611 | 0.327 / 0.334 / 0.335 | 0.365 | 9.576 / 9.588 / 9.648 | 28.7 | 9.25 | 0.004 | 0.022 | 192 / 312 |
| twelve | 2x3 | 10 / 19 / 2013 | 0.275 / 0.278 / 0.279 | 0.280 | 0.900 / 0.902 / 0.905 | 3.2 | 0.62 | 0.074 | 0.149 | 124 / 195 |
| spinnet | 2x3 | 10 / 15 / 933 | 0.572 / 0.574 / 0.574 | 0.572 | 10.387 / 10.390 / 10.443 | 18.1 | 9.82 | 0.010 | 0.076 | 202 / 310 |
| lsh | 2x3 | 12 / 24 / 1358 | 0.573 / 0.578 / 0.579 | 0.580 | 10.714 / 10.733 / 10.777 | 18.6 | 10.16 | 0.010 | 0.080 | 203 / 318 |
| twelve | 2x4 | 14 / 26 / 2920 | 0.323 / 0.324 / 0.325 | 0.320 | 1.350 / 1.352 / 1.362 | 4.2 | 1.03 | 0.107 | 0.226 | 158 / 226 |
| spinnet | 2x4 | 14 / 19 / 1520 | 7.805 / 7.823 / 8.018 | 8.232 | 16.512 / 16.525 / 16.566 | 2.1 | 8.70 | 0.022 | 0.171 | 459 / 547 |
| lsh | 2x4 | 16 / 36 / 2096 | 7.935 / 7.945 / 7.970 | 8.125 | 17.110 / 17.307 / 17.341 | 2.2 | 9.36 | 0.024 | 0.193 | 458 / 545 |

Reading:
- `compressed` cold builds are unchanged from benchmark 003 (compare columns 4 and 5: eight of nine within $-5$ % to $+1.2$ %, one at $-8.5$ %: lsh 2x2 0.334 against 0.365 s).
- `m7` cold builds cost +0.6 to +1.0 s for twelve and about +8.7 to +10.2 s for the spin-network and LSH steps. The extra cost is nearly the same at every lattice size (8.8, 9.8, 8.7 s for spinnet; 9.3, 10.2, 9.4 s for lsh), i.e. a fixed one-time cost of running the frozen hop programs on the evaluator's contexts, not a cost that grows with the lattice (a guess from the numbers; I did not profile the program load). Relative to `compressed`, the ratio is 28 times at 2x2 and 2.1 times at 2x4, where the production spin-network build (7.8 s) already dominates.
- Warm `m7` builds are 0.019 to 0.226 s, because the programs are cached after the first call. The whole-step build is not on the SKQD hot path (the circuits are built once per (encoding, lattice, point) and reused).
- `m7` steps are smaller (gates 334 / 933 / 1520 for spinnet 2x2 / 2x3 / 2x4 against 583 / 3267 / 8217 compressed), with the same wires.
- Peak RSS grows by about 68 to 120 MiB (the program and its caches): at most 547 MiB at 2x4.

## 4. Item 3: `scripts/m7_counts.py` per (encoding, lattice), `--what counts` and `--what verify`

Commands (worktree, one run each, as in benchmark 003): `python scripts/m7_counts.py --only <enc>,<L> --what counts|verify --out scratch/tester/bench006/out/<id>`; 2x2 and 2x3 on cores 13 and 14 (two at a time), the three 2x4 pairs one at a time on core 14 with `ulimit -v 12000000` (never two 12 GB jobs at once; the only job that needs it, twelve 2x4 verify, peaked at 4.48 GiB). For the comparison, `python scripts/m4_counts.py --only <enc>,<L> --what all --out ...` (variant `compressed`, as benchmark 003) was run now under the same conditions. All 18 `m7` and 9 `m4` runs exit 0 and every file `status` is PASS with `git_dirty_study` false and `provenance_errors` empty.

| lattice | enc | m7 counts wall (s) / RSS (GiB) | m7 verify wall (s) / RSS (GiB) | m7 counts + verify (s) | m4 `--what all` now (s) / RSS (GiB) | m4 in benchmark 003 (s) | m4 now / 003 | m7 / m4 now |
|---|---|---|---|---|---|---|---|---|
| 2x2 | twelve | 5.0 / 0.20 | 9.0 / 0.21 | 14.0 | 11.9 / 0.24 | 13.9 | 0.86 | 1.17 |
| 2x2 | spinnet | 12.7 / 0.31 | 13.5 / 0.31 | 26.2 | 5.5 / 0.27 | 6.5 | 0.85 | 4.76 |
| 2x2 | lsh | 13.1 / 0.32 | 14.3 / 0.31 | 27.4 | 5.7 / 0.27 | 6.9 | 0.82 | 4.84 |
| 2x3 | twelve | 5.4 / 0.21 | 24.4 / 0.24 | 29.8 | 38.4 / 0.35 | 45.8 | 0.84 | 0.78 |
| 2x3 | spinnet | 16.2 / 0.32 | 24.2 / 0.31 | 40.4 | 15.8 / 0.29 | 17.1 | 0.92 | 2.56 |
| 2x3 | lsh | 16.7 / 0.32 | 26.4 / 0.32 | 43.1 | 15.7 / 0.28 | 17.3 | 0.91 | 2.75 |
| 2x4 | twelve | 9.5 / 0.24 | 144.7 / 4.48 | 154.2 | 205.9 / 2.59 | 260.6 | 0.79 | 0.75 |
| 2x4 | spinnet | 25.9 / 0.54 | 94.8 / 1.04 | 120.8 | 84.8 / 1.03 | 87.1 | 0.97 | 1.42 |
| 2x4 | lsh | 26.9 / 0.57 | 104.9 / 1.08 | 131.8 | 75.3 / 1.03 | 92.5 | 0.81 | 1.75 |

Reading:
- Against the plan: all 18 runs are far below 30 minutes (largest 144.7 s); the whole set of 18 runs is 588 s of core time (plan 004 section 12: "about 25 core-minutes" for all 21 verify files, "< 15 min on three cores"). Twelve 2x4 verification: 4.48 GiB peak, plan 004 section 12 "4.4 GiB (benchmark 003)", and benchmark 003's 4.37 GiB for the m3 twelve 2x4 run; the 4 GB class of plan 003 section 11 is exceeded by 12 %, as it already was in benchmark 003 (soft: the shared slice allows 22 GB). All other runs stay under 1.1 GiB.
- Physics output: for all 18 `m7` files (counts and verify), in both the P-core pass and the first (E-core) pass for the 2x2 and 2x3 jobs the comparison with the committed `results/{counts,verify}/m7_*.json` found 0 differences in every field (including every error, CX, $T$ and CZ number to relative $10^{-9}$) except provenance, `wall_s`, `seconds` and `timeout_s` (`cmp_m7.py`, `cmp_m7_P.py`; a control comparing two different files gave 334 differences, so the comparison is not vacuous). All 9 `m4` compressed counts and verify files and the three `r05-F2-005` files equal the committed ones as well; the only differences are in `table_variants.json`, which with `--only` holds one row instead of 9, as expected.
- Comparison with benchmark 003 (compressed, `m4_counts.py`): the same quantity re-measured now is 0.79 to 0.97 of the 003 wall (faster by 3 to 21 %); peak RSS 2.59 GiB (twelve 2x4) against 2.60. No regression of the M4 script, even though `verify.py`, `m3_counts.py` and `m4_counts.py` changed after benchmark 003 (the pattern-complete cover of plan 004; `git diff 8b2c495b 498f8617 --stat`).
- `m7` against `m4` (last column): twelve is 0.75 to 1.17 times; spinnet and LSH are 4.8 times (2x2), 2.6 to 2.8 times (2x3) and 1.4 to 1.75 times (2x4). The extra time is the one-time program load of about 9 to 10 s inside the counts job (section 3) plus the larger verification (pattern-complete cover at both points and steps k = 1 to 4, a different and larger task than `m4`'s). These exceed the 10 % slowdown threshold only as a comparison across different workloads, not as a slowdown of an unchanged workload; no earlier benchmark exists for `m7`, so this report is its baseline.

## 5. Item 4: `scripts/m6_report.py --with-m7` (render and `--check`), 5 repeats each, core 14

Commands (cwd = study folder of the worktree): `python scripts/m6_report.py --with-m7 --out scratch/tester/bench006/out/render_m7_$i`, `python scripts/m6_report.py --with-m7 --check`, and for reference the default `python scripts/m6_report.py --out .../render_def_$i`.

| check | expected | got | tolerance | PASS/FAIL |
|---|---|---|---|---|
| `--with-m7` render, 5 repeats, exit code | 0 | 0 x 5 | exact | PASS |
| `--with-m7` render wall | below 1800 s; benchmark 005: 2.45 to 3.84 s (default render) | median 2.21 s, min 2.19, max 2.22 (CPU median 2.20 s) | 1800 s | PASS |
| `--with-m7` `--check`, exit code and text | `CHECK PASS` | 0 x 5, `CHECK PASS: 22 files identical to a fresh render` | exact | PASS |
| `--with-m7` `--check` wall | benchmark 005: 2.32 to 3.97 s | median 2.23 s, min 2.22, max 2.24 | 1800 s | PASS |
| default render (no flag) wall | benchmark 005: 2.45 to 3.84 s | median 2.13 s, min 2.12, max 2.14 (19 files) | 1800 s | PASS |
| peak RSS | benchmark 005: 0.124 GiB | 0.137 GiB (`--with-m7`), 0.126 GiB (default) | 4 GiB | PASS |
| the 5 `--with-m7` renders identical to each other and to the committed `results/report` | identical | identical (sha256 of all 22 files, PDFs included); default renders identical to each other (19 files) | exact | PASS |

Reading: the renderer needs 2.2 s with the m7 section (22 files) and 2.1 s without; this is no slower than the 2.5 to 3.8 s of benchmark 005 (cores 15 to 17 then, a P-core pair now; the spread of 005 between two groups of times does not appear here: 2.12 to 2.24 s). Memory 0.137 GiB against 0.124 GiB, +10 %, from the added JSON files (100 against 78). The T8 prose of commit 498f8617 costs nothing measurable.

## 6. Item 5 (not re-run)

The m7 acceptance folder wall time is the 327 s of tester report 062; per the coordinator, the whole suite was not re-run. The unit suite (593 tests, 199 s on one process) was timed in reports 063 and 064.

## 7. Comparison summary and regressions

| quantity | previous | now | change | threshold 10 % |
|---|---|---|---|---|
| `build_step` compressed, 9 (enc, L) | benchmark 003 (0.256 to 8.232 s) | 0.257 to 7.823 s | $-5$ % to $+1.2$ %, one $-8.5$ % | none |
| `ks.model` 2x2 / 2x3 / 2x4 | 0.046 / 0.431 / 2.90 s | 0.05 / 0.43 / 2.9 s | 0 | none |
| `m4_counts.py` per (enc, L), 9 runs | benchmark 003 (5.5 to 260.6 s per run) | 0.79 to 0.97 of 003 | faster | none |
| `m4_counts.py` twelve 2x4 peak RSS | 2.60 GiB | 2.59 GiB | 0 | none |
| `m6_report.py` render / `--check` | benchmark 005: 2.45 to 3.84 s / 2.32 to 3.97 s | 2.13 s (default), 2.21 s / 2.23 s (`--with-m7`) | faster (machine differs) | none |
| `m6_report.py` peak RSS | 0.124 GiB | 0.126 GiB (default), 0.137 GiB (`--with-m7`) | +2 % / +10 % | borderline, input growth |
| evaluator `run_candidate` spinnet seed full | plan 003: 52 s | 52.7 s | +1 % | none |
| `m7` variant (new) | none | see sections 3 and 4 | baseline | n/a |

Regressions: none against an earlier benchmark of an unchanged quantity. Things to know (not failures): (a) `m7` cold step build costs +9 to +10 s for spinnet and LSH over `compressed`; (b) `m7_counts.py` for spinnet and LSH costs 1.4 to 4.8 times `m4_counts.py` for the same (encoding, lattice), because it does more (program load, pattern-complete cover at both points); (c) twelve 2x4 `m7` verification needs 4.48 GiB, above the "< 4 GB" class of plan 003 section 11 (already so in 003 and recorded in plan 004 section 12 as 4.4 GiB).

## 8. Problems and assumptions

- Core types: 13 and 14 are P-core threads at 4.9 to 5.0 GHz; the E-core pass (cores 16, 17) gave 2 times longer wall for the same `m7` job (spinnet 2x2 counts 25.6 s on core 17, 12.7 s on core 13), so times on E-cores must not be compared with P-core times. All tables above use cores 13 and 14. Benchmark 003 and 005 used other cores of the same CPU; the comparison against them is therefore within the machine-noise class stated in 005 (a factor 1.6 between groups of runs), and my faster numbers against 003 and 005 are not claimed as improvements.
- Single runs (as in benchmark 003) for item 3 and for the `m4` comparison; 3 repeats for items 1 and 2; 5 repeats for item 4. The peak RSS of `run_candidate` is the maximum over the process tree (rusage of waited descendants gives the largest, not the sum).
- The evaluator limit comparison uses the build worker time (what `build_timeout_s` bounds), measured separately by `bench_worker.py` with the same job list as `evaluate_program`; the whole-command wall is also given.
- `m7` outputs written by the benchmark carry `git_dirty_study` false and commit `498f8617`, because the worktree was clean; they were compared with the committed files and then left in `scratch/tester/bench006/out/` (not in `results/`).
- The comparison ignored the keys `provenance`, `wall_s`, `seconds`, `timeout_s`; every other leaf (550 in a counts file of twelve 2x2) was compared; floats at relative $10^{-9}$.

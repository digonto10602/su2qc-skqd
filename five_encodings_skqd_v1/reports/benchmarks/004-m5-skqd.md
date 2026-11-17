# Benchmark report 004 -- M5 SKQD grid (`scripts/m5_skqd.py`, `fenc.skqd_run.run_cell`, `m2_decoder.py --statistic nosector`, m5 acceptance suite) and its cost against the M5 projection of benchmark 003

- Date: 2026-11-17 (runs 10:25-10:56 local)
- Git commit measured: `5f73aa79` (master HEAD, audit 004 commit; clean detached worktree `scratchpad/wt_bench004`, removed at the end). `git diff 88012b39 5f73aa79 -- src scripts tests` is empty, so this is the code that produced `results/skqd` (`88012b39`). A second worktree of tag `fenc-milestone-4` (`dfd0cb3b`, removed at the end) was used only for the interleaved A/B of item 6. Nothing was run on the main working tree; its uncommitted M6 files (`scripts/m6_report.py` and others) were not measured.
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md`, section 11 (expected cost).
- Mode: benchmark (gate: tester full PASS `reports/tests/035-m5-gate-full.md`, audit PASS WITH NOTES `reports/audits/004-m5-gate.md`)
- Related: `reports/benchmarks/003-m3-m4-circuits.md` (its section 5 is the M5 projection tested here), `002-m2-codecs.md`; coordinator production logs `scratch/coordinator/m5prod/`.
- Raw numbers, harnesses and logs: `scratch/tester/bench004/` (`bench004.json` index; `item1_sequential.json`, `item1_parallel.json`, `item1_records_2x4.json`, `breakdown/*.json`, `item3_scaling.json`, `item3_eigh_vs_evr.json`, `item6_ab_build.json`, `raw/*`). The harness scripts (`breakdown.py`, `scaling.py`, `scaling_real.py`, `bench_build.py`, `seq_jobs.sh`, `par_jobs.sh`, `ab_build.sh`, `busylog.py`) wrap or call the worktree package at run time; no source file was edited and nothing was written to `results/`.

## Verdict: PASS (no regression, physics output bit-identical)

Headline: the whole M5 grid (18 jobs, 1620 records) costs **574 s = 9.6 min = 0.16 h on one thread**, against the 0.97 h projected in benchmark 003 (ratio 0.16) and the "about 2 h" of plan 003 section 11 (ratio 0.08). The longest job is 148.6 s (twelve, 2x4, $g^2=2$), against the projected 13.0 min (ratio 0.19). The coordinator's 6-parallel schedule has a makespan of about 230 s on my re-run (211 s in production). Peak memory of any job is 0.68 GiB. Output of both of my runs is identical to the committed `results/skqd` in every field except `wall_s` (2 x 1620 records, 0 mismatches). No slowdown above 20 % against benchmark 003 or against tag `fenc-milestone-4` in any shared code. The plan-cost mismatch is in the favourable direction and has a measured cause (section 3, item 3).

## Machine and settings

| item | value |
|---|---|
| host / CPU | omnicommander, 12th Gen Intel Core i7-12700KF, 20 logical CPUs (pairs 10/11, 12/13, 14/15 are the two threads of a P-core; 9 is the sibling of 8) |
| **core rule (coordinator message, mid-task)** | all my jobs on logical CPUs **9-14 only**; 15-17 left to the coordinator's builder. No job of mine ever ran on 15-17. Single-process items on CPU 10 or 12 (the sibling threads 11 and 13 idle unless a parallel run was active); the 6-parallel run and the suites on `taskset -c 9-14` |
| GPU | none (exact numpy/scipy, CPU only) |
| software | Python 3.12.16, numpy 2.5.4, scipy 1.18.1, conda env `coding`; `OMP/OPENBLAS/MKL_NUM_THREADS=1`; `PYTHONDONTWRITEBYTECODE=1`; `FENC_SRC` unset |
| wrappers | `scratch/builder4/peakrun.py` (wall and `ru_maxrss` of the largest single descendant; every item-1 job is one process, so it is the process peak) |
| seeds | SKQD grid seeds 20261116-20261120 (the study's); random subsets 20261116; breakdown records seeds 20261116 and 20261117 |
| **background load** (`raw/busy.log`, 4 s samples of `/proc/stat`, 521 samples 10:25:29-11:00:10) | whole session: mean busy CPUs 0-8 = 0.22 (the other Claude session; max 1.45), 9-14 = 2.05 (almost all mine), 15-17 = 0.46 (max 3.00: the coordinator's builder), 18-19 = 0.06; load average mean 2.9. Sequential item 1 (10:25:50-10:35:17): 0-8 0.31, 9-14 1.85 (my CPU 10 + the breakdown / scaling harness on CPU 12), 15-17 0.09. 6-parallel run (10:49:10-10:52:55): 0-8 0.06, 9-14 5.02, **15-17 1.13 (max 3.00)**, load1 5.9. Suites (10:54-10:56:30): 9-14 2.61, 15-17 0.12 |
| repeats | item 1: one sequential run, one 6-parallel run (plus the coordinator's production run); item 2: 2 seeds per record; item 3: one run per size; item 4: 3 runs head and 3 runs tag, interleaved; item 5: 3 runs; item 6: build A/B 3 interleaved pairs per combination |

Problem sizes ($j_{\max}=\tfrac12$): points $(g^2,m)=(4,0.75)$ and $(2,0.375)$; sector dimension ($2B=0$ / $2B=2$) 38/20, 677/426, 12843/8934 for 2x2 / 2x3 / 2x4; circuits per cell 44 ($B=0$) / 16 ($B=1$) at 2x4; shots per circuit 10, 30, ..., $10^5$ (9 values) times 5 seeds times 2 sectors = 90 records per job.

## 1. `scripts/m5_skqd.py`: the 18 jobs

Commands: `python scripts/m5_skqd.py --enc E --lattice L --g2 G --out <outside the worktree>`, behind `peakrun.py`, `taskset -c 10`, strictly one job at a time (driver `seq_jobs.sh`). All 18: exit 0, status `DONE`, 90 records each.

| job | sequential wall s | peak RSS GiB | longest record s (twoB, shots, \|B\|, route) | routes (dense / sparse) | 6-parallel (mine) s | 6-parallel (production) s |
|---|---|---|---|---|---|---|
| twelve 2x2 $g^2=4$ / $2$ | 0.8 / 0.9 | 0.07 | 0.09 | 90 / 0 | 0.9 / 0.9 | 1 / 1 |
| spinnet 2x2 $g^2=4$ / $2$ | 0.5 / 0.5 | 0.07 | 0.09 | 90 / 0 | 0.5 / 0.5 | 0 / 0 |
| lsh 2x2 $g^2=4$ / $2$ | 0.5 / 0.5 | 0.07 | 0.09 | 90 / 0 | 0.5 / 0.5 | 0 / 1 |
| twelve 2x3 $g^2=4$ | 5.4 | 0.10 | 0.79 (first record, cold) | 90 / 0 | 9.2 | 9 |
| twelve 2x3 $g^2=2$ | 12.4 | 0.10 | 0.83 | 90 / 0 | 20.6 | 21 |
| spinnet 2x3 $g^2=4$ / $2$ | 2.2 / 3.5 | 0.10 | 0.81 | 90 / 0 | 3.8 / 6.1 | 4 / 6 |
| lsh 2x3 $g^2=4$ / $2$ | 2.2 / 3.5 | 0.10 | 0.78 | 90 / 0 | 2.6 / 3.9 | 2 / 4 |
| twelve 2x4 $g^2=4$ | 79.5 | 0.52 | 6.80 (0, $10^5$, 3136, dense) | 90 / 0 | 193.1 | 175 |
| spinnet 2x4 $g^2=4$ | 54.1 | 0.42 | 6.83 (first record, cold) | 90 / 0 | 141.5 | 124 |
| lsh 2x4 $g^2=4$ | 50.3 | 0.43 | 6.62 (first record, cold) | 90 / 0 | 115.7 | 77 |
| twelve 2x4 $g^2=2$ | **148.6** | **0.68** | 11.33 (0, 3000, 3898, dense) | 60 / 30 | 207.5 | 191 |
| spinnet 2x4 $g^2=2$ | 100.6 | 0.59 | 7.18 (2, $10^4$, 3522, dense) | 65 / 25 | 228.6 | 210 |
| lsh 2x4 $g^2=2$ | 108.0 | 0.59 | 8.54 (2, $10^4$, 3567, dense) | 65 / 25 | 207.4 | 190 |

(2x2 and 2x3 rows list the two points where they differ; "first record, cold" is the 6-7 s that the first record of every 2x4 job pays for `ks.model` plus `coarse_states`, item 2.)

| quantity | benchmark 003 projection | measured | ratio |
|---|---|---|---|
| total single-thread time of the 18 jobs | 58.2 min = 0.97 h (0.97-1.29 h with sensitivities) | **574.0 s = 9.57 min** (sum of the 18 `peakrun` walls; the sum of the record walls is 568.0 s) | 0.16 |
| plan 003 section 11, full grid | about 2 h | 9.57 min | 0.08 |
| longest job | 13.0 min (twelve 2x4 $g^2=2$; 16.3 min with the sensitivities) | 148.6 s = 2.48 min (the same job) | 0.19 |
| longest single record | 84.6 s (twelve 2x4, $g^2=2$, $B=0$, $3\cdot10^3$ shots; worst case of the dense route about 105 s) | 11.33 s (twelve 2x4, $g^2=2$, $B=0$, $3\cdot10^3$ shots, $\lvert B\rvert=3898$, seed 20261120) | 0.13 |
| projected jobs by size | 2x4: 6.0 / 12.2 / 8.2 / 13.0 min (spinnet, LSH $g^2=4$/2; twelve $g^2=4$/2); 2x3 at most 0.3 min | 2x4: 0.84-0.90 / 1.68-1.80 / 1.32 / 2.48 min; 2x3 at most 0.21 min | 0.14-0.19 |
| memory, largest job | plan: record < 2 GB, run < 4 GB | 0.68 GiB (twelve 2x4 $g^2=2$) | 0.34 of 2 GB |

The 6-parallel schedule of the coordinator (`run_m5prod.sh`: CPU 9 twelve $g^2=2$ chain, 10 twelve $g^2=4$, 11 spinnet $g^2=2$, 12 spinnet $g^2=4$, 13 LSH $g^2=2$, 14 LSH $g^2=4$, each chain 2x4, 2x3, 2x2): production per-chain sums 193 / 205 / 211 / 134 / 191 / 83 s, makespan 211 s (longest job 210 s, spinnet 2x4 $g^2=2$). My re-run with the same schedule on CPUs 9-14: chain sums 209 / 223 / 230 / 151 / 208 / 122 s, **makespan about 230 s** (launch 10:49:06, last job ended 10:52:56; `makespan_s` in `raw/par_status.txt` is empty because `bc` is not installed, the number is the longest chain sum, 229.6 s), longest job 228.6 s. Sum of the 18 walls in parallel: 1144 s (mine), 1017 s (production), against 574 s sequential: with six jobs on 6 logical CPUs of three P-core pairs each job runs 1.4-2.6 times slower than alone on a P-core (SMT sharing), so the speed-up of the 6-wide schedule over the sequential run is 574/230 = 2.5, not 6. Mine is 9-14 % slower than production per 2x4 job (chains 9-12, 13) and +50 % for LSH 2x4 $g^2=4$ (115.7 s against 77 s): that job ran on CPU 14, the sibling of CPU 15, and CPUs 15-17 carried the coordinator's builder (mean 1.13 busy, up to 3.0) during my run and (apparently) less during production. A guess, not tested: SMT contention.

Physics output: all 1620 records of the sequential run and all 1620 of the parallel run equal the committed `results/skqd/*.json` records in every field except `wall_s` (exact `!=` on every key; sha256 of the indices, $E_R$, $r_H$, errors, sizes, routes; 0 mismatches in both runs). The committed run is itself reproduced bit for bit at different thread-sharing conditions.

## 2. Per-record cost breakdown at 2x4 (twelve and spinnet, both points and sectors, $10^3$ and $10^5$ shots)

Harness `breakdown.py` (timers around `skqd_run.sample`, `subspace`, `solve` in the order of `run_cell`; module attributes wrapped at run time; CPU 12; the second seed 20261117 is shown, caches warm; "sample" excludes the cold build of the per-class overlap tables of `twelve`, which is listed separately). `run_cell` as a whole was run on the same inputs and gives the same $E_R$ and `indices_sha256` in all 64 records; its wall differs from the sum of my three timers by at most 0.29 s (call overhead and timer noise). LSH equals spinnet (same states, same labels); its `run_cell` times are within 10 % of spinnet's (item 1).

| enc | $g^2$ | $B$ | shots/circuit | route | $\lvert B\rvert$ | distinct strings | sample s | subspace (decode) s | solve s | of which eigensolve s | total s | solve share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| spinnet | 4 | 0 | $10^3$ | dense | 679 | 679 | 0.020 | 0.005 | 0.056 | 0.052 | 0.081 | 69 % |
| spinnet | 4 | 0 | $10^5$ | dense | 2789 | 2789 | 0.036 | 0.020 | 4.037 | 4.023 | 4.094 | 99 % |
| spinnet | 4 | 1 | $10^3$ | dense | 409 | 409 | 0.007 | 0.003 | 0.016 | 0.013 | 0.025 | 62 % |
| spinnet | 4 | 1 | $10^5$ | dense | 2021 | 2021 | 0.011 | 0.013 | 1.447 | 1.439 | 1.471 | 98 % |
| spinnet | 2 | 0 | $10^3$ | dense | 2157 | 2157 | 0.027 | 0.014 | 1.764 | 1.755 | 1.806 | 98 % |
| spinnet | 2 | 0 | $10^5$ | sparse | 7934 | 7934 | 0.081 | 0.052 | 0.073 | 0.066 | 0.206 | 36 % |
| spinnet | 2 | 1 | $10^3$ | dense | 1481 | 1481 | 0.009 | 0.010 | 0.554 | 0.548 | 0.572 | 97 % |
| spinnet | 2 | 1 | $10^5$ | sparse | 5979 | 5979 | 0.022 | 0.038 | 0.039 | 0.033 | 0.100 | 39 % |
| twelve | 4 | 0 | $10^3$ | dense | 730 | 3033 | 0.041 | 0.039 | 0.069 | 0.065 | 0.167 | 41 % |
| twelve | 4 | 0 | $10^5$ | dense | 3136 | 34538 | 0.186 | 0.448 | 5.892 | 5.875 | 6.561 | 90 % |
| twelve | 4 | 1 | $10^3$ | dense | 438 | 1333 | 0.014 | 0.018 | 0.019 | 0.016 | 0.056 | 33 % |
| twelve | 4 | 1 | $10^5$ | dense | 2293 | 17348 | 0.056 | 0.230 | 2.270 | 2.258 | 2.601 | 87 % |
| twelve | 2 | 0 | $10^3$ | dense | 2530 | 9605 | 0.101 | 0.123 | 2.734 | 2.722 | 3.017 | 91 % |
| twelve | 2 | 0 | $10^5$ | sparse | 8940 | 151248 | 0.877 | 2.034 | 0.078 | 0.070 | 3.062 | 3 % |
| twelve | 2 | 1 | $10^3$ | dense | 1731 | 4367 | 0.034 | 0.059 | 1.017 | 1.008 | 1.165 | 87 % |
| twelve | 2 | 1 | $10^5$ | sparse | 6810 | 90590 | 0.232 | 1.213 | 0.047 | 0.040 | 1.538 | 3 % |

Once-per-job (cold, first record) costs, 2x4, from the same harness (spinnet and twelve agree to 5 %): `ks.model(4)` 2.95-3.03 s; `_H` (sector Hamiltonian) 0.02 s; exact reference (`ks._reference`) 0.16-0.27 s ($B=0$), 0.11-0.19 s ($B=1$); **coarse-state preparation** (`ks.coarse_states`, cached by `_states`) **2.98-3.16 s for $B=0$ (44 circuits) and 1.07-1.17 s for $B=1$ (16 circuits)**, so about 7.4 s of fixed cost per 2x4 job, about 6.1-6.8 s of it in the first record (`B=0`) and 1.2-1.3 s in the first $B=1$ record. The class-table builds of `twelve` (first use of each class) cost 0.02-0.41 s per record in the first records of a cell and are negligible afterwards.

Reading:
- Per record, the **solve dominates wherever the dense route is used and $\lvert B\rvert\gtrsim1000$** (87-99 % of the record; the eigensolve alone is 99.7 % of the solve). At the sparse route (all records with $\lvert B\rvert>4000$) the solve costs 0.04-0.08 s and the record is dominated by **decode** for `twelve` (2.0 s at 151 248 strings, 13 microseconds per distinct string; 1.2 s at 90 590) and by sampling for the large twelve record (0.88 s); for the unit codecs sampling and decode are 0.02-0.1 s.
- Sampling is negligible for the unit codecs (0.007-0.08 s per record of 44 or 16 circuits) and at most 0.9 s for twelve ($10^5$ shots, $B=0$, 151 k strings). Decode is negligible for the unit codecs (one label per string), and for twelve it is 0.04-0.45 s at the dense-route sizes.
- Sum over a whole 2x4 job: record time (about 99 % of a job's wall, 53.7-148.2 s) minus the 7.4 s of fixed cost is almost all `solve` of the 190 dense records with $\lvert B\rvert>1000$ (432 s of the 568 s record time of all 18 jobs, 76 %).

## 3. `solve` scaling: dense against sparse route

Harness `scaling.py` (random subsets of the sector, `solve(..., route="dense"|"sparse")`, caches warm, CPU 12) and `scaling_real.py` (real sampled subspaces of `run_cell(..., keep=True)`, seed 20261116, 5 shot values times 2 points times 2 sectors, spinnet 24 subspaces and twelve 12). The `route` argument forces a route; the production default (`DENSE_MAX = 4000`) was not touched. Raw: `item3_scaling.json`, tables `raw/scaling_table.txt`.

Random subsets of the $B=0$ sector at $g^2=4$ (RNG seed 20261116); $\lvert E_R^{\rm dense}-E_R^{\rm sparse}\rvert$ in the last column:

| $\lvert B\rvert$ | dense s | sparse s | dense / sparse | $\lvert\Delta E_R\rvert$ | $\lvert\Delta r_H\rvert$ | peak RSS (cumulative) GiB |
|---|---|---|---|---|---|---|
| 500 | 0.025 | 0.0053 | 4.7 | 1.6e-14 | 4.2e-15 | 0.14 |
| 1000 | 0.167 | 0.0076 | 22 | 4.0e-15 | 8.9e-16 | 0.15 |
| 2000 | 1.46 | 0.0134 | 109 | 8.9e-16 | 1.3e-15 | 0.24 |
| 3000 | 5.00 | 0.0236 | 212 | 8.0e-15 | 4.4e-16 | 0.39 |
| **4000 (the switch)** | **12.0** | 0.0334 | 359 | 1.8e-15 | 6.2e-15 | 0.60 |
| 5000 | 23.7 | 0.0421 | 563 | 8.0e-15 | 4.2e-15 | 0.87 |
| 6000 | 34.7 | 0.0505 | 687 | 8.9e-15 | 2.4e-15 | 1.20 |
| 8000 | 89.2 | 0.0450 | 1982 | 1.6e-14 | 4.0e-15 | 2.03 |
| 10000 | 170.6 | 0.122 | 1394 | 1.8e-14 | 4.4e-16 | 3.10 |
| 12843 (whole sector) | 351.8 | 0.157 | 2247 | 4.4e-15 | 3.1e-15 | 5.05 |

- Dense time $t_{\rm dense}\approx2.0\times10^{-10}\,\lvert B\rvert^{2.98}$ s (log-log fit, $\lvert B\rvert\ge1000$, 8 points; benchmark 003's proxy found $\lvert B\rvert^{3.40}$ over a narrower range); sparse time $\propto\lvert B\rvert^{1.2}$, at most 0.18 s at the full sector. The same holds at $g^2=2$, $B=0$ (dense 10.7 s at 4000, 36.2 s at 6000, sparse $\le0.04$ s) and for the $B=1$ sector at $g^2=4$ (10.8 s at 4000, 34.8 s at 6000, sparse $\le0.07$ s; at $\lvert B\rvert=500$ the sparse route correctly fell back to `dense-degenerate`, 0.083 s, two lowest Ritz values equal, $\Delta E_R=0$).
- Real sampled subspaces (36 subspaces; dense reference for $\lvert B\rvert=260$ to 5602, sparse alone up to 8927): $\lvert\Delta E_R\rvert\le4.0\times10^{-14}$ and $\lvert\Delta r_H\rvert\le2.2\times10^{-14}$ in every one; sparse $\le0.08$ s at every size, dense 0.006 s ($\lvert B\rvert=260$) to 29.4 s ($\lvert B\rvert=5602$, twelve, $g^2=2$, $B=0$). Sparse is the cheaper route at every size I measured, including $\lvert B\rvert=260$ (0.005 s against 0.006 s) and 500 (0.005 s against 0.025 s).
- **Is 4000 a reasonable switch?** For correctness and convention, yes: below it the route is the package's `numpy`-convention dense solve with its own degenerate-case handling; both routes agree to $4\times10^{-14}$ in $E_R$ and $r_H$ at every point where both were run (random subsets and real subspaces). For cost, it is conservative, not optimal: the dense route is 22 times slower at 1000, 360 times at 4000, and the 190 production records with $\lvert B\rvert>1000$ on the dense route account for 432 s of the 568 s of record time. If the switch were 1000, I estimate (not measured with `run_cell`) the sequential grid at about $574-432+190\times0.02\approx145$ s. The cost is already small (9.6 min), so this is advisory information for the planner and not a defect; I changed nothing. Dense memory at the switch is 0.6 GiB; at the largest block the degenerate fallback accepts (6000) 1.2 GiB; the whole-sector dense solve (not a production path) reached 5.05 GiB.
- **Why the projection was a factor 6 too high.** Benchmark 003's proxy used `skqd.skqd.ritz`, i.e. `numpy.linalg.eigh` of all eigenpairs (14 s at 2185, 51 s at 3245, 105 s extrapolated at 4000); the committed `solve` takes only the two lowest eigenpairs with LAPACK `evr` (`subset_by_index=[0, 1]`) and a real matrix when the block is real. A direct comparison on the same blocks (`eigh_vs_evr.py`, $g^2=4$, $B=0$, CPU 12, `item3_eigh_vs_evr.json`): full `eigh` against `evr` two lowest = 0.62 / 0.16 s at 1000, 5.65 / 1.23 s at 2000, 22.5 / 4.21 s at 3000, 53.5 / 9.58 s at 4000, ratios 4.0 / 4.6 / 5.3 / 5.6, $\lvert\Delta E_0\rvert\le6\times10^{-15}$. That is the guessed-and-confirmed cause of the mismatch: the projected 0.97 h became 0.16 h.

## 4. `scripts/m2_decoder.py --statistic nosector`

Command: `taskset -c 10 python peakrun.py python scripts/m2_decoder.py --statistic nosector --out <outside>`, 3 interleaved runs of HEAD and of tag `fenc-milestone-4`.

| code | runs (s) | median | peak RSS |
|---|---|---|---|
| HEAD `5f73aa79` | 9.6, 9.5, 9.3 | 9.5 s | 0.22 GiB |
| tag `fenc-milestone-4` | 9.9, 9.5, 9.2 | 9.5 s | 0.22 GiB |
| benchmark 003 (`nosector`, core 10) | 9.0 s (3 times) | 9.0 s | 0.22 GiB |

HEAD / tag = 1.00; HEAD / benchmark 003 = 1.06 (machine state; the A/B is clean). Physics output: 54 file comparisons (9 `*_nosector.json` files times 6 runs, ignoring `provenance` and every `wall_s*` key) against the committed `results/decoder/*_nosector.json`: 0 differ.

## 5. m5 acceptance suite, slow included, `-n 3`

Command: `taskset -c 9-14 python peakrun.py <worktree>/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 3 -q -rfE --durations=10 -m "slow or not slow" <worktree>/tests/acceptance/m5` (nothing else of mine running).

| suite | tests (slow) | result | wall (pytest), 3 runs | peak RSS (largest process) | plan 003 section 11 | ratio |
|---|---|---|---|---|---|---|
| m5 | 57 (6 slow) | 57 passed, no skipped / xfailed / deselected | 20.14, 20.22, 20.53 s (median 20.2 s) | 0.38 GiB | 34 s (`-n 2`), < 2 GB | 0.59 (different worker count: `-n 3`) |

Slowest 10 tests (call phase):

| s | test |
|---|---|
| 11.94 | `M5_R1_run_cell_spinnet_against_the_package_pipeline[4-4.0-0-300]` |
| 8.78 | `M5_T1_twelve_class_counts_are_the_label_draw[4-3000]` |
| 6.40 | `M5_R2_lsh_and_spinnet_give_the_same_subspace[4-0-300]` |
| 3.44 | `M5_R1_run_cell_spinnet_against_the_package_pipeline[4-2.0-2-1000]` |
| 3.37 | `M5_R3_twelve_is_coupled_to_the_unit_codecs_at_class_level[4-0-300]` |
| 2.38 | `M5_V2_solve_against_an_independent_diagonalisation[3]` |
| 1.18 | `M5_U1_unit_sampler_is_the_package_sampler[3-spinnet]` |
| 1.11 | `M5_V1_whole_sector_gives_the_exact_ground_energy[3]` |
| 1.02 | `M5_D2_twelve_detects_every_flip_without_sector_knowledge[3]` |
| 0.92 | `M5_D1_unit_codecs_without_sector_knowledge[3-spinnet]` |

The three slowest tests are 2x4 cold starts (`ks.model(4)` 3 s + `coarse_states` 3 s inside the test process).

## 6. Regression check against benchmark 003 and tag `fenc-milestone-4`

Code changed since the tag in shared code (`git diff --stat fenc-milestone-4 HEAD -- src`): `ks.py` (seeded ARPACK for sectors above `DENSE_MAX`, i.e. `ks.reference` at 2x4), `provenance.py`, `skqd_run.py` (M5), `terms/twelve.py` (2 lines: the archive circuit keeps the program's global phase). So `build_step` for the compressed twelve step and `ks.reference` at 2x4 are the touched shared paths.

**Interleaved A/B, `build_step` (`bench_build.py`, fresh process per measurement, CPU 10, 3 pairs head/tag per combination; $g^2=4$, angle $\theta=\Delta t$ of $B=0$):**

| enc, lattice, variant | HEAD median s (runs) | tag median s (runs) | HEAD / tag | gates HEAD / tag | `ks.model` s H/t | `ks.reference` s H/t |
|---|---|---|---|---|---|---|
| twelve 2x4 general | 0.243 (0.243, 0.242, 0.280) | 0.244 (0.244, 0.245, 0.237) | 1.00 | 4737 / 4737 | 3.14 / 3.03 | 0.289 / 0.250 |
| twelve 2x4 compressed | 0.351 (0.349, 0.351, 0.353) | 0.347 (0.347, 0.345, 0.362) | 1.01 | 4920 / 4920 | 3.07 / 3.04 | 0.296 / 0.256 |
| spinnet 2x4 general | 8.150 (8.150, 8.137, 8.406) | 8.460 (8.460, 8.390, 8.536) | 0.96 | 8196 / 8196 | 3.08 / 3.04 | 0.299 / 0.245 |
| spinnet 2x4 compressed | 8.323 (8.069, 8.461, 8.323) | 8.303 (8.346, 8.303, 8.214) | 1.00 | 8217 / 8217 | 3.05 / 3.04 | 0.283 / 0.239 |
| lsh 2x4 compressed | 8.547 (8.565, 8.547, 8.491) | 8.561 (8.561, 8.903, 8.351) | 1.00 | 8373 / 8373 | 3.06 / 3.02 | 0.285 / 0.255 |
| twelve 2x3 compressed | 0.299 | 0.293 | 1.02 | 3421 / 3421 | 0.44 / 0.44 | 0.186 / 0.184 |
| spinnet 2x3 compressed | 0.610 | 0.604 | 1.01 | 3267 / 3267 | 0.44 / 0.44 | 0.183 / 0.186 |
| spinnet 2x2 compressed | 0.358 | 0.362 | 0.99 | 583 / 583 | 0.05 / 0.05 | 0.001 / 0.001 |

`build_step` is not slower in any combination (ratios 0.96-1.02, within the spread of the runs). Gate counts are identical. The single difference: **`ks.reference` at 2x4 is +16 to +22 % (0.283-0.299 s against 0.239-0.256 s, medians of 3; once per sector and point)**, the intended effect of the audit-003 N3 change (two seeded `eigsh` calls at tol $10^{-12}$ instead of $10^{-10}$ / $10^{-8}$); in absolute terms +0.04 s per sector, nothing at 2x2 / 2x3. `ks.model(4)` +1 to +4 % (noise).

| overlapping item | benchmark 003 | this run | ratio | flag |
|---|---|---|---|---|
| `ks.model` 2x2 / 2x3 / 2x4 | 0.046 / 0.431 / 2.90 s | 0.05 / 0.44 / 3.05-3.14 s | 1.09 / 1.02 / 1.05-1.08 | none (A/B with the tag: +1 to +4 %) |
| `build_step` twelve 2x4 general / compressed | 0.227 / 0.320 s | 0.243 / 0.351 s | 1.07 / 1.10 | none (A/B 1.00 / 1.01: machine state) |
| `build_step` spinnet 2x4 general / compressed | 8.225 / 8.232 s | 8.150 / 8.323 s | 0.99 / 1.01 | none |
| `build_step` LSH 2x4 compressed | 8.125 s | 8.547 s | 1.05 | none |
| m3 acceptance suite, 125 tests, `-n 3`, slow incl. | 52.47 s, 1.17 GiB | 51.62 s, 1.17 GiB | 0.98 | none |
| m4 acceptance suite, 68 tests, `-n 3`, slow incl. | 36.13 s, 1.13 GiB | 38.15 s, 1.15 GiB | 1.06 | none |
| m1 + m2, non-slow, `-n 4` (69 tests) | 14.3 s median | 12.9 s median (13.13, 12.49, 12.88) | 0.90 | none |
| `m2_decoder.py --statistic nosector` | 9.0 s | 9.5 s (A/B with the tag 1.00) | 1.06 | none |
| unit tests (379), `-n 4` | 28.4 s (gate run, tester 035) | 32.2 s, 1.14 GiB | 1.13 | none (different load; not a benchmark-003 item) |

m3 slowest tests (same ten as in 003: `M3_S1_..._[4-ks2-1-lsh]` 9.66 s, `[4-ks2-1-spinnet]` 9.52 s, `M3_T1_..._[2x4-diag0-twelve]` 7.58 s ...); m4 slowest (12.50 s `M4_S1_..._[4-ks2-1-spinnet]`, 9.16 s `M4_C1_..._[2x4-plaq0-spinnet]`, 8.83 s, 8.56 s ...), all within 3 % of 003's list. Raw logs: `raw/suite_m3.log`, `suite_m4.log`, `suite_m5.log`. Nothing is slower by more than 20 % against 003 or the tag apart from the intended `ks.reference` change (+16 to +22 %, 0.04-0.05 s, one row marginally above 20 %) and the SMT/sibling-load effect on one parallel job (section 1).

## Comparison with plan 003 section 11 and benchmark 003 section 5

| item | plan / benchmark 003 | measured | ratio | flag |
|---|---|---|---|---|
| `m5` tests (57, 6 slow), `-n 2` | 34 s, < 2 GB | 20.2 s at `-n 3`, 0.38 GiB | 0.59 | none |
| SKQD record 2x2 / 2x3 | < 0.5 s, < 1 GB | 2x2 at most 0.017 s (0.09 s for the first, cold record); 2x3 at most 0.46 s excluding the first record of a job (0.83 s with it); RSS 0.10 GiB | 0.03 / 0.9-1.7 | **marginal**: the first (cold) record of a 2x3 job and the largest twelve 2x3 records exceed 0.5 s (0.79-0.83 s, the 2x3 `Model` and coarse states); no consequence |
| record 2x4, $g^2=4$, $B=0$, $10^4$ / $3\cdot10^4$ / $10^5$ shots, twelve | 7 / 34 / 58 s (plan); 6.7 / 17.1 / 49.2 s (003 proxy) | 0.93 / 2.29 / 6.49 s (mean of 5 seeds; dense, $\lvert B\rvert$ 1641 / 2304 / 3181) | 0.13 / 0.07 / 0.11 | none (faster) |
| same, unit codecs (spinnet / LSH) | 5-8 / 20 / 34 s (plan); 4.0 / 12.3 / 37.3 s (proxy) | 0.62 / 1.65 / 4.04 s and 0.57 / 1.46 / 3.76 s | 0.12 / 0.08 / 0.12 | none (faster) |
| record 2x4, $g^2=2$, $B=0$, $10^3$ shots (dense) | 21 s (twelve), 12 s (unit) (plan and proxy) | 2.79 s (twelve), 1.76 s / 1.82 s (spinnet / LSH) | 0.13 / 0.15 | none (faster) |
| record 2x4, $g^2=2$, larger shots, sparse route | "to be measured in step 5.5"; 003: sparse 0.0-3.3 s, dense up to 84.6 s | sparse 0.07-3.06 s per record (twelve $10^5$ shots 3.0 s: decode 2.0 s + sampling 0.9 s); dense at most 11.3 s | -- | information |
| full M5 grid, one core, 18 jobs | 2 h (plan); 0.97 h (003); longest job 13.0 min | 574 s = 0.16 h; longest job 148.6 s (twelve 2x4 $g^2=2$) | 0.08 (plan) / 0.16 (003); 0.19 | **plan-cost mismatch, favourable**; cause in section 3 |
| memory, largest job | < 4 GB (plan); < 2 GB per record | 0.68 GiB | 0.17 / 0.34 | none |
| 6-parallel schedule (production / re-run) | -- | makespan 211 s / about 230 s; 1.4-2.6 times slower per job than alone on a P-core (SMT) | -- | information |
| nothing needs the cluster, GPU or desktop; no job over 30 min | plan | longest job 148.6 s sequential, 228.6 s in parallel; longest single measurement of mine 351.8 s (dense whole-sector solve, not a production path) | -- | confirmed |
| physics output | -- | `results/skqd`: 0 field mismatches in 3240 re-run records (2 runs times 1620, every field except `wall_s`); `results/decoder` nosector: 0 of 54 comparisons; dense and sparse $E_R$, $r_H$ agree to $4\times10^{-14}$ | -- | unchanged |

## Notes and caveats

- Item-1 sequential times are for one thread on a free P-core (CPU 10, sibling 11 idle), concurrent with my own harness on CPU 12 (items 2-3); the coordinator's 6-parallel production numbers and my 6-parallel re-run are for SMT-sharing logical CPUs and are 1.4-2.6 times slower per job. The two sets answer different questions: "total CPU work" (574 s) and "wall time of the coordinator's schedule" (211-230 s).
- The 6-parallel re-run was affected by the coordinator's builder on CPUs 15-17 (mean 1.13 busy, max 3.0); CPU 14 is the sibling of CPU 15. This probably explains the +50 % of LSH 2x4 $g^2=4$ (115.7 s against 77 s in production), not a code effect (the same job takes 50.3 s alone, and the record-level output is identical).
- Item 3 random subsets are not representative SKQD subspaces (they are poorly connected); the real-subspace runs (36 blocks) are the check that the sparse route reproduces the dense one on the blocks `run_cell` actually produces. The dense whole-sector solve (351.8 s, 5.05 GiB) is outside the production path (`DENSE_MAX = 4000`, degenerate fallback at most 6000).
- Item 6 compares only code that is shared with M3-M5; `build_step` is not used by `ks.coarse_states` or by M5.
- `makespan_s` of the parallel driver is not recorded because `bc` is missing; it is taken as the longest chain sum (229.6 s) and the launch / last-write times of the logs (10:49:06 to 10:52:56).
- My harness for item 2 monkey-patches `skqd_run._class_table`, `_H`, `_lowest_two`, `_lowest_two_sparse`, `ks._reference` and `skqd.skqd.support_metrics` with timing wrappers in its own process only; `run_cell` called in the same process returned the same $E_R$ and `indices_sha256` as the unwrapped sequence, and the unwrapped sequential run (item 1) reproduces the committed records.

## Verdict

PASS. The M5 grid runs in 9.6 min on one thread (0.16 of the 0.97 h projected in benchmark 003, 0.08 of the plan's 2 h), the longest job is 148.6 s sequential (228.6 s in the SMT-shared 6-parallel schedule), peak memory 0.68 GiB, every record is bit-identical to the committed `results/skqd`, the m5 suite takes 20 s, and no slowdown above 20 % appears against benchmark 003 or tag `fenc-milestone-4` (the only measured difference in shared code is `ks.reference` at 2x4, +16 to +22 % = +0.04-0.05 s once per sector, the intended seeded-ARPACK change from audit note N3; one row, spinnet general, is 1.22 and so marginally over the 20 % line, flagged here, no action). Plan-cost mismatch: the plan and projection overestimate by a factor 6-12, measured cause the two-lowest-eigenpair `evr` solve (4.0-5.6 times faster than the full `eigh` the proxy used); the plan's section 11 times for the M5 grid and for the 2x4 records can be lowered. Advisory (no action taken): the dense/sparse switch `DENSE_MAX = 4000` is safe but conservative, both routes agree to $4\times10^{-14}$ and the sparse route is 20-360 times cheaper for $\lvert B\rvert\ge1000$.

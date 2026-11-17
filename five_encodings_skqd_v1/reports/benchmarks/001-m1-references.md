# Benchmark report 001 -- M1 references (`fenc.ks`, `scripts/m1_references.py`, m1 acceptance suite)

- Date: 2026-11-16 (runs finished 2026-11-17T04:56Z)
- Git commit (HEAD): 8645db6b (the working tree also holds uncommitted builder edits in `src/fenc/codecs/twelve.py`, `decoder_stats.py`, two unit-test files; none is imported by M1)
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md`, section 11 (expected cost)
- Mode: benchmark (gate: tester full PASS, audit PASS WITH NOTES, notes fixed)
- Related: `reports/tests/002-m1-gate-full.md`, `reports/audits/001-m1-gate.md`, `reports/tests/005-m1-step-1-5-audit-notes.md`. No earlier benchmark report exists, so this one is the baseline (no slowdown comparison possible).
- Raw numbers: `scratch/tester/bench_m1_001.json` (aggregate), per-run JSON/logs and scripts in `scratch/tester/bench/` (`bench_one.py`, `measure.py`, `run_m1_refs.py`, `aggregate.py`).

## Machine and settings

| item | value |
|---|---|
| host / CPU | omnicommander, 12th Gen Intel Core i7-12700KF; run pinned `taskset -c 9-17` (9 logical cores), 1 thread per BLAS/OpenMP library (`OMP/OPENBLAS/MKL_NUM_THREADS=1`) |
| GPU | none used (exact numpy/scipy path, CPU only) |
| software | Python 3.12.16, numpy 2.5.4, scipy 1.18.1, qiskit 2.5.2 (not used by M1), pytest 9.2.0; conda env `coding` |
| process wrapper | `vendor/.../tools/run-capped` (shared `su2qc.slice`, 24 GB) and `tools/pytest-safe` |
| neighbour load | the other Claude session ran on cores 0-8 meanwhile; load average 3.1-7.9 during the runs (shared memory bus and cache, so timings carry a few-percent to ~20% scatter, see 2x4 step below) |
| seed | none needed: no stochastic step. The ARPACK start vector in `skqd.exact.sector_reference` is unseeded (scipy default), only for sector dimension $>4000$ (all four 2x4 cells) |
| memory | peak RSS from `resource.getrusage(RUSAGE_SELF).ru_maxrss` inside the worker and, for the pytest runs, a 0.1 s psutil poll of the whole process tree (sum and largest single process) |
| repeats | 3 fresh processes for items 1-4 (median reported, all three in the JSON); item 5 slow F1 once, non-slow suite 3 times |

Problem sizes: Hilbert-space (gauge-invariant, all charge sectors) dimension 82 / 1727 / 37165 for 2x2 / 2x3 / 2x4, $j_{\max}=\tfrac12$; sector dimensions 38/20, 677/426, 12843/8934 for $2B=0/2$.

## Results

All times are medians of 3 fresh processes. "Model" = `ks.model(Lx)` = `skqd.exact.Model(Lx)` (lattice, basis, term matrices), timed inside the process, import excluded (import of `fenc` = 0.14 s, constant).

### 1. Model construction (plan section 11: 0.05 s / 0.4 s / 3 s, 0.1 GB)

| lattice | expected | got (median; 3 runs) | peak RSS | verdict |
|---|---|---|---|---|
| 2x2 | 0.05 s | 0.047 s (0.047, 0.047, 0.047) | 63 MiB | within plan |
| 2x3 | 0.4 s | 0.444 s (0.420, 0.444, 0.449) | 66 MiB | +11 % over the rounded plan figure, within the rounding |
| 2x4 | 3 s | 3.03 s (2.97, 3.03, 3.07) | 100 MiB | within plan |

### 2. `ks.reference` per cell (cold process; the first call also assembles $H(g^2,m)$; reference time excludes the model)

Path rule (`skqd.exact.DENSE_MAX = 4000`): sector dimension $\le 4000$ dense `numpy.linalg.eigh`; above, ARPACK `eigsh` (6 lowest + 1 largest eigenvalue).

| cell | sector dim | path | median time |
|---|---|---|---|
| 2x2 $g^2=4$, $2B=0$ | 38 | dense | 0.7 ms |
| 2x2 $g^2=4$, $2B=2$ | 20 | dense | 0.4 ms |
| 2x2 $g^2=2$, $2B=0$ | 38 | dense | 0.4 ms |
| 2x2 $g^2=2$, $2B=2$ | 20 | dense | 0.3 ms |
| 2x3 $g^2=4$, $2B=0$ | 677 | dense | 0.194 s |
| 2x3 $g^2=4$, $2B=2$ | 426 | dense | 0.052 s |
| 2x3 $g^2=2$, $2B=0$ | 677 | dense | 0.192 s |
| 2x3 $g^2=2$, $2B=2$ | 426 | dense | 0.051 s |
| 2x4 $g^2=4$, $2B=0$ | 12843 | ARPACK | 0.215 s (0.187-0.221) |
| 2x4 $g^2=4$, $2B=2$ | 8934 | ARPACK | 0.148 s |
| 2x4 $g^2=2$, $2B=0$ | 12843 | ARPACK | 0.141 s |
| 2x4 $g^2=2$, $2B=2$ | 8934 | ARPACK | 0.101 s |

Sums over the four cells of a lattice: 2x2 0.002 s, 2x3 0.49 s, 2x4 0.61 s; process peak RSS 65 / 103 / 130 MiB. (The plan has no per-cell figure; the whole M1 reference table costs less than the 2x4 model construction.) Note that the dense 2x3 path is slower than the ARPACK 2x4 path per cell although the matrix is 19 times smaller: the dense `eigh` of a $677\times677$ matrix costs 0.19 s in one thread, ARPACK on a sparse $12843$-dimensional matrix 0.14-0.22 s.

### 3. One coarse step, $g^2=4$, $2B=0$ ($\theta=\mathrm{dt}=\pi/W$ of the cell, start state a reference basis vector; `ks.step`, 5 warm calls, median) and `ks.coarse_states` ($k_{\max}=4$, all reference strings, 4 steps each, cold)

| lattice | term groups | reference strings | `ks.step` median (3 runs) | `ks.coarse_states` (states) | peak RSS |
|---|---|---|---|---|---|
| 2x2 | 6 | 5 | 1.7 ms | 0.037 s (20) | 65 MiB |
| 2x3 | 10 | 8 | 4.7 ms (4.5-4.8) | 0.162 s (32) | 96 MiB |
| 2x4 | 14 | 11 | 57.8 ms (55.7-58.3) | 2.84 s (44; 2.71-2.91) | 148 MiB |

Group-matrix build (`ks._groups`, `term_groups`) is $\le 2$ ms at every size. Cost scaling $2\mathrm{x}3 \to 2\mathrm{x}4$ of one step is 12x for a 21.5x larger Hilbert space (sparse products on the full space, in line with the number of nonzeros). Plan section 11 has no figure for this item (it lists the M5 SKQD grid only).

### 4. `scripts/m1_references.py` end to end (output redirected to `scratch/tester/bench/m1refs_out_N.json`; `results/` untouched)

| quantity | value |
|---|---|
| wall time (3 runs) | 4.59 s, 4.66 s, 4.94 s; median 4.66 s (in-script `wall_s_total` 4.37-4.72 s; the committed file records 4.99 s) |
| CPU time (user) | 4.48-4.84 s (single thread) |
| peak RSS | 134 MiB |
| status written | PASS in all three runs |
| physics output vs committed `results/models/ks_references.json` (12 cells x 6 energies, $E_{\max}$, $W$, dt) | max $|\Delta| = 1.6\cdot10^{-13}$, $1.2\cdot10^{-13}$, $1.2\cdot10^{-13}$ (2x2, 2x3 identical; the difference is the unseeded ARPACK start on 2x4), tolerance $10^{-12}$: PASS |
| max $|\Delta E|$ vs stored `data/references.json` (8 cells), run 1 | $4.7\cdot10^{-14}$ (T1 tolerance $10^{-10}$) |

### 5. Test suites (`-n 4` non-slow; slow F1 once with `-n 1`)

| run | expected (plan 11) | got | peak memory | verdict |
|---|---|---|---|---|
| `tests/acceptance/m1/test_ks_reference.py -m "not slow" -n 4` (18 tests) | plan row is "M1 + M2 non-slow, 17.6 s" (M2 tests not run here, so not directly comparable; reports/tests/002 had 14.3 s for the same 18 tests) | 12.05 s, 12.73 s, 13.53 s; median 12.73 s; 18 passed all three times; CPU 30-32 s user over 5 processes | tree sum 753 MiB (5 processes), largest process 230 MiB; plan bound $<2$ GB per worker | PASS |
| `test_M1_F1_full_space_route_at_2x2` (slow, `-n 1`, one run) | 406 s, $<4$ GB | 177.3 s wall (pytest: 177.01 s, call 176.71 s); 175.4 s CPU user; 1 passed | peak 1926 MiB tree (pytest parent + worker), 1873 MiB largest process; `ru_maxrss` of children 1873 MiB | PASS; 2.3x faster than the plan figure, 1.4x faster than the 246 s of reports/tests/002 |

F1 is the most expensive item of M1: 177 s against about 13 s for the non-slow suite and 5 s for the reference script, i.e. about 90 % of the compute of one pass through this list; it builds the 160000-dimensional full space and the dressed-site route (`full_space_check`).

## Comparison with plan section 11

| plan item | plan | measured | ratio | flag |
|---|---|---|---|---|
| `Model` 2x2 | 0.05 s | 0.047 s | 0.94 | none |
| `Model` 2x3 | 0.4 s | 0.444 s | 1.11 | none (rounding of plan figure) |
| `Model` 2x4 | 3 s | 3.03 s | 1.01 | none |
| `Model` memory | 0.1 GB | 63-100 MiB process RSS | $\le 1$ | none |
| M1 non-slow tests | (17.6 s incl. M2) | 12.7 s for the M1 18 only | n/a | none |
| F1 slow | 406 s, $<4$ GB | 177 s, 1.9 GB | 0.44 | faster than planned, no flag |
| nothing in M1 needs a GPU, cluster or the desktop | -- | confirmed: longest single item 177 s on 1 core | -- | none |

No previous benchmark file exists, so no 10 % slowdown test against an earlier run could be made; this report is the reference for later benchmarks. Physics output unchanged against the committed `results/models/ks_references.json` ($\le 1.6\cdot10^{-13}$, below the $10^{-12}$ reproducibility tolerance), against `data/references.json` ($4.7\cdot10^{-14}$).

## Notes and caveats

- Items 1-4 are sub-second to few-second runs on a machine whose neighbour cores (0-8) were busy; scatter between repeats is 1-4 % except the 2x4 `step` process (wall 7.96 s, 6.42 s, 6.56 s; the first repeat's model construction took 4.2 s instead of 2.9 s, one noisy run). Medians are quoted.
- Process wall time (`proc_wall_median_s` in the JSON) includes Python start, numpy/scipy/skqd import (about 0.15-0.25 s) and the run-capped scope start; the table values use in-process timers.
- The `fenc.ks` caches (`lru_cache` on `model`, `_reference`, `_groups`) make a second call in the same process free; every number above is a cold first call in a fresh process.
- The non-slow M2 tests, the M2/M3 slow rows of plan section 11 and everything after M1 were not benchmarked (milestone M1 only; builder edits to `twelve.py` were in progress).
- Guess (not tested): the 2x3 dense-path references being as slow as the 2x4 ARPACK ones suggests `DENSE_MAX = 4000` could be lowered for speed; irrelevant at this cost level and not changed (read-only package).

## Verdict

PASS: all measured costs are within or below plan section 11; no slowdown baseline exists; physics output unchanged.

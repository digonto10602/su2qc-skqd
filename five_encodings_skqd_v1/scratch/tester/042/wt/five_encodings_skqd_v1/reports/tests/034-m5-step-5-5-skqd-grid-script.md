# Tester report 034 — M5 step 5.5: `scripts/m5_skqd.py`, the 1620-record SKQD grid, summary

- Date: 2026-11-17
- Commit: `251b7ecc` + **working tree with uncommitted step-5.5 changes** (`scripts/m5_skqd.py`, `tests/unit/test_m5_skqd_script.py`, `src/fenc/skqd_run.py` N3 guard, `docs/METHODS.md` §11, `tests/unit/test_skqd_solve.py`)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (locked at `fenc-acceptance-v2`), step 5.5 (§5 M5 row 5.5, §2, §4.2, §11; `reports/research/002` §b.3)
- Mode: `step`
- Related: `reports/tests/033-m5-step-5-4-run-cell-sparse.md` (previous step; its N1/N2/N3 are re-checked in §6), builder notes `scratch/builder5/step-5.5-notes.md`
- Raw numbers and scripts: `scratch/tester/034/` (nothing under `results/`, by instruction)

## Verdict: PASS (with one non-blocking reproducibility finding, N1 below)

All checks of the task pass: the whole grid (1620 records) reproduces bit-for-bit between the builder's run and mine, every machine check of the summary is true (provenance excepted, as allowed), the numbers of plan §2 and R002 §b.3 are reproduced (unit codecs exactly, `twelve` within the seed range), and 379 + 57 + 26 + 80 + 53 regression tests pass.
One finding the builder and coordinator should know about (N1): the *bit-level* result of the `twelve` sampler depends on how floating-point rounding noise in $|A(s)|^2$ is summed, because numpy's multinomial consumes a random number for a probability of $10^{-33}$ but not for exactly $0$. The statistics are not affected; cross-machine bit reproducibility of `twelve` is. It does not fail any plan criterion (§2/§5 say "within the seed range" for `twelve`).

Glossary. *Record*: one `run_cell` result for (encoding, lattice, $g^2$, sector, shots per circuit, seed). *Job*: all 90 records (2 sectors × 9 shot values × 5 seeds) of one (encoding, lattice, $g^2$). *Cell*: (encoding, lattice, $g^2$, sector). *`sha`*: the sha256 of the sampled subspace's sorted indices (two runs have the same subspace iff the sha agree). *Error*: $E_R-E_0$ of the Ritz value over the exact ground energy.

## 1. Commands

All with `taskset` (cores 9–17 only), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, `PATH=~/miniforge3/envs/coding/bin:$PATH`.

```
P=five_encodings_skqd_v1
git diff --name-only fenc-acceptance-v2 -- $P/tests/acceptance $P/pytest.ini      # empty (before and after the run)
git ls-files --others --exclude-standard -- $P/tests/acceptance                   # empty
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)             # rc 0, no output (before and after)
graphify update . ; graphify affected "_lowest_two_sparse"                         # solve(), run_cell() -> covered by m5 + unit tests below
scratch/tester/034/run_grid.sh        # 18 jobs, xargs -P 6, each: taskset -c 9-14 python scripts/m5_skqd.py --enc E --lattice L --g2 G --out scratch/tester/034/out
                                      # then: python scripts/m5_skqd.py --what summary --out scratch/tester/034/out
python scratch/tester/034/compare_proto.py ; spot.py ; spot_many.py ; noise.py ; clip_check.py ; big_solve.py ; overlay_check.py
python scripts/m5_skqd.py ... --out scratch/tester/034/{parts,limit2,fail}     # script behaviour, §5
pytest-safe -n 3 $PWD/tests/acceptance/m5 -q                       # 57 passed in 25.7 s   (cores 9-11)
pytest-safe -n 3 $PWD/tests/unit -q                                # 379 passed in 45.1 s  (cores 12-14)
pytest-safe -n 3 $PWD/tests/acceptance/{m1,m3,m4} -q -m "not slow" # 26 / 80 / 53 passed, 18-33 s each
pytest-safe -n 3 tests/unit/test_m5_skqd_script.py tests/unit/test_skqd_solve.py   # 25 passed in 18.9 s (before the grid, cores 15-17)
```
`~/.claude/bin/acceptance-check` was not run (does not fit this subfolder; plan 002 §9 pair of git commands used instead, as in report 033).

## 2. Result table

| # | check | expected | got | tolerance | verdict |
|---|---|---|---|---|---|
| 1a | lock: `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini` | empty | empty | exact | PASS |
| 1b | `git ls-files --others` in `tests/acceptance` | empty | empty | exact | PASS |
| 1c | vendor `sha256sum -c SHA256SUMS --quiet` | rc 0 | rc 0 (also after the run: `git status` shows no `vendor/` change) | exact | PASS |
| 2a | grid run: jobs finished, status | 18 × DONE | 18 × DONE, 0 failures, 0 not run, all exit codes 0 | exact | PASS |
| 2b | records present | 1620 | 1620 (18 files × 90), 0 missing, 0 unexpected, 0 duplicates | exact | PASS |
| 2c | records identical to the builder's trial (all fields except `wall_s`, floats compared with `==`) | identical | 1620 / 1620 identical; summary `cells` identical apart from `wall_s_mean` | bit-exact | PASS |
| 2d | every record `variational_ok` | all | 1620 / 1620 | exact | PASS |
| 2e | rejected shots, `accepted == shots_total` | 0 | 0 in all records | exact | PASS |
| 2f | `spinnet` = `lsh` `indices_sha256`, record by record | equal | 540 / 540 pairs equal | exact | PASS |
| 2g | 2×2: `twelve` = `spinnet` = `lsh` | equal | 180 / 180 triples equal | exact | PASS |
| 2h | summary `provenance_clean` | false (allowed: out dir inside dirty tree) | false (every file `git_dirty_study` true, commit `251b7ecc`); `single_git_commit` true; threads recorded (1/1/1, openblas 1) in every file; summary status `FAIL` for this reason only | — | PASS (as allowed) |
| 2i | dense-degenerate fallback used | not needed | 0 records with `route = dense-degenerate`; 1540 dense, 80 sparse (all 2×4 $g^2=2$, $\vert B\vert>4000$, largest $\vert B\vert$ = 8940) | — | info |
| 3a | numbers of R002 §b.3 / plan §2, unit codecs, per record | exact | prototype JSONs `scratch/planner/proto_m5_grid_2x*.json`: 1066 records of `spinnet`/`lsh` (and `twelve` at 2×2, 2×3): `sha12` equal, `size` equal in **all 70 per (enc, lattice, $g^2$)**; $\max\lvert\Delta\text{error}\rvert$ = 1.7e-14 | $10^{-10}$ | PASS |
| 3b | same for `twelve` 2×2, 2×3 | exact | sha equal in 280/280 (70 per lattice/$g^2$), max $\lvert\Delta\text{error}\rvert$ = 1.4e-14 | — | PASS |
| 3c | `twelve` 2×4 $g^2=4$ vs prototype | within seed range | sha equal 40/78; sizes differ by $\le$ 16 of 3200; per-cell means inside the seed range (table §3). Cause: the prototype JSONs were written before the N3 fix of $\Delta t$ (fixed ARPACK start vector); see N1. Re-running the planner's own overlay code today reproduces production's sha exactly. | seed range | PASS |
| 3d | wall time per job ≪ 30 min | < 1800 s | longest 228.7 s (`twelve` 2×4 $g^2=2$), longest record 27.7 s; whole grid 229 s with 6 parallel streams | 1800 s | PASS |
| 4a | independent pipeline, `lsh` 2×4 $g^2=4$, $2B=2$, 100 shots, seed 20261119 (dense, $\vert B\vert=145$) | match | sha equal; $\Delta E_R=2.7\cdot10^{-15}$, $\Delta r_H/r_H=1.0\cdot10^{-15}$ | $10^{-10}$ | PASS |
| 4b | independent pipeline, `spinnet` 2×3 $g^2=4$, $2B=0$, 10 shots, seed 20261116 ($\vert B\vert=58$) | match | sha equal; $\Delta E_R=2.7\cdot10^{-15}$, $\Delta r_H/r_H=2.4\cdot10^{-16}$ | $10^{-10}$ | PASS |
| 4c | independent pipeline, `twelve` 2×4 $g^2=2$, $2B=0$, 30000 shots, seed 20261119 ($\vert B\vert=7188$, sparse) | match | **not bit-equal**: own subspace 7172 vs 7188, $\Delta E_R=-4.4\cdot10^{-6}$. With rounding-noise probabilities clipped to 0 in both pipelines: sha equal, 7228 = 7228, $\Delta E_R=-3.6\cdot10^{-15}$ (8/8 records agree, §4). Production's 7188-state subspace solved by an independent dense `eigh`: $\Delta E_R=-7.1\cdot10^{-15}$, $r_H$ relative $1.1\cdot10^{-15}$. | sha, $10^{-10}$ | PASS with N1 (cause identified and confirmed) |
| 4d | summary aggregation by hand (mean/min/max of error, size, recall at all 9 shot values; first grid value $\le10^{-2}$, $\le10^{-3}$) in 4 cells | equal | 0 mismatching triples in 4 cells (`spinnet` 2×3 $g^2=4$ B0: first 100 / 1000; `twelve` 2×4 $g^2=2$ B0: 10000 / 100000; `lsh` 2×4 $g^2=2$ B1: 30000 / none; `twelve` 2×2 $g^2=2$ B1: 30 / 30) | mean $\le10^{-15}$, min/max exact | PASS |
| 5a | parts merge: `--sector 0`, `--sector 1 --shots 10 30 100`, two `--seeds` halves of the other shots, plus a duplicate part | 90 records, duplicate consistent | 5 files, 90 records, 1 duplicate (consistent), merged records identical to the whole-job run (`wall_s` ignored), per-cell stats and first-grid values equal to the whole-job summary | exact | PASS |
| 5b | `--time-limit-s 1` on `twelve` 2×3 $g^2=2$ B0 3 shot values | rest listed with reason | status INCOMPLETE, exit 1, 1 record + 14 `not_run` = 15 expected, reason "time limit 1.0 s of the run reached after 1.0 s"; the summary lists the 14 with `not_run:` reasons | — | PASS |
| 5c | injected failure (`run_cell` raises on one record, via monkeypatch in my script) | `failures`, exit 1 | 89 records + 1 failure with exception text and traceback, status FAIL, exit 1; summary shows `failures: RuntimeError: …` as the reason, `no_failed_or_partial_files` false | — | PASS |
| 5d | nothing written outside `--out` | none | `find -newer marker` over the repo (excluding `.git`, my scratch folder, `graphify-out`): empty; unit test `test_nothing_written_outside_out` passes | — | PASS |
| 5e | provenance captured once per run | 1 | `provenance()` called once per job run and once per summary; the file carries the same block at every rewrite | — | PASS |
| 5f | no hard-coded expected numbers | none | the only numeric literals in `scripts/m5_skqd.py` are the plan's levels $10^{-2}$, $10^{-3}$; 1620 appears only in a docstring (the count is computed from `fenc.params`) | — | PASS |
| 6a | METHODS §11: $\alpha\ge E_1$ by interlacing; Kato–Temple needs $\alpha\le E_1$, so the interval is not rigorous | correct direction | text says exactly this; code `kato_temple` uses the second Ritz value, `kato_temple_exact_E1` uses $E_1$ | — | PASS |
| 6b | METHODS: ARPACK `tol=1e-12`, `ncv=min(\vert B\vert,40)`, gap absolute for $\lvert w_0\rvert<1$ | equal to code | code: `SPARSE_TOL=1e-12`, `ncv=min(n,40)`, `w[1]-w[0] <= 1e-8*max(1,abs(w[0]))` — agree | — | PASS |
| 6c | N3 guard `DEGENERATE_DENSE_MAX = 6000` | raises above, allows at/below, unit-tested | `ValueError` at $n=6001$ (message names the ceiling and the cost), dense fallback allowed at $n=5000$; the two new unit tests pass; no grid record needed the fallback | — | PASS |
| 7a | `tests/acceptance/m5` (57, slow included) | all pass | 57 passed, 25.7 s | — | PASS |
| 7b | `tests/unit` | all pass | 379 passed, 45.1 s (report 033: 369) | — | PASS |
| 7c | `m1`, `m3`, `m4` not slow | all pass | 26 / 80 / 53 passed | — | PASS |
| — | PENDING (acceptance tests of later steps raising `NotImplementedError`) | — | none in `m1`–`m5`; `m7` not run (outside this step) | — | — |

## 3. Reproduction of plan §2 and R002 §b.3 (every number quoted vs the grid)

Grid values are means over the 5 seeds 20261116–20261120 (the same seeds as the prototype) with [min, max]; unit codecs: `spinnet` and `lsh` have identical subspaces (rows below show `spinnet`; `lsh` has the same size/recall and an error equal to the rounding level).
"quoted" = the number in R002 §b.3 (and §2 for the 2×3/2×4 $10^4$ rows). "—" = R002 gives no value.

| cell, shots/circuit | `twelve` quoted: error [min,max] / $\vert B\vert$ | `twelve` grid | unit quoted | unit grid (`spinnet` = `lsh`) | recall quoted / grid |
|---|---|---|---|---|---|
| 2×2 $g^2=4$ B0, 10 | 7.1e-3 / 27 | 7.13e-3 [3.0e-3, 1.1e-2] / 27 | identical | identical (7.13e-3 / 27) | 0.963 / 0.963 |
| 2×2 B0, 100 | 2.3e-4 [0, 5.3e-4] / 37 | 2.29e-4 [−4e-15, 5.3e-4] / 37 | identical | identical | 1.000 / 1.000 |
| 2×2 B0, 300 | 0 / 38 | −4e-15 / 38 | identical | identical | 1.000 / 1.000 |
| 2×3 B0, 100 | 4.06e-3 [3.6, 4.8] / 155 | 4.06e-3 [3.6e-3, 4.8e-3] / 155 | 4.25e-3 [3.9, 4.7] / 146 | 4.25e-3 [3.9e-3, 4.7e-3] / 146 | 0.956 / 0.956 |
| 2×3 B0, $10^3$ | 3.22e-4 / 311 | 3.22e-4 / 311 | 3.75e-4 / 290 | 3.75e-4 / 290 | 1.000 / 1.000 |
| 2×3 B0, $10^4$ (§2: 4.9e-5 / 5.2e-5) | 4.89e-5 [2.9, 6.6] / 494 | 4.89e-5 [2.9e-5, 6.6e-5] / 494 | 5.16e-5 [3.2, 6.7] / 464 | 5.16e-5 [3.2e-5, 6.7e-5] / 464 | 1.000 / 1.000 |
| 2×3 B1, $10^3$ | 1.86e-3 / 212 | 1.86e-3 / 212 | 2.04e-3 / 195 | 2.04e-3 / 195 | 0.973 / 0.973 |
| 2×3 B1, $10^4$ | 3.08e-4 [2.1, 5.8] / 334 | 3.08e-4 [2.1e-4, 5.8e-4] / 334 | 3.20e-4 [2.1, 5.9] / 314 | 3.20e-4 [2.1e-4, 5.9e-4] / 314 | 0.998 / 0.998 |
| 2×4 B0, $10^3$ | 4.71e-3 / 724 | 4.71e-3 / 724 | 4.82e-3 / 669 | 4.82e-3 / 669 | 0.961 / 0.961 |
| 2×4 B0, $10^4$ (§2: 6.7e-4 / 7.1e-4) | 6.72e-4 [6.6, 6.9] / 1642 | 6.72e-4 [6.6e-4, 6.9e-4] / 1641 | 7.07e-4 [6.9, 7.4] / 1476 | 7.07e-4 [6.9e-4, 7.4e-4] / 1476 | 0.997 / 0.997 |
| 2×4 B0, $3\cdot10^4$ (2 seeds in R002) | 3.08e-4 / 2294 | first 2 seeds: 3.075e-4 / 2294 (5 seeds: 3.05e-4 / 2304) | 3.29e-4 / 2032 | first 2 seeds: 3.290e-4 / 2032 | 0.997 / 0.997 |
| 2×4 B0, $10^5$ (2 seeds) | 1.09e-4 / 3176 | first 2 seeds: 1.094e-4 / 3184 (5 seeds: 1.15e-4 / 3181) | 1.19e-4 / 2812 | first 2 seeds: 1.187e-4 / 2812 | 0.998 / 0.999 (5 seeds) |
| 2×4 B1, $10^4$ | 4.63e-3 [4.3, 5.1] / 1124 | 4.63e-3 [4.3e-3, 5.1e-3] / 1124 | 4.77e-3 [4.4, 5.2] / 1024 | 4.77e-3 [4.4e-3, 5.2e-3] / 1024 | 0.969 / 0.969 |
| 2×4 B1, $10^5$ (2 seeds) | 8.67e-4 / 2298 | first 2 seeds: 8.68e-4 / 2299 (5 seeds: 8.32e-4 / 2310) | 9.56e-4 / 2042 | first 2 seeds: 9.557e-4 / 2042 | 0.997 / 0.997 |

R002 prose at $g^2=2$, $m=0.375$: 2×3 B0 at $10^4$ shots "2e-5, subspace 662–668 of 677": grid `spinnet` 2.30e-5 (max 4.5e-5), sizes 660–665; `twelve` 2.13e-5, sizes 667–671. 2×4 B0 at 300 shots "6.3e-2": grid `twelve` 6.26e-2 [5.9e-2, 6.7e-2], `spinnet` 6.53e-2; at 1000 shots "2.5e-2": `twelve` 2.48e-2, `spinnet` 2.66e-2. The quoted subspace ranges (1230–1452; 2128–2518) came from the stopped prototype run with fewer seeds; with 5 seeds the sizes are 1210–1274 (unit) and 1418–1509 (`twelve`) at 300 shots, 2096–2157 and 2464–2567 at 1000: consistent in size and error, the ranges are just wider.
Whole-grid statement: unit codecs reproduce all 1066 prototype records (those with prototype values) exactly (sha, size) and the prototype error to $\le1.7\cdot10^{-14}$; the claim "at 2×2 the three encodings are identical" holds in all 180 (2 points × 90) triples of this grid.

## 4. Finding N1 — the `twelve` string sampler is bit-sensitive to rounding noise (non-blocking, statistically harmless)

Observation. My independent pipeline (own class grouping, own amplitude sums with Python dictionaries, own multinomial loop, own solve) agrees with production bit-for-bit for the unit codecs (4a, 4b; plus all 78 unit-codec 2×4 prototype records) but only on 6 of 12 randomly chosen `twelve` records (2×3: 3 of 6 `sha` equal; 2×4: 3 of 6) and not on the large one (4c). Likewise the prototype JSONs (written before the N3 fix of $\Delta t$ in `fenc.ks`) differ from the production grid on 38 of 78 `twelve` 2×4 $g^2=4$ records, with the difference growing with the shot count. 2×2 and 2×3 `twelve` prototype records, where the same $\Delta t$ code path is deterministic, all agree.

Cause (confirmed by experiment, not a guess).
1. For a class with several labels the string weights $\lvert A(s)\rvert^2=\lvert\sum_b\psi_b\langle s|{\rm enc}(b)\rangle\rvert^2$ contain exact interference zeros. Rounded, they are either exactly $0$ or noise of order $10^{-33}$. In 2×3 (`noise.py`): 40 896 strings in the 217 multi-label classes, 24 800 exactly 0, **1776 noise values $0<\lvert A\rvert^2<10^{-28}$**, and 16 strings where the exact-zero status differs between the BLAS product `T @ psi` (production) and a Python sum (mine).
2. numpy's `Generator.multinomial` consumes no random number for $p=0$ but one uniform for $p=10^{-33}$: after `rng.multinomial(1000,[.3,0,.7])` and `rng.multinomial(1000,[.3,1e-33,.7-1e-33])` the next `rng.random()` is 0.1442 vs 0.9486 (numpy 2.5.4).
3. So one flipped rounding bit changes the generator position and every later draw of the circuit. Hypothesis test, no source edited: the same sampler with $\lvert A\rvert^2<10^{-24}\,w_C$ set to exactly 0, in a monkeypatched production `sample` and in my pipeline: **8 of 8 records agree** (sha, sizes e.g. 7228 = 7228 at 2×4 $g^2=2$ with 30000 shots, $\Delta E_R\le3.6\cdot10^{-15}$), while the unclipped and clipped production runs differ (7188 vs 7228 states). Also, the planner's overlay run today (identical sampler code, seeded $\Delta t$) reproduces production's sha for 2×4 `twelve` 10000 shots seed 20261116 and not the old prototype JSON's (`overlay_check.py`).

Consequence. The distribution of the draws is exact in both cases (chi-square test T2 of the locked tests passes; class counts coupled to the unit codecs, T1/R3, pass); only the identity of the individual stream realisation depends on how a $\lvert A\rvert^2$ that is zero in exact arithmetic rounds. Within one machine and thread configuration the grid is bit-reproducible (2c: two independent runs, 1620/1620 identical). Across BLAS builds or CPUs the `twelve` subspaces at 2×3 and 2×4 can differ by a few of thousands of states (error differences of $10^{-5}$–$10^{-4}$ relative to means of $10^{-3}$–$10^{-4}$, i.e. well inside the seed spread). The documented reproducibility clause (METHODS §11, "fixed BLAS thread count") understates this: a different BLAS library is enough.
Suggestion for the builder / coordinator (guess of a fix, not applied): zero string weights below a relative floor such as $10^{-24}w_C$ before `multinomial` (changes the `twelve` streams, so the m5 acceptance tests and the grid must be re-run), or add the sentence to METHODS §11 and keep the grid as is. The coordinator decides; the plan's criterion ("`twelve`: within the seed range") is met either way.

## 5. Other notes (non-blocking)

- N2. `fenc/skqd_run.py` comment on `DEGENERATE_TOL` still says "relative gap"; the code and METHODS use $\max(1,\lvert w_0\rvert)$ (absolute for $\lvert w_0\rvert<1$). Comment only.
- N3. METHODS §11 repeats "the sparse route uses a fixed start vector … `tol=1e-12`" twice in one bullet (harmless). METHODS §1 (line 19) still describes the package's reference route as `tol=1e-10` / `1e-8`; the study's own `fenc.ks.reference` uses a fixed start vector and `1e-12` (N3 of audit 003, documented in `ks.py`).
- N4. In a summary where no `spinnet`/`lsh` pair is present the checks `spinnet_lsh_indices_sha256_equal` and `twelve_spinnet_lsh_equal_at_2x2` are vacuously true (the counts `n_spinnet_lsh_pairs_compared`, `n_2x2_triples_compared` are printed next to them, and PASS requires all 1620 records, so no false PASS is possible).
- Wall times in the 6-parallel run (single-thread jobs, cores 9–14) were 1.3–1.7× the builder's three-stream trial for the 2×4 jobs (e.g. `spinnet` 2×4 $g^2=2$: 191.7 s vs 124 s) because of memory-bandwidth contention; all jobs remain below 4 min, the 30-minute rule has a factor 7.8 margin. Peak memory was not re-measured (builder: ≤ 0.68 GiB per job).

Per-job wall time (s), `wall_s_total` of each job file (`scratch/tester/034/jobs_wall.json`), $g^2=4$ | $g^2=2$:

| lattice | `twelve` | `spinnet` | `lsh` |
|---|---|---|---|
| 2×2 | 1.07 \| 0.78 | 0.59 \| 0.47 | 0.57 \| 0.61 |
| 2×3 | 9.2 \| 15.1 | 3.5 \| 4.3 | 2.3 \| 5.9 |
| 2×4 | 117.9 \| 228.7 | 132.0 \| 191.7 | 123.4 \| 157.6 |

Whole grid: 229 s wall with 6 parallel streams (sum of job times 996 s).

## 6. Check of the report-033 items in this step

- N1 (Kato–Temple direction), N2 (tol, `ncv`, absolute gap): wording now matches the code (rows 6a, 6b).
- N3 (guard on the dense-degenerate fallback): works and is unit-tested (row 6c); in the grid no record reached it (the lowest two Ritz values were never degenerate on the sparse route).

## 7. Files

`scratch/tester/034/`: `run_grid.sh`, `out/skqd/*.json` + `summary.json` (the 1620 records of this run; status FAIL only through `provenance_clean`), `logs/`, `compare_proto.py`, `spot.py`, `spot_many.py`, `noise.py`, `clip_check.py`, `big_solve.py`, `overlay_check.py`, `fail_check.py`, `parts/`, `limit2/`, `fail/`, `jobs_wall.json`, `picks.json` (seed of the random picks: `random.Random(34034)`).
Raw numbers carry commit `251b7ecc` + dirty step-5.5 tree, seeds 20261116–20261120, machine: laptop (i7-8750H), cores 9–17.

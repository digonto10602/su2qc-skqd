# Tester report 035 -- M5 gate, mode `full`

- Date: 2026-11-17
- Git commit: `49663548` (committed HEAD; the suites ran on a clean worktree of it, `git status` empty; the M5 result files were produced on `88012b39`, and the only change between the two is the `notes/STATUS.md` line plus result/scratch files: `git diff --stat 88012b39 49663548 -- . ':!five_encodings_skqd_v1/results' ':!five_encodings_skqd_v1/scratch'` lists one file, `notes/STATUS.md`)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (section 5, M5 gate)
- Mode: full (milestone gate, PENDING would count as FAIL; there is none)
- Related: `reports/tests/028-m5-step-5-1-decoder-nosector.md`, `030-m5-step-5-2-sampler.md`, `031-audit003-fixes-n3-n4-n6.md`, `032-m5-step-5-3-subspace-solve.md`, `033-m5-step-5-4-run-cell-sparse.md`, `034-m5-step-5-5-skqd-grid-script.md`, coordinator run logs `scratch/coordinator/gate5/` (`unit.log`, `acceptance_m1..m5.log`, `status.txt`, `run_gate5.sh`)
- Raw numbers and my scripts: `scratch/tester/035/` (`recompute.py`, `recompute_out.json`, `tables.py`, `tables.md`, `skqd_table.csv`, `rerun/`)

## Verdict: PASS

Environment of all my commands: `PATH=~/miniforge3/envs/coding/bin:$PATH`, `PYTHONDONTWRITEBYTECODE=1`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `unset FENC_SRC`, `taskset -c 9-14`. Worktree: `/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_gate5` (removed at the end).

## 1. Summary of checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | coordinator logs: unit | all pass | 379 passed (28.4 s), rc 0 | -- | PASS |
| 1b | logs: m1 / m2 / m3 / m4 / m5 | all pass | 27 / 47 / 125 / 68 / 57 passed, rc 0 each (`status.txt`) | -- | PASS |
| 1c | skipped / deselected / xfailed / warnings in the 6 logs (`grep -ciE "skipped\|xfail\|deselected\|warning"`) | 0 | 0 in every log | exact | PASS |
| 1d | `--collect-only` m1..m5, all markers | 324 | 27 + 47 + 125 + 68 + 57 = 324 | exact | PASS |
| 1e | `--collect-only -m slow` m1 / m2 / m3 / m4 / m5 | 1 / 4 / 45 / 15 / 6 = 71 | 1 / 4 / 45 / 15 / 6 = 71 (`-m "not slow"` gives 26 / 43 / 80 / 53 / 51 = 253, 253 + 71 = 324) | exact | PASS |
| 1f | passed in the logs equals collected (run with `-m "slow or not slow"`) | 324 | 324 | exact | PASS |
| 1g | skip/xfail markers in `tests/acceptance` (`grep -rnE "pytest\.mark\.(skip\|xfail\|skipif)\|pytest\.(skip\|xfail)\|importorskip"`) | none | none | -- | PASS |
| 1h | lock check (`git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini`; `git ls-files --others --exclude-standard -- tests/acceptance`), run by me in the worktree | both print nothing | both print nothing | exact | PASS |
| 2a | `results/skqd`: 18 job files + `summary.json`: status, `git_dirty_study`, `git_dirty_package_src`, `git_dirty_data`, `provenance_errors`, failures, not_run | `DONE` (jobs) / `PASS` (summary), all dirty flags false, lists empty | 18/18 `DONE`, 90 records each, all flags false, no errors, no failures, no not_run, single commit `88012b39`; `summary.json` status `PASS` | exact | PASS |
| 2b | `summary.json` `checks`: 16 keys | all boolean ones true; 1620/1620 records | 12 boolean keys true (`all_present`, `missing_have_measured_reasons`, `no_unexpected_records`, `every_record_variational_ok`, `zero_rejected_shots_everywhere`, `spinnet_lsh_indices_sha256_equal`, `twelve_spinnet_lsh_equal_at_2x2`, `duplicates_consistent`, `provenance_clean`, `single_git_commit`, `no_failed_or_partial_files`) ; the other keys are counts: `records_expected` 1620, `records_present` 1620, `records_missing` 0, `n_spinnet_lsh_pairs_compared` 540, `n_2x2_triples_compared` 180; `failed` has 7 empty lists, `missing` empty, `duplicates` 0 | exact | PASS |
| 2c | independent recomputation of `summary.json` from the 18 record files (`scratch/tester/035/recompute.py`, no import of the production script) | identical | 1620 records, 1620 unique keys, 0 missing, 0 extra; 36 cells, same key set; 2916 quantities (mean/min/max of `error`, `size`, `recall` for 36 cells x 9 shots x 3 fields x 3 statistics, plus 324 `n_seeds`) agree: 0 mismatches, max absolute difference 0.0 (exact float equality); `first_shots_max_error_le` for the thresholds $10^{-2}$ and $10^{-3}$ equal in all 36 cells (including `None` for 3 cells) | exact | PASS |
| 2d | re-run of job `--enc spinnet --lattice 3 --g2 4 --out <scratch>/rerun` in the worktree | records bit-identical | 90/90 records identical in every field except `wall_s` (exact `==` on Python floats, and byte-identical `json.dumps(sort_keys=True)`); provenance of the re-run: commit `49663548`, all dirty flags false, same sha256 of `data/references.json` and `scripts/m5_skqd.py` | exact | PASS |
| 2e | extra: re-run of `--enc lsh --lattice 4 --g2 4` (ARPACK route for the 2x4 sector, 81.2 s) | records bit-identical | 90/90 identical except `wall_s` | exact | PASS |
| 2f | extra physics sanity on all 1620 records | variational: $E_R \ge E_0$ | minimum $E_R-E_0=-4.0\times10^{-15}$ (rounding, $\ll10^{-12}$); `variational_ok` true in all; 0 rejected shots; `size` $\le$ `dim` always | $10^{-12}$ | PASS |
| 3 | all 78 tracked files under `results/` (counts 19, decoder 18, models 1, skqd 19, verify 21): status and provenance | status PASS/DONE, dirty flags false | no exceptions (table in section 3). `git status --short results` empty | exact | PASS |
| 4 | tables of section 4 | -- | generated by `scratch/tester/035/tables.py` from the JSONs only | -- | done |

Observations that are not failures:

- Per-seed monotonicity in the shot count does not hold, by design: circuit $c$ with `shots` and `seed` draws from `default_rng([seed, shots, c])` (METHODS section on random streams), so each shot value is an independent sample, not a nested one. Seed-wise: 23 error increases $>10^{-12}$ and 1 size decrease (twelve 2x3, $g^2=2$, $B=0$, 30000 to 100000 shots: 673 to 672) out of 36 cells x 5 seeds x 8 steps = 1440 steps. In the seed-mean the error is non-increasing in all 36 cells; in the seed-max it is non-increasing except one step: twelve, 2x3, $g^2=2$, $B=1$, 3000 to 10000 shots, max error $6.09\times10^{-4}\to6.14\times10^{-4}$ (+0.7 %). Sampling noise, not a defect.
- Errors of the exactly resolved cells are $-4\times10^{-15}$ to $+2\times10^{-16}$: the 1e-14 level noise printed as "-3.997e-15" in the tables is zero.
- Decoder files carry `status: "DONE"` (the success state of `scripts/m2_decoder.py` line 130/134; failure would be `FAIL`/`INCOMPLETE`), not `PASS`; counts/verify/models files carry `summary.status: "PASS"`. The SKQD job files are `DONE` and `summary.json` is `PASS`, per `scripts/m5_skqd.py`. I treat `DONE` as the passing state; no file has any other value.
- Decoder files were generated on three commits (`fedebf5a` 9 plain files, `0046a7c4` 9 `_nosector` files), counts/verify on `84e1850d`, `94942b5d`, `519ba460`, models on `a1bd38a4`, skqd on `88012b39`; all clean. The `_nosector` files record an unseeded ARPACK start vector for 2x4 dimensions in their provenance text but the 2x4 decoder tables use exhaustive/sampled statistics that do not depend on it.

## 3. Provenance of every committed `results/*` JSON (78 files)

| folder | files | status | commits | `git_dirty_study` / `_package_src` / `_data` | `provenance_errors` |
|---|---|---|---|---|---|
| `results/counts` | 19 | `summary.status` PASS | `84e1850d` (6), `94942b5d` (7), `519ba460` (6) | all false | all empty |
| `results/verify` | 21 | `summary.status` PASS | `84e1850d` (8), `94942b5d` (7), `519ba460` (6) | all false | all empty |
| `results/models` | 1 | PASS | `a1bd38a4` | false | empty |
| `results/decoder` | 18 | `DONE` | `fedebf5a` (9), `0046a7c4` (9) | all false | all empty |
| `results/skqd` | 19 | `DONE` (18), `PASS` (`summary.json`) | `88012b39` | all false | all empty |

Exceptions: none (script: inline Python over `git ls-files results`; result `exceptions []`).

## 4. Milestone tables (all numbers read from `results/*.json`; generated by `scratch/tester/035/tables.py`, CSV: `scratch/tester/035/skqd_table.csv`)

Grid: encodings twelve (12-qubit), spinnet, lsh; lattices 2x2, 2x3, 2x4; points $(g^2,m)=(4,0.75)$ and $(2,0.375)$; sectors $B=0$ and $B=1$ (`twoB`=0, 2); shots per circuit 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000; seeds 20261116 to 20261120. "first shots" = first grid value at which the maximum over the 5 seeds of $E_R-E_0$ is $\le10^{-2}$ ($10^{-3}$); `None` = not reached up to $10^{5}$ shots per circuit.

### Which encodings coincide by construction

- spinnet and lsh: 540/540 records have identical `indices_sha256` (same sampled subspace) and identical error, size and recall. The two encodings represent the same states and the same sampling stream (`default_rng([seed, shots, c])`, multinomial in label order), so their SKQD numbers coincide at every lattice, point, sector, shot value and seed. They differ only in qubits/gates (M3/M4 tables).
- All three encodings at 2x2: 180/180 triples have identical `indices_sha256`; Table A rows for 2x2 are identical in all three encodings. (At 2x2 the 12-qubit encoding's extra, non-physical codes are never drawn.)
- twelve differs from spinnet/lsh at 2x3 and 2x4: the subspace is a different (somewhat larger) set because the 12-qubit sampling follows the overlap rule over the 12-qubit strings: index hashes differ in 173/180 records at 2x3 and 172/180 at 2x4 (the equal ones are the smallest shot counts). Example: 2x4, $g^2=4$, $B=0$, $10^5$ shots: size 3181.0 (twelve) vs 2818.8 (spinnet = lsh), max error $1.22\times10^{-4}$ vs $1.30\times10^{-4}$.

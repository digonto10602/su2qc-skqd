# Tester report 068 -- M8 gate step 1, mode `full`, milestones m1-m8

- Date: 2026-11-19
- Git commit: `df5cfe99` (HEAD). Every suite and check ran in a clean detached worktree `scratch/tester/068/wt` of this commit (`git worktree add --detach ... df5cfe99`); it was removed afterwards (`git worktree list` no longer shows it). `FENC_SRC` and `FENC_RESULTS` were unset.
- Prompt in force: `prompts/005-m8-multi-angle-t-fallback-table-final-report.md`, locked as tag `fenc-acceptance-v4`, on top of 003 as amended by 004.
- Mode: full (PENDING would count as FAIL; there is none).
- Related: previous full gate `reports/tests/062` (M7); M8 step reports `065`, `066`, `067`.
- Path note: `~/.claude/bin/next-num reports/tests m8 gate full` printed `reports/tests/001-m8-gate-full.md` (it resolves to the repository root); this study numbers its own folder, so the next number, 068, is used.
- Raw numbers, logs, helpers: `scratch/tester/068/` (`summary.json`, `unit.log`, `acceptance_m{1,2,3,4,5,7,8}.log`, `status_lane{1,2,3}.txt`, `collect.txt`, `m6_check.txt`, `archive_<task>.txt`, `repro.py`, `repro_*.json`, `repro_summary.json`, `env.sh`, `lane.sh`). Nothing was written to `src/`, `tests/`, `results/`, `prompts/` or STATUS.
- Environment: `PATH=$HOME/miniforge3/envs/coding/bin:$PATH`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `PYTHONPATH=src`, `ulimit -v 12000000`, pytest through the vendored `tools/pytest-safe` (memory-capped systemd scope, `PYTEST_MEM_MAX` 8G / 8G / 5G per lane), `-m "slow or not slow"` so every slow row ran, absolute test paths, `-c <wt>/pytest.ini --rootdir <wt>`. Cores: lane 1 = 9,10,11 (`-n 3`), lane 2 = 13,14,15 (`-n 3`), lane 3 = 16,17 (`-n 2`); the checks and the recount of section 2 used cores 9-11 and 13-17 only.

## Verdict: PASS

## 1. What was asked

The full gate of M8: the unit suite, the acceptance tests m1-m8 with the slow rows, the lock check against `fenc-acceptance-v4`, the vendor checksums, the consistency of the M6/M7/M8 report and of the four archives, the `git_dirty_study` flag of the committed `results/angles` and `results/rerank` files, and an independent reproduction of one T9 number and one T10 share, traced report -> CSV -> JSON -> command.

Terms: *acceptance test* = planner-written, locked test (byte-identical to the tag); *slow row* = marked `slow` (minutes); *T9* = $T(10^{-6})$ of the steps at 21 rotation-angle points; *T10* = which circuits of a step are "uncompressed" (equal gate for gate to the circuit of variant `general`) and their share of the CX count; *archive* = record of every circuit program the compression loop tried.

## 2. What was done and the results

Commands (lane script `scratch/tester/068/lane.sh`):

```
taskset -c 9,10,11   pytest-safe -n 3 -q -rfEsxX --durations=10 -m "slow or not slow" <wt>/tests/{unit,acceptance/m1,m2,m4,m5}   # lane 1, in sequence
taskset -c 13,14,15  pytest-safe -n 3 ... <wt>/tests/acceptance/{m3,m7}                                                          # lane 2
taskset -c 16,17     pytest-safe -n 2 ... <wt>/tests/acceptance/m8                                                               # lane 3
python scripts/m6_report.py --with-m7 --check                    # in the worktree
python -m fenc.compress.archive --task <t> --check               # 4 tasks
git diff --name-only fenc-acceptance-v4 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini        # repo root
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                         # repo root
sha256sum -c SHA256SUMS --quiet                                  # in vendor/su2qc-encoding-0eb4b72
~/.claude/bin/acceptance-check                                   # repo root
python scratch/tester/068/repro.py spinnet 2 m7 <21 point ids>   # PYTHONHASHSEED=0, one fresh interpreter per group of points
```

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1 | unit (`tests/unit`) | all pass | **646 passed**, 0 failed, 0 skipped, 0 xfail in 180.0 s (`-n 3`) | exact | PASS |
| 1a | `test_committed_seed_programs_are_read_only_and_identical` (N9) on the clean worktree (seed files there are mode 0644) | pass | passes inside the suite and alone (`1 passed in 0.19 s`). The test was rewritten by the planner in `526419c7` (see note a) | exact | PASS |
| 2 | acceptance m1 | all pass | 27 passed, 228.9 s | exact | PASS |
| 3 | acceptance m2 | all pass | 47 passed, 16.4 s | exact | PASS |
| 4 | acceptance m3 | all pass | 244 passed, 211.4 s | exact | PASS |
| 5 | acceptance m4 | all pass | 68 passed, 67.2 s | exact | PASS |
| 6 | acceptance m5 | all pass | 57 passed, 32.6 s | exact | PASS |
| 7 | acceptance m6 | no folder (as in 038, 062) | none | -- | N/A |
| 8 | acceptance m7 | all pass | 243 passed, 330.6 s | exact | PASS |
| 9 | acceptance m8 (195 tests, 45 slow) | all pass | **195 passed**, 734.0 s (`-n 2`); `--collect-only -m slow` gives 45 of 195; slowest `test_M8_H4_a_fresh_worker_reproduces_the_rows_of_the_adopted_entry[spinnet-hop]` 419.7 s; `FENC_SRC`, `FENC_RESULTS` unset | exact | PASS |
| 10 | skip / xfail / xpass / warning / deselect in the 8 pytest logs (`grep -ciE`) | 0 | 0 in every log | exact | PASS |
| 11 | collected = passed (`--collect-only -m "slow or not slow"`, `collect.txt`) | equal | unit 646, m1 27, m2 47, m3 244, m4 68, m5 57, m7 243, m8 195; total 1527 = passed 1527 | exact | PASS |
| 12 | lock: `git diff --name-only fenc-acceptance-v4 -- .../tests/acceptance .../pytest.ini` (repo root) | empty | empty | exact | PASS |
| 13 | lock: `git ls-files --others --exclude-standard -- .../tests/acceptance` | empty (ignoring `__pycache__`) | empty | exact | PASS |
| 13a | same two commands inside the worktree (the committed tree under test) | empty | empty; the worktree is at `df5cfe99` and clean | exact | PASS |
| 13b | `git diff --stat fenc-acceptance-v3 fenc-acceptance-v4 -- tests/acceptance pytest.ini` | only m8 added (m1-m7 unchanged) | 5 files, all in `tests/acceptance/m8` (1126 insertions); no m1-m7 file, no `conftest.py`, no `pytest.ini` | exact | PASS |
| 14 | `~/.claude/bin/acceptance-check` | reported | `FAIL: tests/acceptance/ does not exist`, rc 1 (the tool looks for `tests/acceptance` and a tag `acceptance-vN` at the repository root; this study lives in a subfolder and its tags are `fenc-acceptance-vN`). Same as in 038, 062, 067. Judged by rows 12-13, as instructed | -- | NOT APPLICABLE (tool scope) |
| 15 | vendor `sha256sum -c SHA256SUMS --quiet` (287 lines) in `vendor/su2qc-encoding-0eb4b72` | OK | OK, rc 0; and `git diff --stat 28520643 df5cfe99 -- five_encodings_skqd_v1/vendor` is empty (the vendor tree is unchanged since the M7 gate) | exact | PASS |
| 16 | `python scripts/m6_report.py --with-m7 --check` | PASS | `CHECK PASS: 30 files identical to a fresh render`, rc 0; worktree clean afterwards | byte-exact | PASS |
| 17 | archive `--check`, four tasks | consistent | `twelve-hop` 18, `spinnet-hop` 20, `lsh-transcoder` 7, `lsh-diag` 3 entries: all `consistent`, rc 0 (the tool also prints "N archived program(s) writable": on a fresh checkout the programs are 0644 until `--lock` is run, see note a; it is not a `--check` failure) | exact | PASS |
| 18 | `git_dirty_study` of every committed `results/angles/*.json` (27) and `results/rerank/*.json` (4) | `false` in all | `false` in 27 of 27 and 4 of 4; all 31 carry `git_commit` `087e3155` | exact | PASS |
| 19 | T9 recount, report -> CSV -> JSON -> command (below) | equal | equal at 21 of 21 points | exact (integers) | PASS |
| 20 | T10 share recount (below) | equal | 8/139 | exact | PASS |
| 21 | processes left, study files changed outside `scratch/` by me | none | none (the working tree has the coordinator's uncommitted `notes/STATUS.md` and unrelated root files, none touched by me) | -- | PASS |

Counts: passed 1527 (unit 646 + acceptance 881), failed 0, pending 0, skipped 0, xfail 0, errors 0. All suites ran in at most 12.3 minutes (limit 30).

### Reproduction of two report numbers

**T9 number**: step of `spinnet` 2x2, variant `m7`, mean $\bar T(10^{-6})$ over the 21 angle points = 3890.4 (and CX 139, $T_{\min}$ 3762, $T_{\max}$ 3940).

- Report: `results/report/five_encodings_report.md`, T9 table "Steps", row `spinnet | 2x2 | m7 | 139 | 3762 | 3890.4 | 3940 | 3883.9 | 3862 | 4.6 %`.
- CSV: `results/report/tables/T9_angles_steps.csv`: `spinnet,2x2,m7,21,139,3762,3890.3809523809523,3940,3883.875,3862,0.04575387402384391`.
- JSON: `results/angles/m7_spinnet_2x2.json`: `stats.step` has `T_sum` 81698, `T_mean` 3890.3809523809523 (= 81698/21), `T_min` 3762, `T_max` 3940; each of the 21 `rows[i].step.T` is one point. Provenance: `git_commit` `087e3155`, `git_dirty_study` false, command `python scripts/m8_angles.py --what angles --only spinnet,2 --variant m7 --out ...`, `isolated` true, 21 points, `PYTHONHASHSEED=0`, no seed.
- My recount: `scratch/tester/068/repro.py` (run with `PYTHONHASHSEED=0`) builds the step with the study's builder `fenc.terms.build_step` at every point, then does **not** use `fenc.counts` or `su2plaq.metrics.logical.lower`: it lowers the whole circuit with `qiskit.transpile(basis_gates=[cx,h,s,sdg,t,tdg,x,z,rz], optimization_level=0, seed_transpiler=7)`, counts CX, $T$ gates and $R_z$ angles itself (multiples of $\pi/4$ exact, others by `pygridsynth.gridsynth.gridsynth_gates` at $\epsilon=10^{-6}$ directly). Result at **all 21 points**: (CX, $n_{rot}$, $t_{fixed}$, $T$) equal to the committed `rows[i].step` and every per-circuit CX and $T$ equal; mean 3890.3809523809523, min 3762, max 3940, $(T_{\max}-T_{\min})/\bar T = 0.04575$ (4.6 %), counting point `prod:g2=4:2B=0:k=1` 3862. Raw: `scratch/tester/068/repro_summary.json`.

**T10 share**: step of `spinnet` 2x2, variant `m7`, share of CX in uncompressed circuits = 5.8 % (T10 table).

- Report: T10 table row `spinnet | 2x2 | m7 | 6 | 1 | 139 | 8 | 5.8 % | 0`.
- CSV: `tables/T10_step_sources.csv`: `spinnet,2x2,m7,6,1,139,8,0.05755395683453238,0`.
- JSON: `results/angles/m7_spinnet_2x2.json`, `sources`: `n_circuits` 6, `n_uncompressed_circuits` 1, `cx_step` 139, `cx_uncompressed` 8, `n_fallbacks` 0; the one uncompressed circuit is `diag` (8 CX).
- My recount: in `repro.py` I compare each circuit of the `m7` step with the same-named circuit of the `general` step with my own gate-for-gate comparison (same data qubits, same wire count, same gate names and wires in order, parameters to $10^{-12}$), at all 21 points. Result at every point: exactly 1 of 6 circuits is equal (`diag`, the same name as in the committed file), its CX is 8, step CX 139, so $8/139 = 0.057554$ = 5.755 %, equal to the CSV value to all printed digits.

## 3. What the result means

Every unit and acceptance test of m1-m5, m7 and m8 passes at the locked tolerances with all 45 slow m8 rows run, with no skip, xfail or warning. The acceptance tests, `pytest.ini` and the vendor tree are byte-identical to their locks; m1-m7 are unchanged between `fenc-acceptance-v3` and `v4`, so the M7 gate result (062) still applies to them, and they were re-run here anyway and pass. The committed M8 results (27 angles files, 4 rerank files) were produced on a clean tree, the report is byte-identical to a fresh render, the four archives are consistent, and two numbers I recomputed with a different lowering path agree exactly.

N9 (the file-mode unit test that failed on clones in 062) is resolved: the test now checks the content hash of all archived programs instead of the working-copy file mode, and passes on the clean worktree.

## 4. Problems, assumptions, notes

a. **N9 was fixed by changing the unit test** (planner, plan 005 section 3.4, commit `526419c7`, same commit as the v4 lock): the test no longer checks the 0444 mode, because git does not store it; it checks the sha256 of every archived program against the entry and the index. The read-only mode is now tested in `test_add_writes_entry_and_index_and_locks_the_program` and in the locked `tests/acceptance/m8/test_m8_archive_lock.py` (passes), and restored on a clone by `python -m fenc.compress.archive --task T --lock`. On the fresh worktree the archives report "N archived program(s) writable" because `--lock` was not run; I did not run it (a clone-side action). This was not asked to be treated as a failure and is not.
b. `~/.claude/bin/acceptance-check` fails by tool scope (see row 14), not by tampering; the verdict rests on rows 12, 13, 13a, 13b.
c. The recount of T uses the vendored/standard `pygridsynth` and `qiskit.transpile` and the study's circuit builder `fenc.terms`; it is independent of `fenc.counts` / `su2plaq.metrics.logical.lower` and of the report code, but it shares the circuit builder with production. It therefore verifies the counting and the table chain, not the physics of the circuits (that is the job of the exactness tests, which pass). It was done for one (encoding, lattice, variant) at all 21 points, not for all 27 files; the acceptance test `test_M8_G5_a_fresh_process_reproduces_the_committed_rows` (passes) covers further files.
d. Peak memory was not measured per worker (cgroup caps 8G, 8G, 5G per lane; no worker was killed; machine had 14-17 GiB available, shared with other sessions, whose pytest jobs ran concurrently on other cores). The wall times therefore may be slightly inflated by sharing, never deflated.
e. The benchmark step is not part of this gate step (it follows the auditor).

## 5. Counts for the caller

Passed 1527 (unit 646, m1 27, m2 47, m3 244, m4 68, m5 57, m7 243, m8 195), failed 0, pending 0, skipped 0, xfail 0; new failures versus 062: 0 (the one 062 failure, N9, is fixed). Unit +55 against 062 (591 -> 646).

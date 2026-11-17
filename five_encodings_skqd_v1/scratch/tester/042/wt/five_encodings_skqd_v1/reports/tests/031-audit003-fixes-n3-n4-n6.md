# Tester report 031 -- fixes for audit 003 notes N3, N4, N6, mode `step`

- Date: 2026-11-17
- Git: `dfd0cb3b`, working tree with uncommitted audit-fix changes. HEAD moved from `27a1a619` to `dfd0cb3b` during the run; that commit only adds benchmark 003 files (`git diff --stat 27a1a619 HEAD -- src scripts tests prompts docs vendor` is empty), so the code under test is the one named in the task. Modified: `src/fenc/ks.py`, `src/fenc/provenance.py`, `src/fenc/terms/twelve.py`, `scripts/m4_counts.py`, `tests/unit/test_{terms_archive,m4_counts_script,provenance_and_full_space}.py`; new untracked `tests/unit/test_ks_reference_seeded.py` (the coordinator must `git add` it).
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`; plan 002 §9 for the lock procedure).
- Related: `reports/audits/003-m3-m4-gate.md` (notes N3, N4, N6), `reports/tests/030-m5-step-5-2-sampler.md` (previous step). Builder note read: `scratch/builder5/audit003-fixes-notes.md`.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 OMP/OPENBLAS/MKL thread unless stated, `PYTHONDONTWRITEBYTECODE=1`, pytest via `vendor/su2qc-encoding-0eb4b72/tools/pytest-safe -n 2` with absolute paths. Scripts, logs and raw numbers: `scratch/tester/031/` (`summary.json`, `run{1,2,3}.json`, `n3_indep.json`, `n3_json.json`, `n4.json`, `*.log`). Nothing written to `results/`, `src/`, `tests/`, `vendor/`. Orientation: `graphify query "fenc.ks.reference_route eigsh seeded dt"`.

## Verdict: PASS

N3, N4, N6 are fixed as claimed. All regression suites are green. Two observations (O1, O2) for the coordinator; neither is a failure.

## Checks

| # | check | expected | got | tolerance | result |
|---|---|---|---|---|---|
| 1a | acceptance lock vs `fenc-acceptance-v2`: `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini` and `git ls-files --others --exclude-standard -- tests/acceptance` | empty | empty / empty (the plan-002 command against tag `-v1` lists 8 files, which is expected: plan 003 re-locked them under `-v2`) | exact | PASS |
| 1b | `git status --short vendor tests/acceptance`; `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` | empty, rc 0 | empty, rc 0 (there is no `SHA256SUMS` at the study root, only in the vendor folder) | exact | PASS |
| 2a | `ks.reference` E0, emax, dt for all 12 cells (L 2,3,4; g2 4 and 2; 2B 0,2), 3 fresh processes, 1 thread | bit identical | 12/12 cells identical in `E0`, `emax`, `dt` (hex of the float64) across 3 processes | exact | PASS |
| 2b | 2x2 and 2x3 vs package route (`Model.reference`), 8 cells, E0, emax, dt, and the 6 levels | exactly equal | 8/8 exactly equal (`reference_route` = dense) | exact | PASS |
| 2c | 2x4 (4 cells) vs independent `eigsh` (v0 = `default_rng(987654321)`, tol 1e-14) | rel diff <= 1e-14 | E0 <= 9.2e-16, emax <= 1.43e-15, dt <= 8.5e-16 | 1e-14 | PASS |
| 2d | 2x4 vs dense `scipy.linalg.eigvalsh` (complex128 12843^2 and 8934^2, 3 threads, 93 s / 276 s per cell, peak 5.0 GiB) | rel diff <= 1e-14 | E0 <= 1.46e-14 (one cell, see O1), emax <= 2.5e-15, dt <= 4.5e-15 | 1e-14 | PASS for dt/emax; E0 one cell 1.46e-14 is dense rounding, see O1 |
| 2e | `results/models/ks_references.json` vs new route, 12 cells | within m1 tolerances (`TOL_EXACT` 1e-10; R1 dt 1e-12) | 2x2, 2x3: difference exactly 0. 2x4: max abs dt 2.2e-16 (rel 1.3e-15), max abs E0 9.8e-15, max abs emax 3.9e-14 | 1e-12 on dt | PASS |
| 2f | 1-thread requirement documented where M5 jobs see it | yes | partial, see O2 | - | NOTE |
| 3a | N4 real programs (`r05-F4-005` none/zero, `r05-F2-005` zero/gauss, theta in {0.1, -0.37, 1.3}) | `global_phase == 0` | 12/12 are 0.0 | exact | PASS |
| 3b | N4 my own injected phase: wrap `archive.program_circuit` to set `global_phase` = 0.7 and -2.3 on the real F4 and F2 programs, then `plaquette_archive` in each mode | out phase = input phase mod $2\pi$ | 0.7 carried in all 4 mode/program pairs; -2.3 returned as 3.98319 = $-2.3+2\pi$ (qiskit wraps) in all 4; instruction counts F4 none: 294 in, 294 out | 1e-15 | PASS |
| 4a | N6: `scripts/m4_counts.py --only twelve,2 --what f2005 --out scratch/tester/031/out` vs committed `results/verify/twelve_r05_F2_005_2x2.json`, ignoring `provenance` and all `*wall*`/`*_s` keys | identical | 0 differing leaves; status PASS, both plaquette rows `refused: True` with the outer-wire `cx` message, gauss err 2.45e-14 and 2.42e-14, zero err 6.1e-2 and 2.1e-1 | exact | PASS |
| 4b | N6: set `F2_ID = "r05-F2-NOPE"` (my script `n6_prop.py`) and call `run_f2005` | non-refusal `ValueError` propagates | `ValueError: no archive entry twelve/r05-F2-NOPE ...` raised, not recorded | - | PASS |
| 5 | `git diff` of `test_provenance_and_full_space.py` | only follows the note text | one line. Old asserted `"rng=None"`, `"unseeded"`, `"6e-14"` in the note; new asserts `"FIXED start vector"`, `"v0"`, `"unseeded"`. Same number of assertions, still pins the eigensolver description; nothing else changed in that file | - | PASS |
| 6a | `acceptance/m1` full (slow incl.) | all pass | 27 passed, 237 s | - | PASS |
| 6b | `acceptance/m3` full | all pass | 125 passed (80 + 45 slow), 88 s | - | PASS |
| 6c | `acceptance/m4` full | all pass | 68 passed (53 + 15 slow), 94 s | - | PASS |
| 6d | `tests/unit` | all pass | 353 passed, 69 s (345 in report 030 + 2 seeded-ks test functions + 3 N4 params + 3 N6 tests) | - | PASS |
| 6e | m5 U1/U2/T1/T2 (`-k "U1 or U2 or T1 or T2"`), D1-D3 | all pass | 12 passed; 9 passed | - | PASS |
| 6f | m5 non-slow | only `NotImplementedError` | 32 failed, 19 passed; 32 `E` lines, all `NotImplementedError`, none of another type (same as report 030) | - | PASS (32 pending) |
| 6g | m7 non-slow | only `NotImplementedError` | 79 failed, 79 `NotImplementedError`, none other | - | PASS (79 pending) |

## Commands

```
cd five_encodings_skqd_v1; . scratch/tester/031/env.sh    # unset FENC_SRC, PATH, PYTHONDONTWRITEBYTECODE=1, 3 thread vars =1
git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini ; git ls-files --others --exclude-standard -- tests/acceptance
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet)
for i in 1 2 3; do taskset -c 15-17 python scratch/tester/031/n3_cells.py > run$i.json; done      # 2a, 4.5 s each, 0.13 GiB
taskset -c 15 python scratch/tester/031/n3_pkg.py                                                  # 2b
taskset -c 15-17 python scratch/tester/031/n3_indep2.py        # 2c, 2d (3 threads, v0 seed 987654321)
python scratch/tester/031/n3_json.py                                                               # 2e
taskset -c 15 python scratch/tester/031/resid.py                                                   # O1
taskset -c 15-17 python scratch/tester/031/n4.py                                                   # 3a, 3b
taskset -c 15-17 python scripts/m4_counts.py --only twelve,2 --what f2005 --out scratch/tester/031/out ; python scratch/tester/031/n6_diff.py   # 4a
python scratch/tester/031/n6_prop.py                                                               # 4b
scratch/tester/031/regress.sh   # taskset -c 15-17 pytest-safe -n 2 on m1, tests/unit, m3, m4 (logs in scratch/tester/031/*.log)
pytest-safe -n 2 acceptance/m5/test_skqd.py -k "U1 or U2 or T1 or T2" ; ... m5/test_decoder_sector.py ; -m "not slow" m5 ; -m "not slow" m7
```

## N3 detail

2x4 values (hex-identical in the three processes), $\Delta t=\pi/(E_{\max}-E_0)$, from `scratch/tester/031/run1.json`: the four 2x4 cells use the route `arpack-seeded`, dims 12843 (2B=0) and 8934 (2B=2); 2x2 (dims 38/20) and 2x3 (677/426) use `dense`. Seeded route: 3.3 s for the first cell, about 4.6 s for all 12 cells in a cold process.

Independent 2x4 solves (relative differences, new route vs mine):

| cell | ARPACK tol 1e-14, other v0: E0 / emax / dt | dense eigvalsh: E0 / emax / dt |
|---|---|---|
| g2=4, B=0 | 1.2e-16 / 1.4e-15 / 8.5e-16 | 5.9e-15 / 9.0e-16 / 2.4e-15 |
| g2=4, B=2 | 9.2e-16 / 1.2e-15 / 8.5e-16 | 6.1e-16 / 2.5e-15 / 1.9e-15 |
| g2=2, B=0 | 4.6e-16 / 1.6e-16 / 1.5e-16 | 8.9e-15 / 7.9e-16 / 3.6e-15 |
| g2=2, B=2 | 5.8e-16 / 0 / 1.3e-16 | 1.46e-14 / 1.7e-16 / 4.5e-15 |

Thread dependence (the builder's claim, reproduced): the same 12 cells at 2 BLAS threads (`run_t2.json`) are bit-identical to 1 thread for 2x2 only; 8 of 12 cells differ in at least one of E0, emax, dt (2x3 and 2x4), with relative dt change $\le 3.0\times10^{-15}$ (2x4, g2=4, B=2). So the bit-identity is true for a fixed thread count, not across thread counts.

## Observations (non-blocking)

- **O1 (dense E0, one cell).** In 2x4, g2=2, 2B=2 the dense `eigvalsh` E0 differs from the new route by $1.46\times10^{-14}$ relative (absolute $6.7\times10^{-14}$), just above the $10^{-14}$ I was asked to check. The new route agrees with my independent ARPACK to $5.8\times10^{-16}$, and the Rayleigh quotient of an independent converged eigenvector (residual $\lVert Hv-\rho v\rVert=3.6\times10^{-15}$) equals the new E0 to the last digit ($\rho=-4.62426629540191$), so the quotient is accurate to $\sim$residual$^2$. The dense value $-4.624266295401842$ is the off one: LAPACK's backward error is of order $n\,\epsilon\,\lVert H\rVert\approx 10^{-13}$ here (guess for the cause; I did not run a second dense driver). I therefore read the dense disagreement as the dense solver's rounding, not a defect of the fix. The dt criterion holds in every cell against both references ($\le 4.5\times10^{-15}$).
- **O2 (1-thread requirement not documented well enough for M5).** `EIGENSOLVER_NOTE` says "deterministic for a fixed BLAS thread count" for 2x2/2x3 but its 2x4 sentence says "bit-identical across processes" with no thread caveat; `docs/METHODS.md`, `ks.py` and `skqd_run.py` do not mention threads at all (`grep -ni thread docs src scripts` finds only the provenance line and a comment in `timed_cz.py`). The only instruction to use 1 thread is plan 002 §5 ("Loop per step ... Every command: OMP_NUM_THREADS=1 ...") and the provenance does not record the thread count of the run. Since a 2-thread run changes dt at the $10^{-15}$ level (measured above), an M5 job started without the three variables would silently break "same seed, same record" against a 1-thread job. Suggested follow-up (not done by me, no src edits): record `OMP/OPENBLAS/MKL_NUM_THREADS` in `provenance()` and add the sentence to METHODS §11 and to the 2x4 sentence of the note.
- **O3 (tests).** `tests/unit/test_ks_reference_seeded.py` compares only two fresh processes, at 1 thread inherited from the caller's environment; it does not set the thread variables itself, so run under default threads it still passes (both subprocesses share the same count) but would not detect the O2 dependence. Fine as a unit test.
- **O4 (builder's note on committed 2x4 results).** I did not regenerate the committed 2x4 results (outside the task); the builder's claim (CX/CZ/T identical, 1q/depth jitter $\pm4$, theta changes in the 16th digit) is consistent with check 2e: committed `ks_references.json` differs from the new route by at most $2.2\times10^{-16}$ in dt.

## Failures

None.

# Tester report 005 -- M1 step 1.5 (audit 001 notes N1, N2 code part, N3, N5)

- Date: 2026-11-16
- Git commit (HEAD): 8b5fb9f4 (step 1.5 is uncommitted: `src/fenc/{ks,provenance,params}.py`, new `src/fenc/util.py`, `scripts/m1_references.py`, `tests/unit/test_provenance_and_full_space.py`)
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` (tag `fenc-acceptance-v1`), sections 4.1, 7 (T1, T2)
- Mode: step
- Related: `reports/audits/001-m1-gate.md` (the notes addressed), `reports/tests/002-m1-gate-full.md` (previous M1 full run), `reports/tests/004-m2-step-2-2-lsh-codec.md`
- Raw numbers / scripts (tester scratch): `scratch/tester/s15_check.{py,json}`, `scratch/tester/s15_e2e.py` with output dirs `scratch/tester/e2e_*/out.json`, `scratch/tester/s15_cmp.py`

## Commands

STUDY = `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`
```
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
PT="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
$PT -n 4 -q $STUDY/tests/unit                                                    # 59 passed, 6.6 s
$PT -n 4 -m "not slow" -q $STUDY/tests/acceptance/m1/test_ks_reference.py        # 18 passed, 17.3 s
taskset -c 9-17 python -I $STUDY/scratch/tester/s15_check.py                     # refusal, sha256, cache, summarise() perturbations
taskset -c 9-17 python -I $STUDY/scratch/tester/s15_e2e.py                       # whole script on perturbed copies of data/references.json, git broken
python -I $STUDY/scratch/tester/s15_cmp.py                                       # rerun vs committed results/models/ks_references.json
# repo root: git diff 8b5fb9f4 -- tests; lock check; vendor sha256sum -c; git status --short -- src data
```
The slow F1 test (`test_M1_F1_full_space_route_at_2x2`) was not rerun (builder: 1 passed, 438.6 s, as instructed).
graphify (root graph, `graphify update .` first) was used to locate `skqd.exact.sector_reference`; it was then read directly.

## Results

| # | Check | Expected | Got | Tolerance | Verdict |
|---|---|---|---|---|---|
| 1 | unit tests (59, including `test_script_runs_into_a_temp_file`, codec spinnet/lsh/twelve) | all pass | 59 passed | - | PASS |
| 2 | acceptance m1, not slow | 18 pass | 18 passed | - | PASS |
| 3 | `full_space_check(1 / 3 / 4)` | `ValueError` at once, no memory | `ValueError("... supports Lx = 2 only (got 3) ...")`, 0.0000 s, RSS change 0 kB (same for 1 and 4) | - | PASS |
| 4 | N1: eigensolver note truthful | `skqd.exact` has no `v0`/`rng`/seed | `sector_reference(H, idx, k, dense_max)` has no seed argument; `eigsh(h, k=kk, which="SA", tol=1e-10)` and `eigsh(h, k=1, which="LA", tol=1e-8)` called with neither `v0` nor `rng`; `DENSE_MAX = 4000` (dense `eigh` below). scipy 1.18.1: `eigsh(..., v0=None, rng=None)` so the start vector is OS entropy. The note says exactly this plus the audit's 6e-14 / 1e-13 spreads | - | PASS |
| 5 | N2: sha256 of `data/references.json` | independent value | `c2137b99bdd118968f843e02480ee89df6358aea48a0db94e2d60da4a67f303f` recorded = my `hashlib` value | equality | PASS |
| 6 | N2: sha256 of producing script | independent value | `859b4f633c87383fb772417ae2e0eb2cd480c8a4fa1cf2bf2e16fe7d1c256c48` recorded = mine (key `five_encodings_skqd_v1/scripts/m1_references.py`) | equality | PASS |
| 7 | N2: dirty flags | present for study, package `src`, `data` | `git_dirty_study` true (tree dirty now), `git_dirty_package_src` false, `git_dirty_data` false, `package_commit` 1c95aafe, `provenance_errors` [] | - | PASS |
| 8 | N3: refusal + extra return fields | `orthonormality`, `leakage`, `deviation_by_point`, 2 points | present in the source and docstring; numeric values not re-measured (F1 not rerun) | - | PASS (code read; values unverified this run) |
| 9 | N5 git failure recorded | not "unknown", not hidden | with `paths.REPO` pointed to a non-repository: `git_commit`/`package_commit` = None, 5 error strings in `provenance_errors`, script status `FAIL` (`checks.provenance` false), rc 1 | - | PASS |
| 10 | N5 strict length | `ValueError` | `strict_abs_diffs([1,2,3],[1,2])` raises; whole script on a copy of `references.json` with one `energies` list cut to 5 raises `ValueError: length mismatch: 6 != 5` | - | PASS |
| 11 | N5 PASS logic, whole script on perturbed copies of `references.json` (stored $W$ + $2\cdot10^{-6}$) | FAIL | FAIL, rc 1, only `checks.W` false (max diff $W$ = $2.0\cdot10^{-6}$ against $10^{-6}$) | $10^{-6}$ | PASS |
| 12 | same, stored $\Delta t$ + $2\cdot10^{-8}$ | FAIL | FAIL, only `checks.dt` false ($2.0\cdot10^{-8}$ against $10^{-8}$) | $10^{-8}$ | PASS |
| 13 | same, stored dim + 1 | FAIL | FAIL, only `checks.dims` false, `all_dims_equal` false | - | PASS |
| 14 | `summarise()` on the 8 committed cells, one field perturbed (E to $2\cdot10^{-10}$, $m$ diff $10^{-6}$, $W$, $\Delta t$, dim) | FAIL each | FAIL for all 5; also FAIL for a provenance error, for a dropped stored cell, and for no stored cells | - | PASS |
| 15 | baseline whole script, unperturbed (temp output, STUDY `results/` untouched) | PASS | PASS, all 7 checks true; max $\lvert\Delta E\rvert$ = $2.6\cdot10^{-14}$, max $\lvert\Delta W\rvert$ = $5.0\cdot10^{-14}$, max $\lvert\Delta\Delta t\rvert$ = $2.5\cdot10^{-16}$, mass diff 0, 8 stored cells, dims equal | $10^{-10}$, $10^{-6}$, $10^{-8}$ | PASS |
| 16 | rerun vs committed `results/models/ks_references.json` (energies, $E_{\max}$, $W$, $\Delta t$, 12 cells) | $\le10^{-12}$ | 2x2 and 2x3 cells: 0.0 exactly; 2x4 cells: $1.8$, $2.7$, $2.8$, $3.9\,(\cdot10^{-14})$ (ARPACK entropy); max $3.9\cdot10^{-14}$ | $10^{-12}$ | PASS |
| 17 | N5 cache: mutate a returned copy (`data *= 3`, `g[0] *= 2`) | cache and later calls unchanged | `groups()` called again gives the original matrices bit for bit | - | PASS |
| 18 | N5 cache: mutate the cache itself | raises | all 18 buffers (data/indices/indptr of 6 groups) have `writeable=False`; `cached[0].data *= 2` raises `ValueError` | - | PASS |
| 19 | N5 cache vs package | no shared memory; package matrices untouched | `np.shares_memory` cache-vs-package hop matrices: False; package `hop[*].data` still writeable (not frozen by us); `Model(2).H(4,0.75)` vs `ks.model(2).H(4,0.75)` max diff 0.0 after the mutations | - | PASS |
| 20 | `ks.step` still correct after the change (frozen cache, no copy) | unit norm; equals dense `expm` product | norm $1.0000000000000002$; $\lVert \text{step} - \prod e^{-i\theta H_\gamma}\psi\rVert$ = $3.5\cdot10^{-16}$ (dense `scipy.linalg.expm`) | $10^{-12}$ | PASS |
| 21 | no tolerance loosened / no test weakened | only additions | `params.py`: `TOL_EXACT` unchanged, `TOL_W = 1e-6`, `TOL_DT = 1e-8` added = plan section 7 T2 values. `test_provenance_and_full_space.py`: +96/-0. `tests/acceptance` and `pytest.ini`: no change since the lock tag nor since 8b5fb9f4 | - | PASS (see note below on `test_skeleton.py`) |
| 22 | lock check (`git diff --name-only fenc-acceptance-v1 -- tests/acceptance pytest.ini`; `git ls-files --others --exclude-standard -- tests/acceptance`) | empty | empty, empty | - | PASS |
| 23 | vendor `sha256sum -c SHA256SUMS` | OK | OK | - | PASS |
| 24 | `git status --short -- src data` at repo root | empty | empty | - | PASS |

## Notes (not failures)

1. `tests/unit/test_skeleton.py` also differs from 8b5fb9f4 (3 lines removed, 3 added): the assertion that `get_codec("twelve", 2)` raises `NotImplementedError` became "all three codecs construct". This belongs to the concurrent step 2.3 (twelve codec, new `test_codec_twelve.py`), not to step 1.5; it is the expected consequence of implementing the stub, and no acceptance test was touched. The coordinator should attribute it to step 2.3, not 1.5. The only deletions in the whole test diff are these three lines.
2. N2 is only half done by design: the code now records hashes and dirty flags, but `results/models/ks_references.json` still holds the old provenance (parent commit 44571a3f, dirty, no hashes). The regeneration on a clean committed tree is a separate coordinator action; the current `git_dirty_study` is true because the tree is dirty. The script's PASS does not (and, per the audit, need not) depend on the dirty flags.
3. N3: the new return fields `orthonormality`, `leakage` and the per-point deviations were not re-measured here (F1 was not rerun, as instructed). The builder's F1 run (438.6 s) must be taken from the builder's log; the next full gate run of F1 will show the values.
4. The `next-num` helper returns 001 when called from the study folder; the number 005 was fixed by the caller.

## Verdict

PASS. 59 unit tests passed, 18 m1 non-slow acceptance tests passed, 0 failed, 0 pending in the checked set. No failure and no new failure against report 002/004.

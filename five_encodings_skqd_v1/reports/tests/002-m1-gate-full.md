# Tester report 002 -- M1 gate (mode full), steps 1.3-1.4 included

- Date: 2026-11-16
- Git commit (HEAD): 44571a3f (steps 1.3-1.4 are uncommitted: `src/fenc/ks.py` diff, `src/fenc/provenance.py`, `scripts/m1_references.py`, `results/`, two unit-test files)
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` (tag `fenc-acceptance-v1`), section 5 M1, section 7 T1-T3, section 9 lock check
- Mode: full (milestone M1; PENDING in m1 would count as FAIL -- there is none)
- Related: `reports/tests/001-m1-steps-1-1-1-2.md` (previous; 18 m1 non-slow + 29 unit PASS)
- Raw numbers (tester, scratch): `scratch/tester/check_refs.json`, `ks_references_rerun.json`, `fs_extra.json`, `fs_check_numbers.json`, `F1_run.log`; scripts next to them

## Commands

STUDY = `/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1`
```
source ~/miniforge3/etc/profile.d/conda.sh && conda activate coding
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1; unset FENC_SRC
PT="taskset -c 9-17 $STUDY/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe"
$PT -n 4 -m "not slow" -q -rA $STUDY/tests/acceptance/m1/test_ks_reference.py          # 18 passed, 14.3 s
$PT -n 1 -q -rA --durations=0 $STUDY/tests/acceptance/m1/test_ks_reference.py::test_M1_F1_full_space_route_at_2x2   # 1 passed, 246.6 s
$PT -n 4 -q $STUDY/tests/unit                                                           # 31 passed, 0.74 s
taskset -c 9-17 python $STUDY/scratch/tester/rerun_refs.py       # runs scripts/m1_references.py with OUT redirected to scratch/tester/
taskset -c 9-17 python -I $STUDY/scratch/tester/check_refs.py    # committed vs rerun vs stored vs independent eigensolve
taskset -c 9-17 python -I $STUDY/scratch/tester/fs_check_numbers.py   # full_space_check(2) returned dict
taskset -c 9-17 python -I $STUDY/scratch/tester/fs_extra.py           # extra FullSpace checks (orthonormality, leakage, negative controls)
# repo root:
git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance
git status --short -- src data tests scripts
(cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c --quiet SHA256SUMS)
```
No slow-marked unit test exists (all 31 unit tests ran).

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| m1 acceptance, non-slow (R0, R1 x8, R2, G1 x3, S1 x2, K1 x3) | 18 pass | 18 passed | -- | PASS |
| `m1::F1_full_space_route_at_2x2` (slow) | pass | passed, 246.2 s | T1/T3 per test (1e-12) | PASS |
| m1 total | 19 pass, 0 fail, 0 pending | 19 / 0 / 0 | -- | PASS |
| unit tests `tests/unit` | all pass | 31 passed (was 29: -1 stub test, +3 new) | -- | PASS |
| lock check 1: `git diff --name-only fenc-acceptance-v1 -- tests/acceptance pytest.ini` | empty | empty | exact | PASS |
| lock check 2: untracked files in `tests/acceptance` | empty | empty | exact | PASS |
| `git status --short -- src data tests scripts` (repo root) | nothing new from this study | only ` M scripts/run_gate.py` (root `scripts/`, 1 line; already modified in the session-start git status, not a study file) | -- | PASS (note below) |
| vendor `sha256sum -c --quiet SHA256SUMS` | rc 0, silent | rc 0, silent | exact | PASS |
| vendor `__pycache__` absent | none | 10 `__pycache__` dirs exist, git-ignored (`.gitignore:1`), all `.pyc` mtimes 21:57-22:25, none after 23:00 (my runs began 23:05, run with `PYTHONDONTWRITEBYTECODE=1`); not covered by `SHA256SUMS` | -- | NOTE (not created by this test run) |
| reproducibility: rerun of `m1_references.py` vs committed `ks_references.json` (12 cells x 6 energies, emax, W, dt) | $\le 10^{-12}$ | max $5.3\cdot10^{-14}$ (2x4; ARPACK, `eigsh` without fixed `v0`); 2x2, 2x3 identical (0) | $10^{-12}$ | PASS |
| committed vs `data/references.json`, all 8 stored cells, 6 levels | $\le 10^{-10}$ | max $2.80\cdot10^{-14}$ (2x4, 2B=2); $W$ max $6.0\cdot10^{-14}$; $dt$ max $2.5\cdot10^{-16}$; all 8 dims equal | $10^{-10}$ | PASS |
| no stored number copied | diffs computed, nonzero at rounding level | script reads `references.json` only inside the `vs_stored` diff block; cells are filled from `ks.reference`; diffs are $1.1\cdot10^{-14}$ (2x3), $2.8\cdot10^{-14}$ (2x4), not 0; recomputed diff equals the stored `max_diff_energies` field in all 8 cells | -- | PASS |
| independent eigensolve (fresh `skqd.exact.Model`, dense `eigvalsh` for dim $<1500$, `eigsh` tol $10^{-13}$ otherwise) vs committed, all 12 cells incl. the 4 without stored values | $\le 10^{-10}$ | max $|\Delta E_{1..6}| = 4.97\cdot10^{-14}$, max $|\Delta E_{\max}| = 4.26\cdot10^{-14}$; $|dt-\pi/W| = 0$ | $10^{-10}$ | PASS |
| provenance block fields | commit, package commit, command, parameters, host, timestamp | `git_commit` 44571a3f, `git_dirty_study` true, `package_commit` 1c95aafe (last commit touching `src/`), `command`, `parameters` (lattices, points, sectors), `hostname` omnicommander, `timestamp_utc` 2026-11-17T04:09:53Z, python/numpy/scipy versions, `seeds` null | -- | PASS (note: `seeds` null although ARPACK start vector is random, see notes) |
| summary block | 12 cells, 8 with stored, status PASS | 12 / 8 / `PASS`, tolerance 1e-10, all dims equal | -- | PASS |
| `full_space_check(2)` returned values (direct call, 241 s) | dim 82; sectors 2/20/38/20/2; max_gauss $\le10^{-12}$; dev $\le10^{-12}$ | dim_kernel 82; `{-4:2,-2:20,0:38,2:20,4:2}`; max_gauss 0.0; max_term_deviation $3.55\cdot10^{-15}$; full space 160000; $(g^2,m)=(4,0.75)$ | $10^{-12}$ | PASS |
| `full_space_check` non-tautology: fresh route `FullSpace.hamiltonian(g2,m)` (links/psi operator algebra on the 160000-dim space) projected by $D^\dagger H_\mathrm{full} D$ vs `Model.H` (dressed-site builder) | independent construction | different code paths: `FullSpace.hamiltonian`/`embed_dressed` vs `HamiltonianBuilder`; no shared matrix | -- | PASS |
| extra: $\lVert D^\dagger D - 1\rVert_\infty$ (82 embedded states) | $\le10^{-12}$ | $4.4\cdot10^{-16}$ | $10^{-12}$ | PASS |
| extra: leakage $\lVert H_\mathrm{full}D - D(D^\dagger H_\mathrm{full}D)\rVert_\infty$ (is span(D) invariant? the projected deviation alone cannot show this) | $\le10^{-12}$ | $8.9\cdot10^{-16}$ | $10^{-12}$ | PASS |
| extra: negative controls, $\max\lvert D^\dagger H_\mathrm{full}D - H_\mathrm{dressed}(\text{wrong})\rvert$ | $\gg 10^{-12}$ | $m+0.01$: 0.040; $g^2+0.1$: 0.150; hopping sign flipped: 1.414 | $>10^{-6}$ | PASS (the check detects wrong mass, coupling and hopping sign) |
| extra: $H_\mathrm{full}=H_\mathrm{full}^\dagger$ | 0 | 0.0 | $10^{-12}$ | PASS |
| exception handling in new code | none silent | `ks.py` new code has no `except`; `provenance._git` catches `CalledProcessError`/`FileNotFoundError` and returns `"unknown"` (provenance only, not numerical; the field would visibly read "unknown") | -- | PASS (note) |
| hard-coded expected numbers in new code | none | none: 82, 38, etc. appear only in the acceptance test; `full_space_check` computes all quantities; `g2,m` from `POINTS` | -- | PASS |
| removed unit test `test_full_space_check_is_a_stub` | legitimate (function now implemented) | it asserted `NotImplementedError` from `full_space_check(2)`, which is no longer true; behaviour is covered by acceptance F1 (locked, unchanged) plus the new unit test `test_full_space_check_signature`; no tolerance, skip or xfail changed; acceptance diff vs tag is empty | -- | PASS |

## Failures

None.

## Notes (not failures)

1. `test_full_space_check_signature` only checks the signature (`["Lx"]`); the unit suite does not run `full_space_check`. The behaviour is tested only by the slow acceptance F1 (4 min here; the plan estimated about 7 min / 406 s). Gate runs must therefore include F1.
2. `full_space_check` compares the projection $D^\dagger H_\mathrm{full}D$ only; leakage out of span(D) is not part of the return value. My extra check shows it is $8.9\cdot10^{-16}$, and the 82 columns span the 82-dimensional Gauss kernel (orthonormal, annihilated by all $G_a(x)$), so nothing is missed. Optional improvement for the builder: add the leakage number to the returned dict.
3. `max_gauss` is exactly 0.0 (the dressed states are exact singlets, entries are exact zeros in floating point) -- plausible, not suspicious, but note it is a bit-exact zero against the $10^{-12}$ bound.
4. `provenance` records `"seeds": null`, but `skqd.exact` uses `scipy.sparse.linalg.eigsh` (random start vector) above `DENSE_MAX`; the 2x4 cells therefore reproduce only to $\approx5\cdot10^{-14}$, not bit-exactly. Well within the $10^{-12}$ target, but "seed" is not formally recorded.
5. `git_dirty_study` is true in the committed JSON because the file was written before the commit; after the commit of steps 1.3-1.4 the JSON will say dirty with the parent commit 44571a3f -- the json's `git_commit` is the parent, not the commit that contains it. Cosmetic.
6. Vendor `__pycache__` dirs (git-ignored, mtimes before this test run) were created by an earlier run (guess: the builder without `PYTHONDONTWRITEBYTECODE`). `sha256sum -c` still passes, so no vendored source changed. The coordinator may delete them before the commit; I did not (rule: no edits outside the report and `scratch/tester/`).
7. ` M scripts/run_gate.py` at repo root is a one-line change pre-existing at session start (planner/routing edits listed in the opening git status), not part of this study. The coordinator should not stage it with the study commit (add-only rule).
8. Memory of F1 was not measured (plan budget < 4 GB); wall 246 s on cores 9-17 with a second 4-core job running.

## Verdict

PASS. M1 acceptance 19/19 (18 non-slow + slow F1), unit 31/31, lock check clean (both commands print nothing), vendor checksum clean, reference JSON reproducible to $5.3\cdot10^{-14}$ and equal to `data/references.json` to $2.8\cdot10^{-14}$ on all 8 stored cells ($\le10^{-10}$ required), independent eigensolve agrees on all 12 cells to $5\cdot10^{-14}$, `full_space_check` is a genuine second route (negative controls give 0.04-1.4, leakage and orthonormality $<10^{-15}$). 0 failed, 0 pending, 0 new failures.

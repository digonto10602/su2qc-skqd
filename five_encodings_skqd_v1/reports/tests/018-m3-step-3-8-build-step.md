# Tester report 018 -- M3 step 3.8, `build_step` for twelve, spinnet, lsh (mode step)

- Date: 2026-11-17
- Git commit: HEAD = 8d5b54c6; step 3.8 files are **uncommitted** on top (modified `src/fenc/terms/{__init__,twelve,spinnet,lsh}.py`, `tests/unit/test_skeleton.py`, `tests/unit/test_terms_lsh.py`; new `tests/unit/test_steps.py`). The concurrent step-3.9 files (`scripts/m3_counts.py`, `tests/unit/test_m3_counts_script.py`) were not judged.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 4.3, section 5 step 3.8, section 7 T3, T7
- Related reports: 013 (spinnet terms), 015/016 (twelve), 017 (lsh circuits)

## Verdict: PASS

(0 failed, 0 pending in m3, 0 new failures. One unrelated flake of the concurrent builder's file, see "Problems".)

## Commands (from `five_encodings_skqd_v1/`, env `coding`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset; `S=$PWD`, `PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe`)
```
taskset -c 9-12  $PS -n 2 -q $S/tests/acceptance/m3                      # 125 passed in 80.5 s (non-slow + slow, incl. 2x4)
taskset -c 9-12  $PS -n 2 -v $S/tests/acceptance/m3/test_circuits.py -k "S1 or N1"   # 12 passed (9 S1 + 3 N1)
taskset -c 9-12  $PS -n 2 -q $S/tests/unit --ignore=$S/tests/unit/test_m3_counts_script.py   # 246 passed
taskset -c 9-12  $PS -q $S/tests/unit/test_steps.py $S/tests/unit/test_skeleton.py $S/tests/unit/test_terms_lsh.py   # 42 passed
taskset -c 9-12  $PS -n 2 -q $S/tests/acceptance/m1 -m "not slow"        # 18 passed
taskset -c 9-12  $PS -n 2 -q $S/tests/acceptance/m2 -m "not slow"        # 43 passed
PER_JOB_MEM=6G  taskset -c 13-17 $S/vendor/su2qc-encoding-0eb4b72/tools/run-capped python scratch/tester/step_018.py 2    # 20 s
PER_JOB_MEM=8G  ... step_018.py 3     # 99 s
PER_JOB_MEM=12G ... step_018.py 4     # 235 s (all 11 + 4 references)
python scratch/tester/step_018_counts.py
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                  # empty
(vendor) sha256sum -c SHA256SUMS      # 287 OK, 0 not OK
~/.claude/bin/acceptance-check        # "FAIL: tests/acceptance/ does not exist": tool does not fit this subfolder (STATUS "Lock tools"); the git commands above are the lock check
```
Raw numbers: `scratch/tester/018/step_018_2x{2,3,4}.json`, `step_018_counts.json`, logs next to them, `m3_full.txt`. Seeds: none (deterministic; references from `skqd.krylov.references`). Machine: i7-8750H, cores 9-17.

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| m3 full suite (non-slow + slow) | all green | 125 passed, 0 failed, 0 pending (collected 125) | -- | PASS |
| `S1` coarse step vs package, 9 rows (2x2, 2x3, 2x4 slow; 3 encodings) | pass | 9 passed | `TOL_EXACT` 1e-10 | PASS |
| `N1` logical counts = vendored lowering (3) | pass | 3 passed | exact | PASS |
| unit tests (without the concurrent `test_m3_counts_script.py`) | green | 246 passed | -- | PASS |
| m1 non-slow / m2 non-slow | green | 18 / 43 passed | -- | PASS |
| Independent (A): one step of angle $k\Delta t$ on every encoded reference ($\ket{\rm ref}$ of `skqd.krylov.references`, B=0: 5 refs at 2x2, B=1: 2) vs `encode(fenc.ks.step(...))`; own loop with `fenc.sim.apply`, **no phase removed**, both points $(g^2,m)=(4,.75),(2,.375)$, $k=1..4$ at 2x2/2x3, $k=1$ at 2x4 (all 11 + 4 refs) | $\le 10^{-10}$ | max err (twelve / spinnet / lsh): 2x2 1.1e-13 / 1.0e-14 / 1.2e-14; 2x3 2.1e-13 / 2.9e-14 / 3.3e-14; 2x4 2.6e-13 / 6.6e-14 / 7.2e-14 | 1e-10 | PASS |
| (B) $k$ repeated steps of angle $\Delta t$ vs $k$-fold `ks.step`, $k=1..4$ (2x2, 2x3) | $\le 10^{-10}$ | max err: 2x2 4.2e-13 / 1.9e-14 / 2.9e-14; 2x3 7.6e-13 / 1.1e-13 / 1.2e-13 (twelve / spinnet / lsh), error grows linearly with $k$ | 1e-10 | PASS |
| Leakage: weight outside the code space (union of supports of `encode(b)` over the whole basis) + dirty-ancilla slack | $\le 10^{-10}$ | max 2x2: 1.1e-12 (twelve), 5.9e-14, 5.9e-14; 2x3: 7.5e-12, 3.5e-13, 3.5e-13; 2x4 (k=1): 5.4e-13, 3.8e-14, 4.1e-14. Max $\lvert\lVert\psi\rVert-1\rvert$ in (A): 2.6e-12 (2x4 twelve) | 1e-10 | PASS |
| Neg. control: reversed term order (LSH: T, reversed middle, T$^\dagger$), $\theta=\Delta t$, point 0, B=0 and 1 | err $\gg10^{-3}$ | 2x2: 0.263 / 0.344 (B=0/1), identical for the three encodings; 2x3: 0.147 / 0.181 | 1e-3 | PASS |
| Neg. control: plaquette 0 dropped | err $\gg10^{-3}$ | 2x2: 0.0586 / 0.0797; 2x3: 0.0386 / 0.0461 (all 3 encodings) | 1e-3 | PASS |
| Neg. control: LSH final T$^\dagger$ omitted | outside the LSH code space | 2x2 and 2x3, B=0 and 1: leakage (weight outside LSH codewords) exactly 1.000, err 1.414 | -- | PASS |
| Order = `skqd.krylov.apply_groups` order | same | `term_sequence(Lx)` equals `['diag', hop0..hop(n_l-1), plaq0..]` = key order of `Terms.groups` = `fenc.ks.group_names`; `fenc.ks.step` is `apply_groups` (first group first). Matrices: $\max\lvert G_\gamma - H_\gamma^{\rm package}\rvert = 0$ | exact | PASS |
| One group = one link / plaquette | $n=1+n_{\rm links}+n_{\rm plaq}$ | 6 = 1+4+1 (2x2), 10 = 1+7+2 (2x3), 14 = 1+10+3 (2x4); `step[i].meta (kind,index)` equals the sequence (unit test and acceptance S1) | exact | PASS |
| CX per step, $\theta=0.3$, $g^2=4$, `fenc.counts.logical` | twelve 2486/4428/6370; spinnet 298/1756/4370; lsh 370/1918/4622 | identical in all 9 cells | exact | PASS |
| lsh = spinnet + $2\,T$(full) | holds | 370 = 298 + 2*36; 1918 = 1756 + 2*81; 4622 = 4370 + 2*126; $T$ and $T^\dagger$ equal; middle terms equal the spinnet terms one by one | exact | PASS |
| Wires per circuit | $\le62$ | max 34 / 17 / 17 (2x2), 34 / 21 / 24 (2x3), 34 / 25 / 36 (2x4) (twelve / spinnet / lsh) | 62 | PASS |
| Lock: acceptance + `pytest.ini` vs tag `fenc-acceptance-v1`; untracked files in acceptance | empty | empty; empty | -- | PASS |
| Vendor `sha256sum -c SHA256SUMS` | all OK | 287 OK, 0 not OK; `git status` of vendor empty | -- | PASS |

### Edits to existing tests (legitimate?)
`tests/unit/test_skeleton.py`: removed only the loop asserting `build_step` raises `NotImplementedError` for the three encodings (stubs now implemented; replaced by a comment); the compressed-variant checks stay. `tests/unit/test_terms_lsh.py`: test renamed `test_only_the_general_variant_exists`; the `lsh.build_step(2, 0.1, 4.0)` raises-check replaced by `lsh.build_step(..., variant="compressed")` raising `NotImplementedError`, the compressed `build_term` check unchanged. Nothing weakened; the new behaviour is tested in the new `tests/unit/test_steps.py` (term sequence = group order, per-term circuits equal `build_term`, CX sums, LSH T/T$^\dagger$ ends). Both edits legitimate. Neither touches `tests/acceptance/`.

### Code review (step 3.8 diff)
No hard-coded expected numbers or angles (the angle is a parameter; the expected counts above exist only in my script). No `try`/`except` added (the one in `spinnet.py` line 34 is old and re-raises `AssertionError`). `term_sequence` raises `ValueError` on an unknown group name. `lsh.build_step` raises `NotImplementedError` for a compressed variant and maps data qubits through `T.meta["spin_wire"]` (no silent fallback). Wires $\le62$ (table).

## Problems / notes
- `tests/unit/test_m3_counts_script.py::test_assemble_shares_ancillas_and_timed_cz_reports_timeout` (the concurrent builder's untracked step-3.9 file, written 01:20) failed once in the full-unit run with `-n 2` (135 s), then passed in an isolated run (4 passed). Not a step-3.8 file; flagged as a guess: a timing-dependent test of an in-progress 3.9 script (CPU contention with my parallel jobs). Re-check at step 3.9.
- `acceptance-check` does not apply to this subfolder (known, see STATUS); the git lock commands are empty.
- `graphify affected "build_step()"` gave "no unique node match"; I used the callers via the tests instead (S1, N1, test_steps).

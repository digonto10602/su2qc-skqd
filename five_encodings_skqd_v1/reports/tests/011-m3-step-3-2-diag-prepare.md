# Tester report 011 -- M3 step 3.2, diagonal terms and reference preparation (twelve, spinnet) (mode step)

- Date: 2026-11-17
- Git commit (HEAD): cf6bb936 (HEAD moved from 7ca13a1f during the run; the step-3.2 files are still **uncommitted**: `src/fenc/terms/{ir_qiskit,spinnet,twelve}.py`, `tests/unit/test_terms_diag_prepare.py`, `tests/unit/test_skeleton.py` (edited), `scratch/builder/prep_cx.py`). Concurrent, not judged: provenance files, `terms/spinnet_wrap.py` / `test_spinnet_wrap.py`.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` sections 3.1-3.2, 4.3, 5 step 3.2, 7 T7; `docs/METHODS.md` sections 3, 8.
- Related reports: 009 (step 3.1; item-3 note on the locked helper's slack accounting), 010 (M2 gate, concurrent).

## Verdict: PASS

## Commands (from `five_encodings_skqd_v1/`; `taskset -c 9-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, conda env `coding`)
```
S=$PWD; PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$S/tests/acceptance/m3/test_circuits.py
taskset -c 9-17 $PS -n 4 -q "$T::test_M3_T1_term_exact_on_the_local_cover[2x{2,3,4}-diag0-{twelve,spinnet}]" "$T::test_M3_P1_reference_preparation[{2,3,4}-{twelve,spinnet}]"   # 12 ids, explicit
taskset -c 9-17 $PS -n 4 $S/tests/unit -q                           # 165 passed
taskset -c 9-17 $PS -n 3 $S/tests/acceptance/m1 -q -m "not slow"   # 18 passed
taskset -c 9-17 $PS -n 3 $S/tests/acceptance/m2 -q -m "not slow"   # 43 passed
taskset -c 9-17 $PS -n 4 $S/tests/acceptance/m3 -q -m "not slow" --tb=line   # 10 passed, 70 failed (all NotImplementedError)
python scratch/tester/diag_prepare_011.py     # items 2a, 2b, 2c (seeds 11_000_000 + 10*Lx + point)
python scratch/tester/review_011.py           # item 3 (gate sets, wires, ZYZ; seed 11_100_000)
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # empty
(vendor) sha256sum -c SHA256SUMS                                                                                                      # 287 OK
```
Raw numbers: `scratch/tester/diag_prepare_011.json`, `review_011.json`.

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| T1 `diag0` 2x2, 2x3, 2x4 (slow) x {twelve, spinnet} (6 ids) | pass | 6 passed | `TOL_EXACT` 1e-10 | PASS |
| P1 reference preparation 2x2, 2x3, 2x4 x {twelve, spinnet} (6 ids) | pass | 6 passed (12/12 explicit ids in 24 s) | 1e-10 | PASS |
| unit tests, whole `tests/unit` | green | 165 passed | all | PASS |
| `test_skeleton.py` edit legitimate | only the stubs that are now implemented removed (diag, prepare for twelve/spinnet); every other stub check kept, new checks added | diff: the former `diag`/`prepare` `NotImplementedError` checks for all three encodings replaced by: `build_step`, `hop`, `plaq` still raise for all three; `diag` with `variant="compressed"` raises for twelve and spinnet; `lsh` diag and `build_prepare("lsh")` still raise; bad kind still `ValueError`. No assertion weakened | n/a | PASS |
| acceptance m1 non-slow | green | 18 passed | all | PASS |
| acceptance m2 non-slow | green | 43 passed | all | PASS |
| acceptance m3 non-slow | other failures only NotImplementedError | 80 collected: 10 passed (diag0 and P1 of twelve, spinnet at 2x2, 2x3; P1 at 2x4 -- see note), 70 failed; 140 `NotImplementedError` lines, 0 of any other error type. The failing diag/P1 rows are exactly the three `lsh` ones (2x2, 2x3 diag; P1 2, 3, 4) | n/a | PENDING 70 (no new failure) |
| 2a. diag circuit via `fenc.sim.apply` vs $e^{-i\theta H_{\rm diag}}$ ($H_{\rm diag}$ = diagonal of `fenc.ks.groups(Lx,g2,m)[0]`, mapped through `codec.encode`), both encodings, 2x2 / 2x3 (all 82 / 1727 basis states), 2x4 (seeded 4000 of 37165), both points, $\theta=\Delta t$ and a seeded random $\theta$ (24 rows) | $\le10^{-10}$ | max column error (including slack) **1.8e-15** with NO global phase removed; 1.7e-15 after the best single global phase; max slack 0.0 | 1e-10 | PASS |
| 2b. negative control: reference built with mass sign flipped ($m\to-m$) | $\gg10^{-3}$ | min over the 12 rows 0.80 (up to 1.34); 0.82 after global-phase removal | 1e-3 | PASS |
| 2b. negative control: reference built with $g^2\to g^2+0.1$ | $\gg10^{-3}$ | min 2.3e-2 (strict), 1.2e-2 after global-phase removal | 1e-3 | PASS |
| 2b. negative control: circuit built at $1.5\theta$ | $\gg10^{-3}$ | min 0.55 (strict), 0.35 after global phase | 1e-3 | PASS |
| 2c. preparation: 66 references (twelve and spinnet, 2x2: 7, 2x3: 11, 2x4: 15, summed over B=0 and B=1) vs `encode(b)` | overlap $\langle{\rm enc}|{\rm prep}\rangle=+1$ with sign | max $|\langle{\rm enc}|{\rm prep}\rangle-1|$ = 3.3e-16, min Re(overlap) = 0.9999999999999997, max $\lVert{\rm prep}-{\rm enc}\rVert_2$ = 1.9e-16 (twelve), exactly 0 (spinnet); **no global sign or phase is needed** (the preparation equals `encode(b)` itself) | 1e-12 | PASS |
| 2c. ancillas back to $|0\rangle$ | slack $\le10^{-12}$ | max slack 8.5e-16; `n_anc = 0` for every prepare and diag circuit | 1e-12 | PASS |
| 3. gate set of all diag and prepare circuits (both encodings, 2x2..2x4, both points, every reference), via `count_ops` | only x, z, h, s, sdg, rz, ry, p, cp, cx | used: p 228, ry 400, x 137, cx 264, cp 12; no `unitary`, no `mcx`/`ccx`, no composite instruction | exact | PASS |
| 3. wires | $\le62$ | max 26 (`num_qubits == len(qubits) + n_anc` asserted for every circuit) | 62 | PASS |
| 3. `ir_qiskit.zyz` / `to_qiskit` unitary rewrite incl. global phase | Operator equals U | 716 unitaries (grid over $\theta\in\{0,\pi,2\pi,10^{-9},\pi-10^{-9},3\}$, $\phi,\lambda$, global phase, plus 500 random with phase in $[-7,7]$): max $|\mathrm{Operator}-U|_{\max}$ = 9.7e-16 including the global phase; only rz/ry emitted | 1e-12 | PASS |
| 3. hard-coded expected numbers; silent excepts | none | none; `grep except\|try:` finds nothing in the three files. Constants are model coefficients (E = 3/4 per j = 1/2 link, giving $3g^2/8$), not expected results. Cosmetic: `spinnet.build_prepare` builds its factory with literal `4.0, 0.75`; the preparation does not depend on them (X on codeword bits) | n/a | PASS (note) |
| unsigned spinnet codec used for the spinnet diag | `DedupCodec` unit | agrees with sim to 1.7e-15 on all columns | n/a | PASS |
| lock check | prints nothing | nothing printed by either command | none | PASS |
| vendor sha256 | all OK | 287 OK, 0 failed | none | PASS |

## Notes
- The P1 test ids at 2x4 are not marked slow in the locked file; the m3 non-slow run therefore counts them in its 10 passes together with the 2x2/2x3 diag rows (diag 2x2 x2, 2x3 x2, P1 x6 = 10). The slow 2x4 diag rows (twelve, spinnet) were run by explicit id: both pass.
- Diag check for 2x4 used a seeded subset (4000 of 37165 basis states) because the full set is not needed for a diagonal circuit and costs minutes; for 2x2 and 2x3 the whole space was checked.
- The diag circuit of both encodings matches $e^{-i\theta H_{\rm diag}}$ strictly (zero global phase), a stronger statement than the one-global-phase allowance of T1/T2.
- The negative control with $g^2+0.1$ is weaker numerically than the others (1.2e-2 to 6e-2) but still $\ge 10^2\times$ the $10^{-4}$ scale and $\ge 10\times$ the 1e-3 threshold.
- The working tree moved during the run (HEAD 7ca13a1f to cf6bb936; new concurrent files `terms/spinnet_wrap.py`, `tests/unit/test_spinnet_wrap.py`, `scratch/builder/wrap_*.py`); the unit-test count 165 includes them and all were green when run.
- Item 3 of report 009 (locked helper does not merge dirty-ancilla outputs before squaring) is irrelevant here: `n_anc = 0` for every circuit of this step, so slack is zero by construction and measured at $\le 8.5\times10^{-16}$.

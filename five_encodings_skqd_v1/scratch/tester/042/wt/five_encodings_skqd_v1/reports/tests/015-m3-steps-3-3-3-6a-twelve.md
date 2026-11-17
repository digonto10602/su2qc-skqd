# Tester report 015 -- M3 steps 3.3 (twelve plaquette) and 3.6a (twelve hopping) (mode step)

- Date: 2026-11-17
- Git commit (HEAD): 3140a5e3 (the step files are **uncommitted**: `src/fenc/terms/twelve.py` (edited), `tests/unit/test_terms_twelve_plaq.py`, `tests/unit/test_terms_twelve_hop.py`, `scratch/builder2/`). Concurrent, not judged: terms/spinnet*, tester 013, benchmark 002.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` sections 3.1, 4.3, 5 (steps 3.3, 3.6a), 7 (T7-T9), 8 (items 3, 6, 7, 10); METHODS sections 3, 4, 8, 9; research R001 section a (twelve).
- Related reports: 009 (locked-helper slack note), 011 (step 3.2, same method for diag/prepare), 013 (spinnet, concurrent), benchmark 002 (concurrent).

## Verdict: PASS

## Commands (from `five_encodings_skqd_v1/`, `taskset -c 9-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, conda env `coding`; `S=$PWD`, `PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe`, `T=$S/tests/acceptance/m3/test_circuits.py`)
```
taskset -c 9-17 $PS -n 2 -v "$T" -k "twelve or N2" -m "slow or not slow" --tb=line      # 43 selected: 40 passed, 3 failed (S1 twelve, NotImplementedError)
taskset -c 9-17 $PS -n 2 $S/tests/unit -q                                              # 204 passed
taskset -c 9-17 $PS -n 2 $S/tests/acceptance/m1 -q -m "not slow"                       # 18 passed
taskset -c 9-17 $PS -n 2 $S/tests/acceptance/m2 -q -m "not slow"                       # 43 passed
taskset -c 9-17 $PS -n 2 $S/tests/acceptance/m3 -q -m "not slow" --tb=line             # 50 passed, 30 failed (all NotImplementedError)
PER_JOB_MEM=6G taskset -c 9-17 vendor/su2qc-encoding-0eb4b72/tools/run-capped python scratch/tester/twelve_015.py   # items 2-4, 6 min
PER_JOB_MEM=4G taskset -c 9-17 python scratch/tester/twelve_015_noslack.py            # same, 2x3 only, simulator slack removed
taskset -c 9-17 python scratch/tester/twelve_015_review.py                            # item 5
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # empty
(vendor) sha256sum -c SHA256SUMS                                                                                                      # 287 OK, 0 not OK
(repo root) ~/.claude/bin/acceptance-check                                                                                           # "FAIL: tests/acceptance/ does not exist" -- see Notes
```
Raw numbers: `scratch/tester/twelve_015.json` (log `twelve_015.log`), `twelve_015_noslack.json`, `twelve_015_review.json`, `t015_*.log`. Seeds: sampling `np.random.default_rng(15_000_000 + 100 Lx + 10 point + sector)`, controls `15_999_000`. Script prints commit 3140a5e3 into the JSON.

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| `M3_T1[2x{2,3,4}-hop*-twelve]` (4 + 7 + 10 = 21 rows, incl. slow 2x4) | pass | 21 passed | `TOL_EXACT` 1e-10 | PASS |
| `M3_T1[2x{2,3,4}-plaq*-twelve]` (1 + 2 + 3 = 6 rows) | pass | 6 passed | 1e-10 | PASS |
| `M3_T1[2x*-diag0-twelve]` (3 rows, from step 3.2) | pass | 3 passed | 1e-10 | PASS |
| `M3_T2[2-twelve]`, `[3-twelve]` | pass | 2 passed | 1e-10 | PASS |
| `M3_T3_negative_controls[twelve]` | pass | passed | controls >= 1e-3 | PASS |
| `M3_N2_twelve_plaquette_is_the_vendored_general_circuit[2,3]` | pass | 2 passed (294 CX / 6 rot / 312 T / 22 ancillas on every plaquette) | exact | PASS |
| `M3_N3_cz_all_to_all...[twelve]`, `M3_N1_logical_counts...[twelve]` | pass | both passed | exact | PASS |
| `M3_P1[2,3,4-twelve]` (step 3.2) | pass | 3 passed | 1e-10 | PASS |
| `M3_S1[2,3,4-...-twelve]` (3 rows) | PENDING (build_step is step 3.8) | 3 failed, `NotImplementedError: twelve step: plan 002 step 3.8` | n/a | PENDING 3 |
| unit tests, whole `tests/unit` | green | 204 passed | all | PASS |
| acceptance m1 non-slow | green | 18 passed | all | PASS |
| acceptance m2 non-slow | green | 43 passed | all | PASS |
| acceptance m3 non-slow, whole file | only NotImplementedError failures | 50 passed, 30 failed; 60 error lines, all `NotImplementedError`, none of another type; failures: 26 `lsh` rows + 4 S1 rows (2x2, 2x3 for twelve and spinnet) | n/a | PENDING 30 (no new failure) |

### 2. Independent physics check (own script `scratch/tester/twelve_015.py`)

Method: for every hop link and plaquette, $\theta=\Delta t$ of the sector (`fenc.ks.reference`), $H_{\rm term}$ from `fenc.ks.groups(Lx,g2,m)`, exact reference $\sum_{b'}[e^{-i\theta H}]_{b'b}\,|{\rm enc}(b')\rangle$ by `scipy.sparse.linalg.expm_multiply` then `codec.encode`; circuit applied to `encode(b)` by `fenc.sim.apply` (merge-first slack). The error per column is $\lVert{\rm out}_c-{\rm ref}_c\rVert_2+{\rm slack}_c$; "strict" removes no phase, "global" removes one phase over all columns (the locked measure). Both points $(g^2,m)=(4,0.75),(2,0.375)$, both sectors $B=0,1$. 2x2 and 2x3: **every** basis state of the sector (82 and 1727 states in total; a strict superset of the full local cover; the own-computed cover is always contained in the columns, `cover_in_columns` true for all 108 rows). 2x4: the full own-computed local cover plus seeded random labels, 1500-1815 columns per (term, sector, point).

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| 2x2 hop (16 rows = 4 links x 2 points x 2 sectors), columns 20 or 38 | err $\le10^{-10}$ | max strict 4.2e-14, max global 4.2e-14, max slack 1.2e-14 | 1e-10 | PASS |
| 2x2 plaq (4 rows) | same | max 3.1e-14, slack 2.0e-14 | 1e-10 | PASS |
| 2x3 hop (28 rows = 7 links x 4), columns 426 (B=1) / 677 (B=0), whole sectors | same | max strict 7.8e-14, global 7.8e-14, slack 6.3e-14 | 1e-10 | PASS |
| 2x3 plaq (8 rows), whole sectors | same | max 1.2e-13, slack 1.1e-13 | 1e-10 | PASS |
| 2x3, simulator pruning slack removed (pure distance of surviving amplitudes), 36 rows | same | hop max 1.7e-14, plaq max 1.2e-14 (strict = global) | 1e-10 | PASS |
| 2x4 hop (40 rows = 10 links x 4), 1500-1815 columns incl. full cover | same | max strict 3.5e-13, global 3.5e-13, slack 3.4e-13 | 1e-10 | PASS |
| 2x4 plaq (12 rows) | same | max 6.1e-13, slack 6.0e-13 | 1e-10 | PASS |
| ancilla slack (dirty ancilla, plaquette) | tiny | included in the above; max slack 5.95e-13 (it is the simulator's certified pruning bound, the real distance is smaller: 1.2e-14 at 2x3) | 1e-10 | PASS |
| no global phase needed | strict = global | strict and global agree to $<2\cdot10^{-5}\times$ the error everywhere; the circuits equal $e^{-i\theta H}$ exactly, not up to a phase | n/a | PASS |

Negative controls (2x3, $g^2=4$, $\theta=\Delta t(B=0)$, own 500 random labels plus the full cover of each term from both sectors; 7 links, 2 plaquettes):

| control | expected | got | tolerance | result |
|---|---|---|---|---|
| baseline (real circuits) | $\le10^{-10}$ | max 7.2e-14 (hop), 1.2e-13 (plaq) | 1e-10 | PASS |
| hop without the CZ string $C$ -- the 4 x-links (one site between: 2 mode qubits) | must fail | err 0.3116 on every x-link (all 4) | $>10^{-3}$ | PASS (detected) |
| same without $C$ on the 3 y-links (no site between) | must still pass (sanity: C is inert there) | 7.2e-14 | 1e-10 | PASS |
| $\eta\to-\eta$ (all 7 links) | must fail | 0.3116 on all 7 | $>10^{-3}$ | PASS (detected) |
| $\eta\to1$ on x-links ($i\to1$; y-links unchanged) | must fail on x only | 0.2203 on the 4 x-links, 5e-14 on the 3 unchanged y-links | $>10^{-3}$ | PASS |
| circuit at $-\theta$ / $1.5\theta$ | must fail | 0.3116 / 0.0782 on all 7 hop links | $>10^{-3}$ | PASS |
| plaquette $\beta=\theta/(2g^2)$ (correct) | pass | 1.1e-13 | 1e-10 | PASS |
| plaquette $\beta=\theta/g^2$ (Paulo normalisation, factor 2) | must fail | 0.0391 (both plaquettes) | $>10^{-3}$ | PASS (detected) |
| plaquette $\beta=\theta/(4g^2)$ | must fail | 0.0196 | $>10^{-3}$ | PASS (detected) |
| plaquette $\beta=-\theta/(2g^2)$ | must fail | 0.0782 | $>10^{-3}$ | PASS (detected) |

### 3. Plaquette = vendored circuit gate for gate

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| instruction list (name, wire indices, float params) of `build_term("twelve","plaq",p,...)` vs `c12.build_UB(theta/(2 g^2))`, 2x2, 2x3, 2x4 (all plaquettes), $(g^2,\theta)\in\{(4,.2),(2,.37),(4,0)\}$ = 18 circuits, 233 instructions each at minimum | identical | 18 / 18 identical, global phase equal | exact | PASS |
| same list vs `build_UB(theta/g^2)` | differs for $\theta\ne0$ | identical in 0 of 12 circuits with $\theta\ne0$ (identical only at $\theta=0$, trivially) | exact | PASS |
| rotation angles of the three `crx` | $-4\beta,-2\beta,-\beta$ with $\beta=\theta/(2g^2)$ | verified by unit test `test_plaq_angle_is_theta_over_two_g2`, and by the 0.039 failure of the $\theta/g^2$ control above | exact | PASS |

### 4. Counts via `fenc.counts.logical`

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| plaquette CX / rotations / fixed T / ancillas / wires | 294 / 6 / 312 / 22 (vendored `results/twelve/UB.json`) / 34 | 294 / 6 / 312 / depth 292 / qubits 34 (every plaquette, 2x2-2x4); `N2` and the unit test compare with `UB.json` | exact | PASS |
| hop CX, y-link (no site between) | 1158 | 1158 (2x2: 2 links, 2x3: 3, 2x4: 4) | exact | PASS |
| hop CX, x-link (one site = 2 mode qubits between, 8 CZ in the sandwich) | 1166 | 1166 (2, 4, 6 links); = 1158 + 8 | exact | PASS |
| sum of hop CX per step 2x2 / 2x3 / 2x4 | 4648 / 8138 / 11628 | 4648 / 8138 / 11628 (recomputed from the per-link counts). Note: this sum is hops only; diag has 0 CX; with the plaquettes (294 each, 1/2/3 plaquettes) the whole step is 4942 / 8726 / 12510 | exact | PASS |

### 5. Code review of `src/fenc/terms/twelve.py` (hop, plaq part) and the two unit-test files

| check | expected | got | result |
|---|---|---|---|
| gate set, 216 circuits (hop + plaq, 2x2-2x4, $g^2\in\{4,2\}$, $\theta\in\{0,0.11,-0.5,2.9\}$) | subset of the METHODS section 3 basis; no `unitary`, `mcx`, `c3x`, `c4x`, measure, reset | used: cx, ry, rz, cz, p, rccx, ccx, x, h, s, sdg, t, tdg, z, crx; `bad = []` | PASS |
| wires | $\le62$ | max 34 (plaquette: 12 data + 22 ancillas); `len(qubits)+n_anc == num_qubits`, distinct, `< n_qubits` asserted for all 216 | PASS |
| `fixed` angle mode of `structured_term_gates` (plan section 8 item 10) | not used | `_hop_local_gates` calls `structured_term_gates(fake_model, K, support, theta, codec=...)` with the default `angle_mode="exact"`; no `fixed`, no `angle_mode` text in the file | PASS |
| hard-coded expected numbers | none | none; the 80 local codes and $K$ are built from `su2plaq.encodings.twelve.TwelveQubit.LINK_CODE`, `paulo_U`, `skqd.fermions`; no stored CX counts or angles in `src` | PASS |
| silent exceptions | none | `grep except|try:` finds nothing in `twelve.py` or `ir_qiskit.py`; errors raise (`AssertionError` for fewer than 12 vendored wires) | PASS |
| unit tests | meaningful, independent | `test_terms_twelve_hop.py` rebuilds $K$ by an independent kron construction and compares $e^{-i\theta K}$ on the 80 codes, checks unitarity, identity at $\theta=0$, no leakage; `test_terms_twelve_plaq.py` checks counts vs `UB.json`, angle, wiring. Not weakened by any assertion removal | PASS |
| lock check | prints nothing | nothing printed by either command | PASS |
| vendor sha256 | all OK | 287 OK, 0 not OK | PASS |

## Notes
- **`~/.claude/bin/acceptance-check` fails with "tests/acceptance/ does not exist"** when run at the repository root. This is the known limitation of this study (plan 002 section 8 item 11 and section 9; STATUS "Lock tools ... do not fit this subfolder"): the check looks for `tests/acceptance` at the top of the git repository. The study's own lock check (diff against tag `fenc-acceptance-v1` for `tests/acceptance` and `pytest.ini`, and untracked files under `tests/acceptance`) prints nothing, so the locked tests and pytest.ini are untouched. Treated as not applicable per the plan, not as a tamper failure; the coordinator should confirm this reading.
- The error values of the locked tests and of the independent runs are dominated by the vendored simulator's certified pruning bound ("slack"), not by a discrepancy: at 2x3 with the slack set to zero the pure distance is $\le1.7\times10^{-14}$ over 36 rows (whole sectors, both points). Margin to the $10^{-10}$ tolerance is $\ge 10^3\times$ even with the slack.
- The sum-per-step figures 4648 / 8138 / 11628 in the task brief are the hopping sums; including the plaquettes at 294 CX each the step totals are 4942 / 8726 / 12510 (the diagonal term has no CX).
- 2x4 sample size: the locked test uses a seeded subset of 400 labels (T8); this run used the full own-computed local cover plus random labels to 1500 per (term, sector, point), 12 and 40 rows, all exact.
- Cosmetic: `_hop_local_gates` is `functools.lru_cache(maxsize=None)` keyed on $(\eta,\theta)$; with many distinct $\theta$ values the cache grows (each entry is a gate list of order 1000 tuples). Not a correctness issue.
- Pending (not failures): `M3_S1[*-twelve]` x 3 (step 3.8) and all `lsh` rows of m3; 4 S1 rows of twelve/spinnet at 2x2/2x3 in the non-slow m3 run. 30 failing in the non-slow m3 run, all `NotImplementedError`; no new failure types vs report 011.

# Tester report 013 -- M3 steps 3.4 + 3.5, spin-network hopping and wrapped plaquette (mode step)

- Date: 2026-11-17
- Git commit (HEAD): 3140a5e3 (HEAD was d8588ef5 at the start and moved during the run; the step files `src/fenc/terms/spinnet.py`, `src/fenc/terms/spinnet_wrap.py` were **uncommitted** modifications, `tests/unit/test_spinnet_wrap.py` untracked; `tests/unit/test_terms_spinnet.py` is no longer listed by `git status` at the end, i.e. it was committed by someone during the run)
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` sections 3.2, 4.3, 5 steps 3.4-3.5, 7 T7-T8, 8 item 1, 10; `docs/METHODS.md` sections 5, 8; research `reports/research/001-ks-encodings-ladder.md` (spin network)
- Related reports: 009 (step 3.1, locked-helper note), 011 (step 3.2 diag/prepare), 010 (M2 gate); concurrent and not judged: builder B (`terms/twelve.py`, step 3.3), benchmarks/002, builder A (step 2.7, report 014)

## Verdict: PASS

## Commands (from `five_encodings_skqd_v1/`; `taskset -c 9-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, conda env `coding`)
```
S=$PWD; PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe; T=$S/tests/acceptance/m3/test_circuits.py
taskset -c 9-17 $PS -n 4 -q <38 explicit absolute ids: every spinnet id of T1 (2x2, 2x3, 2x4 diag/hop/plaq), T2, T3, P1, N1, N3>   # 38 passed in 56 s
taskset -c 9-17 $PS -n 4 $S/tests/unit -q                         # 204 passed
taskset -c 9-17 $PS -n 2 $S/tests/unit/{test_spinnet_wrap,test_terms_spinnet,test_skeleton}.py -q   # 41 passed
taskset -c 9-17 $PS -n 3 $S/tests/acceptance/m1 -q -m "not slow"  # 18 passed
taskset -c 9-17 $PS -n 3 $S/tests/acceptance/m2 -q -m "not slow"  # 43 passed
taskset -c 9-17 $PS -n 4 $S/tests/acceptance/m3 -q -m "not slow" --tb=line   # 50 passed, 30 failed (all NotImplementedError, 60 lines, 0 other error type)
python scratch/tester/spinnet_013.py 2,3                           # 52 s
PER_JOB_MEM=8G taskset -c 9-17 $S/vendor/su2qc-encoding-0eb4b72/tools/run-capped python scratch/tester/spinnet_013.py 4        # 129 s
PER_JOB_MEM=10G taskset -c 9-17 $S/vendor/su2qc-encoding-0eb4b72/tools/run-capped python scratch/tester/spinnet_013_extra.py   # ~12 min (first attempt without column chunking was OOM-killed at the 10G cap, my script's dense block, not the code under test)
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # empty
(vendor) sha256sum -c SHA256SUMS                                                                                                      # 287 OK, 0 not OK
```
Raw numbers: `scratch/tester/spinnet_013_23.json`, `spinnet_013_4.json`, `spinnet_013_extra.json`. Seeds: 13_000_000 + 100 Lx + 10 point (labels, theta), 13_500_000 + 100 Lx (controls), 13_900_000 (full 2x4).

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| Locked spinnet ids: T1 `diag0`, `hop*`, `plaq*` at 2x2, 2x3, 2x4 (slow rows included, 30 ids), T2 (2 ids), T3, P1 (3 ids), N1, N3 | all pass | 38 passed, 0 failed | `TOL_EXACT` 1e-10 | PASS |
| N1 `[spinnet]` | passes now | passed (not NotImplementedError) | exact | PASS |
| unit tests, whole `tests/unit` | green | 204 passed (includes builder B's concurrent twelve tests) | all | PASS |
| spinnet unit files (`test_spinnet_wrap`, `test_terms_spinnet`, `test_skeleton`) | green | 41 passed | all | PASS |
| acceptance m1 non-slow / m2 non-slow | green | 18 passed / 43 passed | all | PASS |
| acceptance m3 non-slow, other rows | pending only as NotImplementedError | 50 passed; 30 failed = 27 `lsh` ids (diag, hop, plaq, T2, T3, P1, N1, N3 of lsh), `S1` coarse-step for twelve, spinnet, lsh (2 non-slow each; the 2x4 row is slow); 60 `NotImplementedError` lines, no other error | n/a | PENDING 30 (no new failure; spinnet only S1) |
| `test_skeleton.py` edit legitimate | only the stubs now implemented removed, none weakened | diff: the old loop `for name in (twelve, spinnet, lsh): build_term(..."hop"|"plaq") raises` is replaced by `build_term("lsh", 2, kind, ...)` raises for `hop`, `plaq`; `build_step` still raises for all three; `compressed` diag still raises for twelve/spinnet. The spinnet hop/plaq checks had to go (implemented here); the twelve hop/plaq checks were dropped by the same edit, consistent with step 3.3's twelve hop/plaq being green in m3 (builder B) | n/a | PASS (note: the twelve part belongs to step 3.3) |
| 2a. every hop (4/7/10 at 2x2/2x3/2x4) and wrapped plaquette (1/2/3) via `fenc.sim.apply` vs `expm_multiply(-i theta H_term)` (`fenc.ks.groups`), labels mapped to keys by the codeword table, both points $(g^2,m)=(4,0.75),(2,0.375)$, $\theta=\Delta t$ and a seeded random $\theta$; 2x2: 82 labels, 2x3: all 1727, 2x4: seeded 1500 random + 500 labels active for the term (1974-1989 distinct) | $\le10^{-10}$ | max column error incl. leakage, **no phase removed**: hop 2x2 1.3e-15, 2x3 8.8e-15, 2x4 1.5e-14; plaq 2x2 2.9e-15, 2x3 7.1e-15, 2x4 1.1e-14; with the simulator slack added: worst 1.9e-14; best-global-phase variant identical to the digits shown; max column norm deviation 1.1e-14 | 1e-10 | PASS |
| 2b. full 2x4: ALL 37165 labels, 10 hops + 3 plaquettes, $\theta=2.1134$ (seed 13_900_000), $(4,0.75)$ | $\le10^{-10}$ | hops max 1.8e-14 (hop3), plaquettes max 1.1e-14; with slack 2.2e-14 | 1e-10 | PASS |
| leakage (weight off codewords or outside the term's component, plus dirty ancillas) | $\le10^{-10}$ | exactly 0.0 in all 52 + 13 + 75 runs; max simulator slack 8.7e-15 | 1e-10 | PASS |
| 2c. inner circuit of the wrapper = vendored `su2plaq.circuits.spinnet.build_UB(-beta)` gate for gate | identical | 6 plaquette instances x 2 (theta, g2) = 12 comparisons (2x2 P0; 2x3 P0, P1; 2x4 P0, P1, P2): the slice `data[nfwd : nfwd+48]` has the same op names and the same parameters, the inner-wire to circuit-wire map is a single injective map, inner wires 0-3 sit on the plaquette link wires b, r, t, l, wires 4-7 on ancilla wires beyond the data wires, global phase equal; total length = 2 nfwd + 48 (nfwd = V_P gates) | exact | PASS |
| 2d. negative control: wrong angle sign (circuit at $-\theta$, reference at $+\theta$), all hops and plaquettes, 2x2, 2x3, 2x4, $\theta=\Delta t$ at $(4,0.75)$ | error $\gg10^{-3}$ | hops 0.23-0.49, plaquettes 5.7e-2 (2x4) / 7.8e-2 (2x3) / 0.12 (2x2) | 1e-3 | PASS |
| 2d. negative control: gauge constant swapped (`const` ^= 1 through a patched `solve`; no source edited) | $\gg10^{-3}$ | 0.122 (2x2), 0.0782 (2x3), 0.0573 (2x4): equal to the sign-flip error, as it should (flipping `const` negates the coupling) | 1e-3 | PASS |
| 2d. negative control: $r_s$ transposed at one interior corner | $\gg10^{-3}$ | 0.0677 (2x3, both plaquettes), 0.0497 (2x4, all three); not applicable at 2x2 (no 3-valent corner) | 1e-3 | PASS |
| 3. `solve` honours plan section 10 | raises, no fallback gauge search; $\lvert k\rvert=2^{1-n_w/2}$ checked | code: `RuntimeError` for $\lvert k\rvert\neq2^{1-n_w/2}$ (tolerance 1e-10), odd $n_w$, complex coupling, no affine table among the $2^{\#\rm interior}$ recoupling-sign choices, gauge on vertex bits; the only search is over those sign choices, the one the plan calls "some sign choice"; no `except` in the file. Runtime: with `recoupling` patched to a rotation by 0.4 rad, and to the identity, `solve` raised `RuntimeError: ... \|k\| = 1.842 (resp. 1.0) but 2^(1 - n_w/2) = 2.0 (n_w = 0); plan 002 section 10 stop condition` at 2x3 P0 and 2x4 P1; unpatched `solve` works again afterwards. Builder's unit test `test_solve_failure_is_loud` (coupling x1.1) passes | raise | PASS |
| 4. CX per hop and per wrapped plaquette (`fenc.counts.logical`, lowered) | plaq $\le58/128/198$ | plaquettes 2x2: 58 (0 corners); 2x3: 128, 128 (2 corners); 2x4: 128, 198, 128 (2, 4, 2 corners): equal to the ceilings | ceiling | PASS |
| 4. hop CX per term | -- | 2x2: 68, 48, 68, 48; 2x3: 268, 48, 248, 250, 380, 238, 48; 2x4: 268, 48, 248, 250, 380, 238, 250, 380, 238, 48 | n/a | info |
| 4. hop CX sums vs prototype 232 / 1480 / 3884 | equal or below | 232 / 1480 / 3884 (equal) | ceiling | PASS |
| 5. gate set of all hop and plaquette circuits (every instance of the exactness run, count_ops) | no `unitary`, no mcx $\ge3$ controls | union {cx, ry, rz, p, x, h, cz, cry, rccx}; `rccx` has 2 controls; no `unitary`, no `mcx`; hop circuits come from `to_qiskit` (one-qubit unitaries -> Rz Ry Rz) | exact | PASS |
| 5. wires | $\le62$ | max 25 (2x4 middle plaquette; 21 for the other plaquettes at 2x3/2x4, 17 at 2x2), hops 5-8; `sim.apply` limit 62 enforced | 62 | PASS |
| 5. hard-coded expected numbers, silent excepts | none | only `SU2QC_SIGN = {0:1, 2:0, 4:1}` (the sign of the vendored coupling $k=-2,+1,-\tfrac12$ per $n_w$, a model constant documented in the module docstring) and the 1e-9..1e-12 numerical tolerances; the only `try/except` is `_local` in `spinnet.py`, which re-raises an `AssertionError` with the offending qubit, not silent | n/a | PASS |
| 6. acceptance lock | prints nothing | both git commands print nothing (checked at the end, HEAD 3140a5e3) | none | PASS |
| 6. vendor sha256 | all OK | 287 OK, 0 failed | none | PASS |

## Notes (not failures)
- Controls are at the smallest tested angle $\theta=\Delta t$ and give $\ge5\times10^{-2}$, i.e. at least 50x the 1e-3 bar and $\ge7\times$ the plan's lower estimate $7\times10^{-3}$.
- The gauge-constant control and the angle-sign control give the same error: these are the same operation on the term (a coupling sign), so one of the two does not add independent power; the $r_s$ control is the independent recoupling check.
- The T8 caveat (400-state subset of the locked 2x4 rows) is covered: all 37165 labels of every 2x4 hop and plaquette were run at one point, 1974-1989 labels at four points; max error 1.8e-14, no leakage.
- Step 3.4 hopping is the package's own `CircuitFactory.hop_gates`, so these checks test the translation (`ir_qiskit.to_qiskit`, support remap) rather than a new synthesis; they agree with `expm_multiply` to $\le1.8\times10^{-14}$ and the lowered CX equal the package counts.
- `test_skeleton.py` also lost the twelve hop/plaq stub checks; that matches step 3.3 (twelve hop/plaq green) and is not part of this step.
- Spinnet `S1` (`build_step`, step 3.8) is the only spinnet id still raising `NotImplementedError`, as expected.

## Failures
None.

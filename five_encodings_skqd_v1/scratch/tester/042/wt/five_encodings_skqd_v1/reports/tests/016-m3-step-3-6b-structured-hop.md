# Tester report 016 -- M3 step 3.6b (twelve hopping, structured construction) (mode step)

- Date: 2026-11-17
- Git commit (HEAD): dba7ca24 (the step files are **uncommitted**: new `src/fenc/terms/twelve_hop_structured.py`, edited `src/fenc/terms/twelve.py`, new `tests/unit/test_twelve_hop_structured.py`, edited `tests/unit/test_terms_twelve_hop.py`, `scratch/builder2/hop_struct_*.py`, `hop_counts_both.py`). Concurrent, not judged: builder C on `terms/lsh.py`, `tests/unit/test_terms_lsh.py`, `tests/unit/test_skeleton.py`.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 3.1, section 5 step 3.6b (adopted only if it passes the same ids with fewer CX), section 7 (T7), section 8 items 3 and 10; research R001 section a.6.
- Related reports: 015 (step 3.3 + 3.6a, block synthesis), 009 (locked-helper slack note), 011, 013.

## Verdict: PASS

The structured core is an exact (global phase equal to 1 to $6\cdot10^{-32}$ rad) implementation of $e^{-i\theta K}$ on the 80 valid local codes, its 5 ancillas are clean per valid key (max dirty amplitude exactly 0.0), the twelve hopping terms pass every locked id that applies, and the cost drops from 1158/1166 CX to 544/552 CX per link (and from 936 to 22 rotations).

## Commands (from `five_encodings_skqd_v1/`, `taskset -c 9-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, conda env `coding`; `S=$PWD`, `PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe`)
```
taskset -c 9-17 $PS -n 2 -v $S/tests/acceptance/m3/test_circuits.py -k "twelve or N2" -m "slow or not slow" --tb=line   # 43 selected: 40 passed, 3 failed (S1 twelve, NotImplementedError), wall 25 s
taskset -c 9-17 $PS -n 2 $S/tests/unit -q                                              # 239 passed, 2 failed (both builder C / lsh, see below)
taskset -c 9-17 $PS -n 2 $S/tests/unit -q --ignore=$S/tests/unit/test_terms_lsh.py --deselect $S/tests/unit/test_skeleton.py::test_other_stubs   # 226 passed
taskset -c 9-17 $PS -n 2 <test_twelve_hop_structured, test_terms_twelve_hop, test_terms_twelve_plaq, test_terms_diag_prepare>.py -q   # 45 passed
taskset -c 9-17 $PS -n 2 $S/tests/acceptance/m1 -q -m "not slow"                       # 18 passed
taskset -c 9-17 $PS -n 2 $S/tests/acceptance/m2 -q -m "not slow"                       # 43 passed
taskset -c 9-17 $PS -n 2 $S/tests/acceptance/m3 -q -m "not slow" --tb=line             # 74 passed, 6 failed (all NotImplementedError: S1 rows)
taskset -c 9-17 python scratch/tester/hop_016_core.py        # items 2(a),(c),(d) at the 7-wire level
PER_JOB_MEM=6G taskset -c 9-17 vendor/su2qc-encoding-0eb4b72/tools/run-capped python scratch/tester/hop_016_lattice.py   # items 2(b),(d) on the lattice
taskset -c 9-17 python scratch/tester/hop_016_counts.py      # item 3
taskset -c 9-17 python scratch/tester/hop_016_review.py      # item 4
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # prints nothing
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # prints nothing
(vendor) sha256sum -c SHA256SUMS                                                                                                      # 287 OK, 0 not OK
(repo root) ~/.claude/bin/acceptance-check                                                                                           # "FAIL: tests/acceptance/ does not exist" -- known limitation, see Notes
```
Raw numbers: `scratch/tester/hop_016_core.json`, `hop_016_lattice.json`, `hop_016_counts.json`, `hop_016_review.json` (each carries commit dba7ca24; logs `*.log`, `t016_*.log`). Seeds: lattice sampling `np.random.default_rng(16_000_000 + 100 Lx + 10 point + sector)`, lattice controls `16_999_000`, core thetas `16_000_001`. Math: $K=-\tfrac{\eta}{2}\sum_{ab}\psi^\dagger_{x,a}P_x\tilde U_{ab}\psi_{y,b}+{\rm h.c.}$, target $e^{-i\theta K}$.

## 1. Test suites (item 1)

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| `M3_T1[2x2,2x3,2x4-*-twelve]` (hop 21 + plaq 6 + diag 3 rows, 14 of them 2x4 rows, slow included) | pass | 30 passed | `TOL_EXACT` $10^{-10}$ | PASS |
| `M3_T2[2-twelve]`, `[3-twelve]` | pass | 2 passed | $10^{-10}$ | PASS |
| `M3_T3_negative_controls[twelve]` | pass | passed | controls $\ge10^{-3}$ | PASS |
| `M3_N1[twelve]`, `M3_N2` (2 rows), `M3_N3[twelve]` | pass | 4 passed | exact | PASS |
| `M3_P1[2,3,4-twelve]` | pass | 3 passed | $10^{-10}$ | PASS |
| `M3_S1[2,3,4-...-twelve]` | PENDING (3.8) | 3 failed, `NotImplementedError: plan 002 step 3.8` | n/a | PENDING 3 |
| unit tests (whole `tests/unit`) | green | 239 passed, 2 failed -- both outside this step: `test_skeleton.py::test_other_stubs` (DID NOT RAISE: `build_step("lsh", ...)`/`skqd_run` stubs now behave differently, builder C is editing `lsh.py` and `test_skeleton.py`) and `test_terms_lsh.py::...ancillas_per_key[3-plaq-1]` (new uncommitted lsh test, `AssertionError` at line 101). Twelve + diag/prepare unit files: 45 passed; everything except those two: 226 passed | all twelve | PASS (twelve); lsh failures not judged |
| acceptance m1 non-slow | green | 18 passed | all | PASS |
| acceptance m2 non-slow | green | 43 passed | all | PASS |
| acceptance m3 non-slow, whole file | only NotImplementedError failures | 74 passed, 6 failed; the 12 error lines are all `NotImplementedError` (`plan 002 step 3.8`, `... (transcoder once at each end)`), the 6 failures are the S1 rows of twelve/spinnet/lsh at 2x2, 2x3 | n/a | PENDING 6 (no other exception type) |

## 2. Independent physics check (own scripts; `K` assembled independently from `skqd.fermions.PSI/PARITY`, `paulo_U`, `TwelveQubit.LINK_CODE`; the builder's `_local_problem` is only compared with it: same 80 codes, $\max|K_{\rm own}-K_{\rm builder}|=0$)

(a) The 7-wire core `hop_core(eta, theta)` as a Qiskit circuit (7 + 5 ancilla wires), full statevector on every one of the 80 valid codes, ancillas $|0\rangle$ in; $\eta\in\{i,1,-1\}$ times 9 angles $\theta\in\{0.245,-0.7,1.3,3.9,-4.4,6.9,0.272,-2.387,0\}$ (two of them seeded random in $[-3,3]$ and $[-8,8]$; negative and $|\theta|>\pi$ included) = 27 circuits.

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| $\max_{ij}|M_{ij}-W_{ij}|$, $M$ = circuit on the 80 codes, $W=e^{-i\theta K}$, **no phase removed** | $\le10^{-10}$ | max 2.3e-15 over 27 circuits | $10^{-10}$ | PASS |
| same after removing one fitted global phase | $\le10^{-10}$ | max 1.2e-15 | $10^{-10}$ | PASS |
| global phase $\arg\mathrm{tr}(W^\dagger M)/80$ | 0 (exact, no freedom) | max $|\arg|$ = 5.7e-32 rad, $\max||\phi|-1|$ = 1.2e-15 | $10^{-10}$ | PASS (no global phase appears at all) |
| ancillas clean per valid key: $\max_{{\rm key}}\lVert{\rm amp\ on\ any\ dirty\ ancilla\ pattern}\rVert_2$ (5 ancillas, 3 at $\theta=0$) | $\le10^{-10}$ | exactly 0.0 | $10^{-10}$ | PASS |
| leak valid $\to$ invalid local codes: $\max_{\rm key}\lVert$amp on the 48 invalid codes$\rVert_2$ | $\le10^{-10}$ | 2.2e-16 | $10^{-10}$ | PASS |
| CX / rotations / ancillas of the circuit (all 24 nonzero-angle circuits) | constant | 544 / 22 / 5 (identity at $\theta=0$: 3 ancillas) | n/a | recorded |

(c) invalid local codes (48 of the 128 patterns; $\eta=i$, $\theta=0.7$): the circuit is the identity on all of them -- min amplitude on the unchanged input 0.999999999999999, max weight moved to valid codes 6.2e-17, max dirty-ancilla weight 0.0. So valid $\to$ valid only, and invalid codes are untouched. Information only (not required); PASS in the sense that nothing leaks either way.

(b) Lattice: every hop link, both points $(g^2,m)=(4,0.75),(2,0.375)$, both sectors $B=0,1$, $\theta=\Delta t$ of the sector, $H_{\rm term}$ from `fenc.ks.groups`, exact reference $\sum_{b'}[e^{-i\theta H}]_{b'b}|{\rm enc}(b')\rangle$ by `expm_multiply`, circuit applied by `fenc.sim.apply` to `encode(b)` (default `build_term`, `meta["construction"] == "structured-singlet-frame"` asserted on every row). Error per column = $\lVert{\rm out}-{\rm ref}\rVert_2$ + the simulator's slack (merge-first dirty-ancilla norm + certified pruning bound); "strict" removes no phase, "global" removes one fitted phase; "pure" = distance without the slack.

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| 2x2: 16 rows (4 links x 2 points x 2 sectors), whole sectors (20 / 38 columns) | err $\le10^{-10}$ | strict 5.8e-14, global 5.8e-14, pure 2.5e-14, fitted phase $|\phi|\le8\cdot10^{-17}$ | $10^{-10}$ | PASS |
| 2x3: 28 rows (7 links x 4), **whole sectors** (426 / 677 columns, every basis state) | same | strict 2.2e-13, global 2.2e-13, pure 2.5e-14, slack 2.0e-13, $|\phi|\le8\cdot10^{-17}$ | $10^{-10}$ | PASS |
| 2x4: 40 rows (10 links x 4), 1600 columns each (full own-computed local cover, 18-170 states, plus seeded random) | same | strict 1.03e-12, global 1.03e-12, pure 2.4e-14, slack 1.01e-12, $|\phi|\le9\cdot10^{-17}$ | $10^{-10}$ | PASS |
| own local cover contained in the columns | true | true for all 84 rows | n/a | PASS |
| circuits equal $e^{-i\theta H}$ exactly (no phase) | strict = global | agree to $<10^{-8}$ relative everywhere | n/a | PASS |

The totals are dominated by the vendored simulator's certified pruning bound ("slack"), which grows with the number of gates; the pure distance of the surviving amplitudes is 2.5e-14 at every size. Margin to the $10^{-10}$ tolerance $\ge100\times$ with the slack, $\ge4000\times$ without.

(d) Negative controls.

| control | scope | expected | got | tolerance | result |
|---|---|---|---|---|---|
| baseline (own reassembly of the circuit) | 7 links, 2x3, $g^2=4$, 500 seeded random labels from both sectors + the term's cover | $\le10^{-10}$ | max 2.2e-13 | $10^{-10}$ | PASS |
| $\theta\to1.5\theta$ | 7 lattice links | $\gg10^{-3}$ | 0.0782 (all 7) | $>10^{-3}$ | PASS (detected) |
| $\eta\to-\eta$ | 7 lattice links | $\gg10^{-3}$ | 0.3116 (all 7) | $>10^{-3}$ | PASS (detected) |
| drop the forward frame stage $F_x$ (first emitted stage) | 7 lattice links | $\gg10^{-3}$ | 0.7654 (all 7) | $>10^{-3}$ | PASS (detected) |
| drop forward $F_y$ / forward $F_3$ | 7 lattice links | $\gg10^{-3}$ | 0.7654 / 0.7654 | $>10^{-3}$ | PASS (detected) |
| core, $\theta=0.245$ / $1.3$: $1.5\theta$ | 7-wire vs $e^{-i\theta K}$ | $\gg10^{-3}$ | 0.0429 / 0.3265 | $>10^{-3}$ | PASS (detected) |
| core: $-\theta$, $\eta\to-\eta$, $\eta:i\to1$ | same | $\gg10^{-3}$ | 0.172 / 0.172 / 0.122 ($\theta=0.245$); 0.742 / 0.742 / 0.681 ($\theta=1.3$) | $>10^{-3}$ | PASS (detected) |
| core: drop forward $F_x$, $F_y$, $F_3$, final $F_x^\dagger$ | same | $\gg10^{-3}$ | 0.707, 0.707, 0.705, 0.707 ($\theta=0.245$); 0.707, 0.707, 0.662, 0.707 ($\theta=1.3$) | $>10^{-3}$ | PASS (detected) |

(The frame stages were dropped by wrapping `_emit_stage` and skipping the n-th emission: calls 0, 1, 2 are the forward $F_x, F_y, F_3$ and the last call is the final $F_x^\dagger$.)

## 3. Counts via `fenc.counts.logical` / `t_count` (item 3; all 24 combinations Lx 2/3/4 x $g^2\in\{4,2\}$ x $B\in\{0,1\}$, both constructions, every link)

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| structured CX, y-link / x-link | 544 / 552 | 544 / 552 (identical for every link, sector, point) | exact | PASS |
| structured rotations, fixed T, ancillas, wires | 22 / 568 / 5 | 22 / 568 / 5; max wires 14 (7 local + 2 between + 5 ancilla) | exact | PASS |
| block CX, y / x (for comparison) | 1158 / 1166 | 1158 / 1166, 936 rotations, 0 ancillas | exact | PASS |
| $T(10^{-6})$ per link, structured | ~1972 | mean 1960 (min 1928, max 2012; angle-dependent) | $\pm3\%$ | PASS |
| $T(10^{-6})$ per link, block | ~58464 | mean 59087 (min 58272, max 59456) | $\pm2\%$ | PASS |
| hop CX sum per step, structured, 2x2 / 2x3 / 2x4 | 2192 / 3840 / 5488 | 2192 / 3840 / 5488 (block: 4648 / 8138 / 11628) | exact | PASS |
| CX ratio structured / block | $<1$ | 0.472 / 0.472 / 0.472 (rotations 88/154/220 vs 3744/6552/9360; $\sum T(10^{-6})$ 7.9e3 / 1.4e4 / 2.0e4 vs 2.3e5 / 4.2e5 / 5.9e5) | fewer CX required | PASS |
| `meta["construction"]` of the default `build_term("twelve","hop",...)` | `structured-singlet-frame` | as expected; `hop_construction="block"` gives `block-synthesis` | exact | PASS |

## 4. Code review (item 4)

| check | expected | got | result |
|---|---|---|---|
| gate set over 210 circuits (2x2-2x4, every link, $g^2\in\{4,2\}$, $\theta\in\{0,0.11,-0.5,2.9,7.1\}$) | no `unitary`, no mcx $\ge3$ controls | cx, rccx, ry, x, cz, rz, p only; none of `unitary, mcx, c3x, c4x, measure, reset` | PASS |
| wires | $\le62$ | max 14; `num_qubits == len(qubits) + n_anc`, distinct qubits, no CZ of the Jordan-Wigner sandwich touches an ancilla (all 210) | PASS |
| hard-coded expected numbers | none | none; the 80 codes and $K$ come from vendored `LINK_CODE`, `paulo_U` and `skqd.fermions`; numeric constants are numerical thresholds (1e-9, 1e-12, 1e-13) and the 45-degree frame rotation; no stored CX counts | PASS |
| silent exceptions | none | no `try`/`except` in either file; only `assert`/`raise` with messages (`active and inactive slots coincide`, `cannot split the active slots`, unknown construction) | PASS |
| colour-index splitting (plan section 8 item 3) | none | none: the core exponentiates the full $K$ in one frame (singlet frame $F$ then the package pair-rotation schedule per connected component of $FKF^\dagger$); no product of per-colour exponentials. The unit test `test_singlet_frame_decouples_k_into_pairs_and_one_chain` checks 53 isolated states + 12 pairs + 1 three-state chain with couplings $1/2$ and $1/\sqrt2$ | PASS |
| `fixed` angle mode (plan section 8 item 10) | not used | not used; angles are exact (`_zyz_su2`, `_block_rounds` at $\theta$) | PASS |
| private helpers `_block_rounds`, `_real_gauge`, `_gauge_gates` from `skqd.circuits_ir` (lazy import inside `hop_core`, package in `REPO/src`, read-only) | acceptable, note risk | acceptable under the add-only rule: the file is unmodified (last commit 3e5f4241), the import is lazy so `fenc` loads without it, and the signatures are `_block_rounds(A, theta, fallback=None)`, `_real_gauge(states, h)`, `_gauge_gates(f, k)`. Risk: they are underscore-private and a future change of the package would silently change the schedule; the 27-circuit exactness check above and `test_core_exact_on_the_80_codes_and_clean` would catch a wrong result but not a changed CX count (there is no unit test pinning 544/552; the count is only recorded here and in the builder's scratch). `_block_rounds` has a generic two-level fallback path (still exact) if a component is not bipartite; not exercised (counts are constant) | PASS, with note |
| speed | n/a | `hop_core` 0.010 s per call (not cached; `twelve.py` rebuilds it per `build_term`); `_local_problem` is the only `lru_cache` | PASS |
| lock check | prints nothing | nothing printed by either command | PASS |
| vendor sha256 | all OK | 287 OK, 0 not OK | PASS |
| `~/.claude/bin/acceptance-check` | PASS | `FAIL: tests/acceptance/ does not exist` | not applicable (see Notes) |

## Notes
- **Ancilla cleanliness (task item on report 009).** Checked per key on the 7+5 wire statevector for all 80 valid codes x 27 (eta, theta): the max amplitude on any dirty ancilla pattern is exactly 0.0, so the "dirty per key but clean in superposition" false-failure case of the locked helper cannot occur for this core. The relative-phase gate `rccx` is used only in compute/uncompute pairs around a controlled one-qubit rotation (the ancilla is a control, never a target of anything in between), and the pair cancels exactly.
- **`acceptance-check`** fails at the repository root with "tests/acceptance/ does not exist": the same known limitation as in report 015 (plan 002 section 8 item 11 / section 9); the study's own lock check (diff against tag `fenc-acceptance-v1` and untracked files) prints nothing. Treated as not applicable; the coordinator should confirm this reading.
- **Plan row 3.6b asks that the CX per link be "recorded in `results/counts` with the construction name".** `results/` contains only `decoder` and `models`; there is no `results/counts`. The numbers are in `scratch/tester/hop_016_counts.json` (every row carries the construction name) but not in `results/`. Not a test failure (no locked id reads it); flagged for the coordinator/builder.
- **The two unit failures** (`test_skeleton::test_other_stubs`, `test_terms_lsh::...[3-plaq-1]`) belong to builder C's concurrent `lsh.py` work in the same worktree; they do not involve twelve (twelve unit files 45/45 green, everything else 226/226). They must be green before the next commit.
- The unit test in the builder's file allows a global phase (`ph = tr(W^dagger M)/80`); the independent check above shows the phase is exactly 1 (5.7e-32 rad), so the stronger statement (no phase freedom) holds and could be pinned by a unit assertion.
- Wall times: m3 twelve + N2 rows incl. slow 2x4 25 s on `-n 2`; lattice check about 14 min on one core (2x4 dominates, about 10 s per row).

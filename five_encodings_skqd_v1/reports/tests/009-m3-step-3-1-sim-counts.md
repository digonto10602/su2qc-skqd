# Tester report 009 -- M3 step 3.1, `fenc.sim.apply` and `fenc.counts` (mode step)

- Date: 2026-11-17
- Git commit (HEAD): 26c8aef0 (steps 2.4-2.5 committed). Step 3.1 is **uncommitted**: `src/fenc/sim.py`, `src/fenc/counts.py`, `tests/unit/test_sim_counts.py`, `tests/unit/test_skeleton.py` (edited), `scratch/builder/cmp_sim.py`. The working tree also holds the builder's concurrent step-3.2 work (`src/fenc/terms/*`, `tests/unit/test_terms_diag_prepare.py`); it is not judged here.
- Prompt in force: `prompts/002-ks-encodings-ladder-detailed-plan.md` section 4.3, 5 step 3.1, 7 T7/T9, 8 items 6-7; `docs/METHODS.md` sections 8-9.
- Related reports: 006 (twelve encode), 007 (twelve decoder, concurrent), 008 (decoder stats; it noted the red `test_other_stubs`).

## Verdict: PASS

Step 3.1 is correct. One non-blocking finding about the LOCKED helper (item 3, below): it is not exact where `fenc.sim.apply` is, but it cannot let a materially wrong circuit pass.

## Commands (all from `five_encodings_skqd_v1/`; `taskset -c 9-17`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `FENC_SRC` unset, conda env `coding`)

```
S=$PWD; PS=$S/vendor/su2qc-encoding-0eb4b72/tools/pytest-safe
taskset -c 9-17 $PS -n 4 $S/tests/unit -q                          # 150 passed first run, 162 passed on the final tree
taskset -c 9-17 $PS -n 4 $S/tests/unit/test_sim_counts.py $S/tests/unit/test_skeleton.py -q    # 89 passed
taskset -c 9-17 $PS -n 3 $S/tests/acceptance/m1 -q -m "not slow"   # 18 passed (1 slow deselected)
taskset -c 9-17 $PS -n 3 $S/tests/acceptance/m2 -q -m "not slow"   # 43 passed (4 slow deselected)
taskset -c 9-17 $PS -n 4 $S/tests/acceptance/m3 -q -m "not slow" --tb=line   # 70 failed, 10 passed: see PENDING
python scratch/tester/sim_counts_009.py        # item 2 (own script, seed family 9_000_000 + i)
python scratch/tester/sim_vs_locked_009c.py    # fenc.sim vs locked helper on the same 40 circuits
python scratch/tester/slack_vs_locked_009.py ; python scratch/tester/slack_vs_locked_009b.py   # item 3
python scratch/tester/encode_keys_009.py       # number of keys of codec.encode per encoding
(repo root) git diff --name-only fenc-acceptance-v1 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
(repo root) git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                       # empty
(vendor)    sha256sum -c SHA256SUMS                                                                                                   # 287 OK, 0 failed
```
Raw numbers: `scratch/tester/sim_counts_009.json`, `sim_vs_locked_009c.json`, `slack_vs_locked_009{,b}.json`, `encode_keys_009.json`.

## Results

| check | expected | got | tolerance | result |
|---|---|---|---|---|
| unit tests, whole `tests/unit` | all green (incl. the red `test_other_stubs` of report 008) | 150 passed (first run), 162 passed (final tree, after the builder added the 3.2 tests); `test_other_stubs` passes | all pass | PASS |
| `test_skeleton.py` edit legitimate | only the stub checks of `counts.*`, `sim.apply` (now implemented) and `decoder_stats.single_flip` (step 2.5, report 008) removed; the other stub checks (`skqd_run`, `terms`, ...) kept | diff shows exactly those 5 `pytest.raises(NotImplementedError)` blocks removed; `decoder_stats` was implemented in step 2.5; no assertion weakened | n/a | PASS |
| acceptance m1 non-slow | green | 18 passed / 18 | all pass | PASS |
| acceptance m2 non-slow | green | 43 passed / 43 | all pass | PASS |
| `sim.apply` vs qiskit `Statevector` (evolution of the GLOBAL circuit, ancillas appended), 40 fresh random circuits (k = 2..5 data wires, 0..4 ancillas, 0..3 spectators, 1..3 columns, gates h x z s sdg t tdg sx rz u cx cz swap cp ccx ccz rccx, random global phase) | clean part equal | max abs error 3.6e-15 | 1e-12 | PASS |
| same circuits: slack vs exact dirty-ancilla norm from the Statevector (59 of the columns have a dirty ancilla) | equal | max abs difference 1.3e-13 | 1e-10 | PASS |
| `counts.logical(twelve.build_UB(0.61))` vs `results/twelve/UB.json` | cx 294, n_rot 6, t_fixed 312, depth 292, qubits 34 | identical on all five | exact | PASS |
| `counts.logical(spinnet.build_UB(0.61))` vs `results/spinnet/UB.json` | cx 54, n_rot 4, t_fixed 56, depth 67, qubits 15 | identical on all five | exact | PASS |
| macro lowering (raw `count_ops` cx 50 twelve / 12 spinnet vs lowered 294 / 54); cx independent of the angle | lowered != raw | as stated; cx identical for theta 0.61 and 0.17 | exact | PASS |
| `counts.t_count(UB, 1e-6)` vs `t_table` of the vendored `UB.json` | 696 twelve, 310 spinnet | 696, 310 | exact | PASS |
| `cz_all_to_all` settings vs package gate S2 (`scripts/gate_S2.py` -> `skqd.circuits_qiskit.transpile_counts`; same in `scripts/gate_ENC_compare.py::tcounts`) | basis rz,sx,x,cz; level 3; coupling_map None; seed 7 default (gate S2 passes `--seed`, default 7, to `seed_transpiler`) | `CZ_BASIS` = [rz,sx,x,cz], `CZ_LEVEL` = 3, no coupling map, `seed_transpiler = seed` argument; `inspect.signature(transpile_counts)` defaults identical | exact | PASS |
| `cz_all_to_all` deterministic and equal to a direct `transpile` (random 6-qubit circuit; seeds 7, 8, 9) | equal | cz 100/100/100 equal to the direct call, depth 330 equal, repeated calls `==` | exact | PASS |
| `cz_all_to_all` on `spinnet.build_UB`, seeds 7, 7, 8, 9 | deterministic | 54, 54, 54, 54 | exact | PASS |
| `sim.apply` and locked `conftest.apply_term_circuit` on the 40 random circuits: surviving (keys, cols) and clean amplitudes | identical | keys/cols equal, max clean-amplitude difference 0.0; slack ratio fenc/locked min 0.77, median 1.00, max 1.19 | n/a | info (see item 3) |
| code review: no hard-coded expected numbers in `src/fenc/sim.py`, `counts.py` | none | `MAX_LOCAL_WIRES = 62` (simulator limit stated in plan 4.3), `CZ_LEVEL = 3`, `CZ_BASIS` are settings, not expected results | n/a | PASS |
| code review: no silent `except` | none | `grep except` finds none; errors are `ValueError`s | n/a | PASS |
| signatures per plan 4.3 | `logical(circuit)`, `t_count(circuit, eps=1e-6)`, `cz_all_to_all(circuit, seed)`, `sim.apply(tc, keys, cols, amps, n_cols) -> (keys, cols, amps, slack)` | identical | n/a | PASS |
| native `mcx` with >= 3 controls rejected | `ValueError` | `test_input_validation_and_empty` (`MCXGate(3)`) passes; rejection is performed by the vendored `run_batch` (`_reject_wide_mcx`, recursive into custom gates). `sim.apply` also rejects > 62 wires, duplicate data qubits, length mismatch | n/a | PASS |
| lock check | prints nothing | nothing printed by either command | none | PASS |
| vendor sha256 | all OK | 287 OK, 0 failed | none | PASS |

### PENDING (acceptance m3, later steps; not failures in mode step)
`tests/acceptance/m3`, non-slow: 80 collected, 10 passed, 70 raise `NotImplementedError` ("plan 002 step 3.3 / 3.4 / 3.5 / 3.6a / 3.8, M3/M4"), no other error type (140 `NotImplementedError` lines, 0 other `Error`). The 10 passing are diag-term and reference-preparation tests of twelve and spinnet, i.e. the builder's concurrent step 3.2 work (not part of this step). 45 slow M3 tests were not run (mode step). No new failures versus report 008 (which had 191 collected, M1 and M2 green).

## Item 3: the claim about the locked helper `conftest.apply_term_circuit` -- verdict

**What the helper does.** For each output entry it multiplies input amplitude and local output amplitude, then drops entries with a non-zero ancilla and takes `slack[c] = sqrt(sum |entry|^2)` over the dirty entries **without merging entries that have the same (column, spectator bits, local output)**. Entries of different inputs that land on the same dirty output add coherently in the true state. `fenc.sim.apply` merges first, so it returns the exact norm $\lVert P_{\rm dirty} U\psi\rVert_2$. The builder's description of the difference is **correct**. The clean part is merged in both (`coalesce`) and is bit-identical (difference 0.0 on the 40 circuits). `column_errors` adds `slack` linearly to the distance, and `term_error` / `_step_error` / P1 pass `slack` (and in S1 sum it over the terms).

**What it can and cannot do (derived, then tested).** Write $\psi=\sum_i a_i u_i$ for the inputs of one column. The locked slack is $s_{\rm lock}^2=\sum_i |a_i|^2\,\lVert D u_i\rVert^2$ (incoherent sum, $D=P_{\rm dirty}U$ restricted to ancilla $\ne 0$); the truth is $s_{\rm true}=\lVert\sum_i a_i D u_i\rVert$.
- Upper bound: $s_{\rm true}\le\sum_i|a_i|\lVert Du_i\rVert\le\sqrt{N}\,s_{\rm lock}$, with $N$ the number of inputs of the column. $s_{\rm lock}=0\iff s_{\rm true}=0$ can fail only in one direction: if every input is clean, both are 0 (so a circuit with an O(1) leak on a single input is never missed). The locked test therefore **under-reports a coherent leak by at most $\sqrt N$**.
- Lower side: destructive interference of per-input leaks gives $s_{\rm true}=0$ but $s_{\rm lock}>0$ (over-report).

**Numbers (scratch scripts `slack_vs_locked_009.py`, `slack_vs_locked_009b.py`).**
- Over-report (example A): `h(0); cx(0,1)` on wire 0 = data, wire 1 = ancilla, input $(|0\rangle+|1\rangle)/\sqrt2$: output is exactly $|0\rangle|0\rangle$ (clean). Locked slack 0.7071, locked error 0.7071 (**false FAIL**); `fenc.sim` slack 0.0, error 2.2e-16.
- Under-report (example B): a unitary coupling every input $|x,0\rangle$ to the single dirty state $|0,1\rangle$ with strength $\varepsilon$ (parallel dirty parts), uniform input of $N$ keys. True dirty norm $=\sqrt N\,\varepsilon$, locked slack $=\varepsilon$: ratio $\sqrt N$ exactly (1.41, 2.0, 4.0, 8.0 for $N$ = 2, 4, 16, 64). With $\varepsilon=9\times10^{-11}$, $N=64$: true leak $7.2\times10^{-10}$, locked error $9.0\times10^{-11}\le 10^{-10}$ (**false PASS**), `fenc.sim` error $7.2\times10^{-10}>10^{-10}$.
- Where it can matter: `codec.encode` returns a superposition only for twelve (2x2: 1, 4, 8, 16 keys; 2x3: up to 576 keys; spinnet and lsh always 1 key, `encode_keys_009.json`). In T1/T2/T3 the input of a column is one encoded basis state, so interference is only possible for twelve; in P1 the input is the single key 0 (no interference possible); in S1 the intermediate state after the first term is a multi-key superposition in all three encodings. Random general circuits: ratio fenc/locked 0.77 to 1.19 (median 1.00).

**Verdict: (a) harmless for the locked tests as a soundness question, with one stated limit.**
1. A WRONG circuit cannot pass because of it, except one whose true ancilla leak sits between $10^{-10}$ and $\sqrt N\cdot10^{-10}$ ($\le 2.4\times10^{-9}$ for $N\le576$) with an otherwise exact clean part. That is a numerical-noise-level leak, not a physics error; every wrong-angle / wrong-sign / wrong-term control (T3) differs by $\ge10^{-3}$ in the clean part, and a genuinely dirty circuit (O(1) or $\ge10^{-8}$ leak) is always caught, since $s_{\rm lock}\ge s_{\rm true}/\sqrt N$.
2. A correct circuit can fail only if its ancilla is dirty on individual input keys but clean on the encoded superposition (cancellation). Such a circuit relies on the code-space structure of the input (conceivable for the M4 compressed twelve circuits, where inputs are multi-key; not for compute-uncompute general circuits, whose ancillas are clean key by key). It would fail loudly, not pass silently.
It is nevertheless an imprecision of the locked helper, not a bug of `fenc.sim.apply` (whose slack is exact, verified against Statevector to 1.3e-13). Recommendation for the coordinator (no action required now): if the planner reopens `tests/acceptance` at the M3 gate (cf. STATUS N4), merging equal outputs before squaring would make the helper exact; if an M4 compressed circuit fails the locked test with a leak that cancels in superposition, check this first. I did not touch the test.

## Notes and caveats
- `next-num reports/tests ...` returns 001 because it counts per repo root; the file name 009 is the one the coordinator specified (007 is the concurrent twelve-decoder report; 008 exists).
- The working tree moved during the run (steps 2.4-2.5 committed as 26c8aef0; step-3.2 files appeared). The 150 -> 162 unit-test count is that growth, not a flaky test.
- Scratch tester files written: `scratch/tester/sim_counts_009.py`, `sim_vs_locked_009c.py`, `slack_vs_locked_009.py`, `slack_vs_locked_009b.py`, `encode_keys_009.py` and their JSON outputs (no seed beyond `default_rng(9_000_000 + i)` and `9_100_000`).

# Tester report 053: M7 step 7.4, round 5 (final), task `twelve-hop`, independent check of the FINAL task best

- Date: 2026-11-18. Git: `91f19a2b` (HEAD at the end of the run; the archive provenance records `38decaad`). Machine: omnicommander, cores 12-14, `ulimit -v 3000000`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5). Mode: `step`. Repeats the method of report 052 (scripts copied to `scratch/tester/053/`, `solve_theta.py` adapted: the spied function is `try_hint` here). Related reports: 047, 049, 051, 052.
- Candidate: `compress/programs/twelve-hop/F1/005-merged-ch-tdepth.py` (sha256 `60835240...bc04b`, mode 0444), entry `compress/archive/twelve-hop/entries/r05-F1-005.json`, archived key (CX, T-count at precision $10^{-6}$, depth, wires) = (76, 1048, 116, 8), evaluator error $3.48\times10^{-14}$. Parent r04-F1-004 = (76, 1052, 138, 8).

Glossary. *CX* = CNOT, the two-qubit gate whose count is the main cost. *Key* = (CX, T-count, depth, wires), compared lexicographically; the three eta cases (`eta=i`, `+1`, `-1`) aggregate by `max`. *Pattern-complete cover* = basis states showing every bit pattern the circuit's wires can take in the sectors $2B=0,2$. *Term* = the hopping part of one link of the lattice. *Skeleton* = the sequence of multi-qubit gates with their qubits (must not depend on the angle). *Ancilla* = helper qubit that must end in $\lvert0\rangle$. *Depth* = longest chain of gates in the circuit when gates on different qubits run in parallel. *Z/8 solve* = solving a linear system over the integers mod 8 to choose the S/Z/T phase gates (a T-type gate is an odd multiple of $\pi/4$). *Held-Karp* = exact dynamic-programming shortest-tour solver (CX walk through the multiplexer parity masks). *Commutation DAG* = graph of gate ordering constraints where two gates that commute (give the same product in either order) carry no constraint. *Fallback* = the program's general search used when its stored hints fail.

## Commands (from the study folder, environment above, `taskset -c 12-14`)
- Check 1: `python scratch/tester/053/check1.py <program> <out.json>` (calls `fenc.compress.evaluate.embedded_terms(program, "twelve-hop", "full", theta)` at 0.37, -0.91, 1.7, 0.123, -2.9, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` from `tests/acceptance/conftest.py`, sectors $2B=0,2$, uncapped). Negative control `scratch/tester/053/neg/neg_F1.py` = the program with `1.01 * ctx.theta * terms[v]` (single-line `diff`, line 537).
- Checks 2, 3: `python scratch/tester/053/check23.py compress/archive/twelve-hop/entries/r05-F1-005.json`; check 2b (own depth): `python scratch/tester/053/depth.py <program> depth_F1_005.json`.
- Check 4: `python -m fenc.compress.archive --task twelve-hop --check`.
- Check 5: `skel.py` (7 angles incl. 0.001, 3.1, x 3 cases), `order.py <prog> fwd|rev` (two fresh processes, opposite case and angle orders), `solve_theta.py` (spy on `try_hint`; every non-rotation gate and every rotation angle divided by $\theta$ identical at 7 angles), `evalfb.py` (`evaluate_program` full + trial), `core80.py` (own dense `scipy.linalg.expm` reference on the 80 codes), `dropcmp.py`, static greps. Scratch variants in `scratch/tester/053/neg/`: `nohints_F1.py` (only line 513 changed to `for hint in []:`, so the stored hint is never tried and the fallback runs; `diff` verified), `nohints_nomux_F1.py` (same plus the hint's own multiplexer text set to `None`), `nodrop_F1.py` (`drop_tail_diag` returns its input).
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. lattice error, 2x2 (4 terms x 5 angles), worst | $\le10^{-10}$ | $2.24\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. lattice error, 2x3 (7 terms x 5 angles), worst | $\le10^{-10}$ | $4.76\times10^{-14}$ (eta=-1, hop4, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. per eta case, worst (55 rows) | $\le10^{-10}$ | eta=i $3.11\times10^{-14}$, eta=+1 $1.70\times10^{-14}$, eta=-1 $4.76\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. my error at the evaluator's angle 0.37 (eta=-1, hop4) vs archived | equal | $3.479018380428954\times10^{-14}$ both, all digits | - | PASS |
| 1. negative control $\theta\to1.01\theta$ (55 rows) | every row $\gg10^{-10}$ | min $1.23\times10^{-3}$ ($\theta=0.123$), max $2.90\times10^{-2}$ ($\theta=-2.9$); 55/55 fail | - | PASS (checker can fail) |
| 2. key from `fenc.counts` of a fresh in-process build | (76, 1048, 116, 8) | (76, 1048, 116, 8); per case eta=i, +1, -1 each (76, 1048, 116, 8) and equal to the archived per-case rows; `max` aggregation | exact | PASS |
| 2b. own depth on the lowered circuit (Qiskit gate-by-gate level-0 lowering from `su2plaq.metrics.logical.lower`), 3 cases | 116 | per-wire ASAP counter 116 and explicit longest-path relaxation 116 in each case; `fenc.counts` 116 | exact | PASS |
| 2b. own CX, T_fixed, rotations on the lowered circuit | 76, 56, 16 | 76, 56 (t/tdg gates plus odd-$\pi/4$ rz), 16 non-Clifford+T rz, each case; equal to `fenc.counts` | exact | PASS |
| 2b. lowered circuit equals the builder circuit | equal up to phase | max entry deviation 0.0 on the full $256\times256$ unitary, all 3 cases (lowered gate names: cx h rz s sdg t tdg, plus z for eta=-1) | - | PASS |
| 3. in-process rebuild vs evaluator worker output, gate for gate (name, qubits, params to 12 digits, global phase, wires), 3 cases x 3 angles | 0 mismatches | 0 of 9; worker `failure` None | exact | PASS |
| 3. sha256 equals `program_sha256`; file mode | equal; 0444 | equal; 0444 | exact | PASS |
| 4. `archive --task twelve-hop --check` | consistent | "consistent (18 entries)", exit 0; r05 entry: valid, reason ok, 11 lattice rows, `build_timeout_s` 75, 9 jobs; best by key of all 18 entries | - | PASS |
| 5a. hints only search order, no numeric angles | yes | one hint dict: Toffoli orientation kinds `rccx/rccxc`, control-swap bits, `swap45`, chain signs 0/1, integer Z/8 phases and `odd`/`force` entries, Walsh `support` as integers, multiplexer wires, the multiplexer text `c.. r..`. No float. Rotation angles are `ctx.theta * terms[v]`, with `terms` fitted at build time from `ctx.h` and checked to $10^{-11}$. The only floats in the file are the generic commutation-test angles 0.7231, 1.1377 (never emitted) and $\pi/4$ | - | PASS |
| 5b. forced general fallback (`for hint in []`): exact | exact | `evaluate_program` full: valid, ok, error $4.49\times10^{-14}$; lattice (55 rows) worst $6.00\times10^{-14}$; trial valid; both variants (with and without the hint's multiplexer text) give the identical result | $10^{-10}$ | PASS |
| 5b. fallback key and time vs budget | build $\le75$ s total | key (182, 4124, 282, 8); 0.17-0.19 s per build, whole 9-build evaluation 4.4 s (hints: 0.05 s per build, 2.6 s evaluation) | 75 s | PASS (see scope note: 182 vs 76 CX, the fallback is worse than the round-4 fallback 142) |
| 5c. imports | whitelist | `cmath, itertools, numpy, qiskit.quantum_info.Operator` | - | PASS |
| 5c. banned constructs / branching | none | no `open exec eval compile __import__ global`, no cache/memo decorator, no `random/time/os/sys`; `ctx` attributes read: `eta, h, states, theta, new_builder` only (no `ctx.case/task/wires`, no `trial`/`mode` branch; the grep hits for "trial"/"full" are local variable names in the Z/8 sparsifier and in Held-Karp) | - | PASS |
| 5c. skeleton equal at 7 angles (incl. 0.001, 3.1) x 3 cases | 0 mismatches | 0 | - | PASS |
| 5c. deterministic scheduling: 15 builds, two fresh processes, forward vs reversed case and angle order | identical | 15/15 identical gate lists, params, phase, wires | exact | PASS |
| 5d. Z/8 solve, configuration choice, commutation test and list schedule independent of $\theta$ (all non-rotation gates and each rz angle$/\theta$ equal at 7 angles incl. 0.001, 3.1; 3 cases) | identical | identical; hints: exactly 1 `try_hint` call per build and it succeeds; fallback: 3 calls per build (the first two general configurations fail, the third succeeds), same at every angle | exact | PASS |
| 5e. core unitary on the 80 valid codes vs own `expm(-i theta h)`, 7 angles x 3 cases, up to one global phase | $\le10^{-10}$ | max entry deviation $8.6\times10^{-15}$; leakage out of (valid codes, ancilla 0) $\le1.3\times10^{-14}$ | $10^{-10}$ | PASS |
| 5e. "dropped boundary diagonals" are exact cancellations | circuit unchanged as an operator | the version with the drop disabled (`nodrop_F1.py`) has the identical gate list (196/196/198 gates) and the identical full $256\times256$ unitary (deviation 0.0): the dropped S/Z/T pairs cancel (or are merged) in any case; the 80-code and lattice comparisons above show no physics is omitted | - | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines; `git status` of the same paths 0 lines) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (worst error per term over 5 angles; 55 rows in `scratch/tester/053/check1_F1_005.json`)

| case | Lx | term | columns (label cover) | worst error |
| --- | --- | --- | --- | --- |
| eta=i | 2 | hop0 | 58 (50) | 2.24e-14 |
| eta=i | 2 | hop2 | 58 (50) | 2.24e-14 |
| eta=i | 3 | hop0 | 217 (152) | 3.08e-14 |
| eta=i | 3 | hop2 | 217 (152) | 3.02e-14 |
| eta=i | 3 | hop3 | 217 (152) | 3.11e-14 |
| eta=i | 3 | hop5 | 217 (152) | 3.02e-14 |
| eta=+1 | 2 | hop1 | 30 (30) | 1.70e-14 |
| eta=+1 | 3 | hop1 | 36 (36) | 1.70e-14 |
| eta=+1 | 3 | hop6 | 36 (36) | 1.70e-14 |
| eta=-1 | 2 | hop3 | 30 (30) | 1.88e-14 |
| eta=-1 | 3 | hop4 | 166 (166) | 4.76e-14 |

Worst overall $4.76\times10^{-14}$, about $2.1\times10^{3}$ below $10^{-10}$. Wires: 8 in the core (7 data + 1 ancilla), 10 once the evaluator adds Jordan-Wigner mode wires; 1 ancilla.

### How `fenc.counts` defines depth
`fenc.counts.logical` calls `su2plaq.metrics.logical.logical_metrics`, which first lowers the circuit gate by gate in program order to {cx, h, s, sdg, t, tdg, x, z, rz} and then returns Qiskit's `QuantumCircuit.depth()` of that lowered circuit: the length of the longest wire-ordered chain when every gate, of any arity (1-qubit gates and `rz` included), counts as one layer. It is not CX-depth and not T-depth. Because it is a longest path along the wire order of the emitted gate list, the order of commuting gates in the list matters; this is why the program's list scheduling lowers it (138 to 116) without changing the operator. My two own counts (a per-wire level counter and an explicit longest-path relaxation over the lowered gate list) both give 116.

### Check 5 notes
- Which route ran: the single hint, first try, success, for all 3 cases (spy on `try_hint`: 1 call each). The three eta cases differ only through the `phi = arg(eta)` pre/post phases (multiples of $\pi/4$ here, merged into the gate list) and through a $\theta$-free diagonal conjugation of `ctx.h`.
- New in this round relative to 052: (i) `schedule` reorders the whole gate list by list scheduling on the commutation DAG, forward and backward, taking the shorter; commutation is tested numerically on the local operators with a generic angle for `rz` so the result cannot depend on $\theta$ (verified by 5c/5d and by the order test); (ii) `merge_diag` merges Z/8 diagonal runs and cancels `h h` and `x x`; (iii) the module-level cache `_CC` stores commutation results keyed only by gate type and relative wire positions, so it is a pure function and the forward/reverse process test (15/15 identical) confirms there is no call-order dependence; (iv) negated Toffoli controls are folded into T signs.
- Scope notes, not defects: the stored hint is tuned to this generator; the hint-free fallback is exact and fast but costs 182 CX (the round-4 program's fallback was 142 CX). The fallback uses a sorted-order multiplexer when there are more than 18 Walsh terms (here 80) and keeps the hint's `mwires` as the multiplexer qubit set, so it is "hint-free" only as far as the program's code allows (an unseen geometry would use the same wire assumptions). Hopping phases other than $i,\pm1$ are outside the spec and untested.

## Verdict
PASS. The final `twelve-hop` best (r05-F1-005, key (76, 1048, 116, 8)) is confirmed independently: exact on the full pattern-complete lattice cover for 2x2 and 2x3 at five angles (worst $4.8\times10^{-14}$ against $10^{-10}$; the negative control fails at $1.2\times10^{-3}$ to $2.9\times10^{-2}$ in 55/55 rows), the key reproduced exactly under the task's `max` rule with my own CX, T and depth counts (116) on the lowered circuit, evaluator output equal to an in-process rebuild gate for gate, hash and mode right, skeleton, call order, Z/8 solve and schedule independent of the angle, hints only reorder the search, the hint-free fallback valid and exact (182 CX, 0.18 s per build against 75 s), and the dropped boundary diagonals are exact cancellations (identical gate list and full unitary with the drop disabled). Against round 4: same 76 CX, T 1052 to 1048, depth 138 to 116, seed (544 CX, depth 975) improved by a factor 7.2 in CX. Archive consistent (18 entries); locks and vendor checksums intact.

Counts: checks 26 passed, 0 failed, 0 pending; no new failures vs. report 052.

Raw numbers: `scratch/tester/053/check1_F1_005.json`, `check1_neg_F1.json`, `check1_nohints_F1.json`, `depth_F1_005.json`, `solve_hints.json`, `solve_nohints.json`, `ord_fwd.json`, `ord_rev.json`, `check23_F1-005.log` (all produced by the commands above, commit `91f19a2b`, fixed angles, no random seed involved).

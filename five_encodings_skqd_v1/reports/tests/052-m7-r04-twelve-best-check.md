# Tester report 052: M7 step 7.4, round 4, task `twelve-hop`, independent check of the new task best

- Date: 2026-11-18. Git: `60e9feb0` (study folder has uncommitted round-4 files; the archive provenance records `68e28210`/`f7b061f0`/`1ce2a7bf`). Machine: omnicommander, cores 12-14, `ulimit -v 3000000`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5). Mode: `step`. Repeats the method of report 051 (scripts copied to `scratch/tester/052/`). Related reports: 047, 049, 051.
- Candidate: `compress/programs/twelve-hop/F1/004-free-cs-exact-tour.py`, entry `compress/archive/twelve-hop/entries/r04-F1-004.json`, archived key (CX, T-count at precision $10^{-6}$, depth, wires) = (76, 1052, 138, 8), evaluator error $3.21\times10^{-14}$. Parent r03-F1-003 (82, 1054, 150, 8).

Glossary. *CX* = CNOT, the two-qubit gate whose count is the main cost. *Key* = (CX, T-count, depth, wires), compared lexicographically; the three eta cases (`eta=i`, `+1`, `-1`) aggregate by `max`. *Pattern-complete cover* = basis states showing every bit pattern the circuit's wires can take in the sectors $2B=0,2$. *Term* = the hopping part of one link of the lattice. *Skeleton* = the sequence of multi-qubit gates with their qubits (must not depend on the angle). *Ancilla* = helper qubit that must end in $\lvert0\rangle$. *Walsh term* = one parity-controlled $R_z$ rotation of a multiplexer. *Held-Karp* = exact dynamic-programming solver for the shortest tour through a set of points (here the CX walk through the multiplexer parity masks). *Z/8 solve* = solving a linear system over integers mod 8 to pick the S/Z/T phase gates that cancel the relative phases of the Toffoli variants. *T-type phase* = an odd multiple of $\pi/4$ (T or Tdg gate).

## Commands (from the study folder, environment above)
- Check 1: `python scratch/tester/052/check1.py <program> <out.json>` for the four `004` programs (calls `fenc.compress.evaluate.embedded_terms(program, "twelve-hop", "full", theta)` for the 5 angles 0.37, -0.91, 1.7, 0.123, -2.9, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` from `tests/acceptance/conftest.py`, sectors $2B=0,2$, uncapped). Negative control: `scratch/tester/052/neg/neg_F1.py` = F1-004 with `b.rz(1.01 * ctx.theta * terms[m], 6)` (only that line differs, verified by `diff`).
- Checks 2, 3: `python scratch/tester/052/check23.py compress/archive/twelve-hop/entries/r04-<F1|F2|F3|F4>-004.json`.
- Check 4: `python -m fenc.compress.archive --task twelve-hop --check`.
- Check 5: `skel.py` (skeleton at 7 angles incl. 0.001, 3.1, x 3 cases, all four programs), `order.py <prog> fwd|rev` (two fresh processes, opposite orders), `solve_theta.py <prog> <out.json>` (spies on `try_config`; every non-rotation gate and every rotation angle divided by $\theta$ identical at 7 angles; build times) on F1-004 and on `neg/nohints_F1.py` (F1-004 with `HINTS = []`, the hint dict kept as `_UNUSED`), `evalfb.py` (`evaluate_program` in full and trial mode), and static greps.
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. F1-004 lattice error, 2x2 (4 terms x 5 angles), worst | $\le10^{-10}$ | $1.62\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. F1-004 lattice error, 2x3 (7 terms x 5 angles), worst | $\le10^{-10}$ | $3.71\times10^{-14}$ (eta=-1, hop4, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. F1-004 per eta case, worst | $\le10^{-10}$ | eta=i $2.75\times10^{-14}$, eta=+1 $1.21\times10^{-14}$, eta=-1 $3.71\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. my error at the evaluator's angle 0.37 vs archived error | equal | $3.212445106889986\times10^{-14}$ both (first 16 digits) | - | PASS |
| 1. negative control $\theta\to1.01\theta$ (55 rows) | $\gg10^{-10}$ every row | min $1.23\times10^{-3}$ ($\theta=0.123$), max $2.90\times10^{-2}$ ($\theta=-2.9$); 55/55 fail | - | PASS (checker can fail) |
| 1. F2-004 worst 2x2 / 2x3; per case i / +1 / -1 | $\le10^{-10}$ | $1.04\times10^{-14}$ / $4.00\times10^{-14}$; $2.41\times10^{-14}$, $9.3\times10^{-15}$, $4.00\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. F3-004 (fixed gate list; theta, arg eta only) worst 2x2 / 2x3; per case | $\le10^{-10}$ | $2.33\times10^{-14}$ / $4.74\times10^{-14}$; $3.25\times10^{-14}$, $1.96\times10^{-14}$, $4.74\times10^{-14}$: all three eta cases exact | $10^{-10}$ | PASS |
| 1. F4-004 (fixed gate list; theta, arg eta only) worst 2x2 / 2x3; per case | $\le10^{-10}$ | $1.02\times10^{-14}$ / $3.59\times10^{-14}$; $2.50\times10^{-14}$, $8.9\times10^{-15}$, $3.59\times10^{-14}$: all three eta cases exact | $10^{-10}$ | PASS |
| 2. key from `fenc.counts` of a fresh in-process build, F1-004 | (76, 1052, 138, 8) | (76, 1052, 138, 8), each of the 3 cases equal archived per-case | exact | PASS |
| 2. same for F2, F3, F4 | (96,1104,181,9), (107,1200,192,8), (96,1102,180,8) | all three equal exactly, per case too | exact | PASS |
| 3. in-process rebuild vs evaluator worker output, gate for gate (name, qubits, params to 12 digits, global phase, wires), 3 cases x 3 angles, per entry | 0 mismatches | 0 of 9 for each of F1, F2, F3, F4; worker `failure` None | exact | PASS |
| 3. sha256 equals `program_sha256`; mode | equal; 0444 | equal and 0444 for all 4 | exact | PASS |
| 4. `archive --task twelve-hop --check` | consistent | "consistent (17 entries)", exit 0 | - | PASS |
| 4. r04 entries: `valid` true, `reason` ok, 11 lattice rows each, `build_timeout_s` 75, 9 jobs | worst lattice error $\le10^{-10}$ | F1 $3.21\times10^{-14}$, F2 $3.60\times10^{-14}$, F3 $4.30\times10^{-14}$, F4 $3.11\times10^{-14}$ | $10^{-10}$ | PASS |
| 5a. hints only search order, no numeric angles | yes | one hint dict: Toffoli kinds, control swaps (0/1), `odd` = (position, wire, k) with integer k mod 8 (T-type phase gate choice), chain signs 0/1, multiplexer wires, Walsh-term indices; no angle. The rotation angles are `ctx.theta * terms[m]`, with `terms` fitted at build time from `ctx.h`, then checked to $10^{-11}$ | - | PASS |
| 5b. forced general fallback (hints disabled, scratch copy): exact | exact | `evaluate_program` full: valid, ok, error $3.47\times10^{-14}$; lattice worst $4.85\times10^{-14}$ (55 rows); trial valid | $10^{-10}$ | PASS |
| 5b. fallback key and time against the budget | build $\le75$ s total | key (142, 5180, 271, 8); max 0.13 s per build, whole 9-build evaluation 4.6 s (with hints 0.11 s per build, 3.3 s evaluation) | 75 s | PASS (142 CX vs 76 with hints: the hints buy 66 CX; the fallback still beats the seed 544 but not the previous best 82) |
| 5c. imports | whitelist | `cmath, itertools, numpy, qiskit.quantum_info.Operator` (all in the allowed list; evaluator accepted it) | - | PASS |
| 5c. banned constructs, branching, caches | none | no `open/exec/eval/compile/__import__`, no `global`, no cache/memo; only `ctx.eta`, `ctx.states`, `ctx.h`, `ctx.theta`, `ctx.new_builder` read (no `ctx.case/task/wires`); no trial/full switch (the grep hits for "full" are the integer `full = N - 1` in Held-Karp); module state is constants only | - | PASS |
| 5c. skeleton equal at 7 angles (incl. 0.001, 3.1) x 3 cases | 0 mismatches | 0 for F1, F2, F3, F4 | - | PASS |
| 5c. caches/call-order independence: 15 builds in two fresh processes, forward vs reversed order, F1-004 | identical | identical (15/15) | exact | PASS |
| 5d. Z/8 solve and configuration choice independent of $\theta$: all non-rotation gates and every rotation angle $/\theta$ equal at 7 angles incl. 0.001 and 3.1, 3 cases (hints and fallback) | identical | identical; exactly 1 configuration tried per build and it succeeded (hints: first hint; fallback: first general configuration, 4 rccxc + 1 rccx, no swaps) | exact | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines; `git status` of the same paths also 0 lines) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail for F1-004 (worst error per term over 5 angles; 55 rows in `scratch/tester/052/check1_F1_004.json`)

| case | Lx | term | columns (label cover) | worst error |
| --- | --- | --- | --- | --- |
| eta=i | 2 | hop0 | 58 (50) | 1.62e-14 |
| eta=i | 2 | hop2 | 58 (50) | 1.62e-14 |
| eta=i | 3 | hop0 | 217 (152) | 2.56e-14 |
| eta=i | 3 | hop2 | 217 (152) | 2.47e-14 |
| eta=i | 3 | hop3 | 217 (152) | 2.75e-14 |
| eta=i | 3 | hop5 | 217 (152) | 2.36e-14 |
| eta=+1 | 2 | hop1 | 30 (30) | 1.21e-14 |
| eta=+1 | 3 | hop1 | 36 (36) | 1.21e-14 |
| eta=+1 | 3 | hop6 | 36 (36) | 1.21e-14 |
| eta=-1 | 2 | hop3 | 30 (30) | 1.19e-14 |
| eta=-1 | 3 | hop4 | 166 (166) | 3.71e-14 |

Worst overall $3.71\times10^{-14}$, about $2.7\times10^{3}$ below $10^{-10}$. Wires: 8 (7 data + 1 ancilla) in the core, 10 once the evaluator adds Jordan-Wigner mode wires. Ancillas: F1 1, F2 2, F3 1, F4 1. The other three programs have 55 rows each in `check1_F{2,3,4}_004.json` (per-case worst in the table above).

### Check 5 notes
- Which hint ran: the single hint, first try, success, for all 3 cases (spy on `try_config`: 1 call each). The 3 eta cases share the multiplexer ($16$ Rz) and the frame; eta enters only through the $p(\mp\arg\eta)$ gates on $x_0,x_1$ and through a theta-free diagonal conjugation of `ctx.h`.
- The multiplexer tour is `held_karp` when there are $\le18$ terms (16 here), else greedy + 2-opt (fallback only: 80 terms, 142 CX). Held-Karp is deterministic (no randomness, no cache).
- The program is not a fixed circuit: it derives the frame phases and multiplexer from the case's `ctx.h` and `ctx.states` at build time. Those do not depend on $\theta$, so the structure cannot; verified by 5c/5d.
- F2-004 has an internal fallback to `ctx.baseline()` (the production circuit) if its exactness self-test fails; not used on these cases (key 96/1104/181/9 equals the evaluator's). F3-004 and F4-004 read only `ctx.theta` and `ctx.eta` (F3 also `ctx.h`, `ctx.states`); F4-004 reads nothing else, so its gate list is fixed, and it is exact for all three eta cases ($\le3.6\times10^{-14}$).
- Scope note, not a defect: the hint list is tuned to the 80-state generator of these cases; the fallback is exact but 66 CX worse; hopping phases other than $i,\pm1$ are untested (outside the spec).

## Verdict
PASS. The new `twelve-hop` best (r04-F1-004, key (76, 1052, 138, 8)) is confirmed independently: exact on the full pattern-complete lattice cover for 2x2 and 2x3 at five angles (worst $3.7\times10^{-14}$ against $10^{-10}$; the negative control fails at $1.2\times10^{-3}$ to $2.9\times10^{-2}$ in 55/55 rows), the key reproduced exactly under the task's `max` rule, evaluator output equals an in-process rebuild gate for gate, hash and mode right, skeleton, call order and Z/8 solve independent of the angle, hints only reorder the search, and the hint-free fallback is valid and exact (142 CX, 0.13 s per build against 75 s). It improves the round-3 best (82 CX) by 6 CX (7.3%), the seed (544) by a factor 7.2. The other three round-4 entries (F2 96, F4 96, F3 107 CX) also reproduce exactly and are exact for all three eta cases; archive consistent (17 entries); locks intact.

Counts: checks 25 passed, 0 failed, 0 pending; no new failures vs. report 051.

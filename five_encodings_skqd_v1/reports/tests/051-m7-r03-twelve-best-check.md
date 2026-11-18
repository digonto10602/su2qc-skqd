# Tester report 051: M7 step 7.4, round 3, task `twelve-hop`, independent check of the new task best

- Date: 2026-11-18. Git: `778ab86a` plus uncommitted round-3 programs, entries and index (dirty study folder). Machine: omnicommander, cores 12-14, `ulimit -v 3000000`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5). Mode: `step`. Repeats the method of report 049 (scripts copied to `scratch/tester/051/`).
- Related reports: 047 and 049 (same check, rounds 1 and 2 of this task). Raw numbers: `scratch/tester/051/*.json|*.log`.
- Candidate: `compress/programs/twelve-hop/F1/003-z8-rccx-frame.py`, entry `compress/archive/twelve-hop/entries/r03-F1-003.json`, archived key (CX, T-count at precision $10^{-6}$, depth, wires) = (82, 1054, 150, 8), evaluator error $3.18\times10^{-14}$. Previous best (r02-F4-002) was (102, 1112, 156, 10); seed (544, 1932, 975, 12).

Glossary. *CX* = CNOT gate, the two-qubit gate whose count is the main cost. *Key* = (CX, T-count, depth, wires), compared lexicographically; for this task the three cases `eta=i`, `eta=+1`, `eta=-1` aggregate by `max` (script asserts `task.aggregate == "max"`). *Pattern-complete cover* = basis states showing every bit pattern the circuit's wires can take in the sectors $2B=0,2$. *Term* = the hopping part of one link. *Skeleton* = the sequence of multi-qubit gates with their qubits (must not depend on the angle). *Ancilla* = helper qubit that must end in $\lvert0\rangle$. *Walsh term* = one parity-controlled $R_z$ rotation of a multiplexer. *Z/8 solve* = solving a linear system over integers mod 8 to find which S/Z/T-type phase gates cancel the relative phases left by the Toffoli variants.

## Commands (from the study folder, with the environment above)
- Check 1: `python scratch/tester/051/check1.py <program> <out.json>` (`fenc.compress.evaluate.embedded_terms(program, "twelve-hop", "full", theta)` per angle; LOCKED `conftest.pattern_cover` and `conftest.term_error` from `tests/acceptance/conftest.py` loaded directly; sectors $2B=0,2$; uncapped; angles 0.37, -0.91, 1.7, 0.123, -2.9). Negative control: same on `scratch/tester/051/neg/neg_F1.py` (copy with `b.rz(1.01 * ctx.theta * ...)`, diff shown in the log of this run). Run on F1, F2, F3, F4 `003`.
- Checks 2 and 3: `python scratch/tester/051/check23.py compress/archive/twelve-hop/entries/r03-<F1|F4|F2|F3>-003.json`.
- Check 4: `python -m fenc.compress.archive --task twelve-hop --check`.
- Check 5: `skel.py` (skeleton at 7 angles incl. 0.001, 3.1, 3 cases), `order.py <p> fwd|rev` (call-order independence), `solve_theta.py <program> <out.json>` (theta-independence of every non-rotation gate and of every rotation angle divided by theta, number of configurations tried, build time; run on the program and on the hints-disabled copy `neg/nohints_F1.py`), `evaluate.evaluate_program` on the hints-disabled copy, `check1.py` on it.
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. F1-003 lattice error 2x2 (4 terms x 5 angles), worst | $\le10^{-10}$ | $1.54\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. F1-003 lattice error 2x3 (7 terms x 5 angles), worst | $\le10^{-10}$ | $3.81\times10^{-14}$ (eta=-1, hop4, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. at the evaluator's angle 0.37 my worst equals the archive's | equal | $3.183197575855109\times10^{-14}$ = archived error | - | PASS |
| 1. negative control $\theta\to1.01\theta$ (F1-003 copy), 55 rows | $\gg10^{-10}$ in every row | min $1.23\times10^{-3}$ ($\theta=0.123$), max $2.90\times10^{-2}$ ($\theta=-2.9$) | - | PASS (checker can fail) |
| 1. F2-003 worst 2x2 / 2x3; per case eta=i / +1 / -1 | $\le10^{-10}$ | $1.04\times10^{-14}$ / $3.96\times10^{-14}$; $2.98\times10^{-14}$, $1.00\times10^{-14}$, $3.96\times10^{-14}$ | $10^{-10}$ | PASS (all 3 eta cases exact) |
| 1. F3-003 worst 2x2 / 2x3 | $\le10^{-10}$ | $2.08\times10^{-14}$ / $4.06\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. F4-003 worst 2x2 / 2x3 | $\le10^{-10}$ | $1.08\times10^{-14}$ / $3.77\times10^{-14}$ | $10^{-10}$ | PASS |
| 2. key by `fenc.counts` from a fresh in-process build, F1-003 | (82, 1054, 150, 8) | (82, 1054, 150, 8); per-case rows equal archived (82/1054/150/8 in each of 3 cases) | exact | PASS |
| 2. same for F4-003, F2-003, F3-003 | (100,1104,181,10), (99,1112,176,9), (122,1212,191,8) | all three equal exactly, per case too | exact | PASS |
| 3. in-process rebuild vs evaluator worker output, gate for gate (name, qubits, params to 12 digits, global phase, wire count), 3 cases x 3 angles, each of the 4 entries | 0 mismatches | 0 of 9 for each of F1, F4, F2, F3 (worker `failure` None) | exact | PASS |
| 3. sha256 equals `program_sha256` | equal | equal for all 4 (F1: `6938f851...7f9c7`) | exact | PASS |
| 3. program file mode | 0444 | 0444 for all 4 | exact | PASS |
| 4. `archive --task twelve-hop --check` | consistent | "consistent (13 entries)", exit 0 | - | PASS |
| 4. r03 entries: `valid` true, `reason` ok, 11 lattice rows each, cover `pattern`, build limit | worst lattice err $\le10^{-10}$ | F1 $3.18\times10^{-14}$, F4 $3.50\times10^{-14}$, F2 $3.52\times10^{-14}$, F3 $3.25\times10^{-14}$; all `pattern`, `build_timeout_s` 75.0, 9 jobs | $10^{-10}$ | PASS |
| 5a. hints set only search order, no numeric angles | yes | yes (see below) | - | PASS |
| 5b. forced general fallback (hints disabled, scratch copy): valid, exact | exact | `evaluate_program` valid/ok, error $3.39\times10^{-14}$; lattice worst $4.82\times10^{-14}$ | $10^{-10}$ | PASS |
| 5b. fallback key and wall time against the budget | build $\le$ 75 s total (30 s + 5 s x 9) | key (148, 5182, 277, 8); max 0.113 s per build, whole 9-build evaluation 3.87 s; with hints 0.04 s per build | 75 s | PASS (CX 148 vs 82 with hints; the fallback still beats the seed 544, not the round-2 best 102) |
| 5c. imports / banned constructs / branching / caches | none | imports: `cmath, itertools, numpy, qiskit.quantum_info.Operator` (all whitelisted; the vendored scanner accepted it); no `open/exec/eval/compile/__import__`; no `global`, no cache or module mutable state; no `ctx.case/task/wires`, no trial/full branching | - | PASS |
| 5c. skeleton equal at 7 angles (incl. 0.001, 3.1) x 3 cases | 0 mismatches | 0 for F1, F2, F3, F4 | - | PASS |
| 5c. call-order independence: 15 builds (3 cases x 5 angles) in two fresh processes, forward vs fully reversed order, F1-003 | identical | identical (15 of 15) | exact | PASS |
| 5d. Z/8 solve and config choice independent of $\theta$: all non-rotation gates and every rotation angle $/\theta$ equal at 7 angles incl. 0.001 and 3.1, 3 cases (hints and fallback) | identical | identical; exactly 1 configuration tried per build, it succeeded | exact | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines; `git status` of same paths also empty) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail for F1-003 (worst error per term over 5 angles; $g^2=4$, $m=0.75$; 55 rows in `scratch/tester/051/check1_F1_003.json`)

| case | Lx | term | columns (label cover) | worst error |
| --- | --- | --- | --- | --- |
| eta=i | 2 | hop0 | 58 (50) | 1.54e-14 |
| eta=i | 2 | hop2 | 58 (50) | 1.54e-14 |
| eta=i | 3 | hop0 | 217 (152) | 2.39e-14 |
| eta=i | 3 | hop2 | 217 (152) | 2.36e-14 |
| eta=i | 3 | hop3 | 217 (152) | 2.67e-14 |
| eta=i | 3 | hop5 | 217 (152) | 2.21e-14 |
| eta=+1 | 2 | hop1 | 30 (30) | 1.17e-14 |
| eta=+1 | 3 | hop1 | 36 (36) | 1.17e-14 |
| eta=+1 | 3 | hop6 | 36 (36) | 1.17e-14 |
| eta=-1 | 2 | hop3 | 30 (30) | 1.19e-14 |
| eta=-1 | 3 | hop4 | 166 (166) | 3.81e-14 |

Worst overall $3.81\times10^{-14}$, about $2.6\times10^{3}$ below $10^{-10}$. Wires of the embedded circuits: 8 (data 7 plus 1 ancilla) for the core, 10 (2x2) and 8/10 (2x3 rows with Jordan-Wigner mode wires added by the evaluator); 1 ancilla. F2-003 has 2 ancillas, F3-003 1, F4-003 3.

### Check 5: reading `003-z8-rccx-frame.py`
- (a) Hints. `HINTS` has two entries, each only: a tuple of Toffoli kinds (`rccx`, `rccxc` = complex-conjugated rccx, `ccx`), a swap-of-controls tuple, an optional inserted `cs` gate position, a chain-`sign` vector (integers 0/1, a sign of a chain centre), the multiplexer wires and a `support` (list of Walsh-term indices). No rotation angle appears anywhere; the rotation angles are `ctx.theta * terms[m]` with `terms` solved from `ctx.h` at build time (a theta-free target, `val = 2 * G[...].real`). Hints are verified at build time: the phase solve must succeed, the transformed generator must be of pivot form and real, and the Walsh fit must reproduce the target to $10^{-11}$; otherwise the code falls to the general search (3 Toffoli-kind families x 32 control swaps, sign free, full $2^7$ Walsh basis). The `support` is a hint only: if the fit on it fails the code refits on the full basis.
- Which hint ran: for all 3 cases the first hint, first try (spy on `try_config`: 1 call, success).
- (b) Fallback with hints disabled (`HINTS = []` in `scratch/tester/051/neg/nohints_F1.py`): the very first general configuration (4 rccx + 1 ccx, no swaps) already works for all three cases; 80 rotations, 148 CX, T-count 5182, depth 277; exact (evaluator `valid`, lattice $4.8\times10^{-14}$). So the general path is real and exact, it is just 66 CX worse, and the hints are what buy the gain.
- (c) Imports whitelisted (`qiskit.quantum_info.Operator` is allowed by the root name `qiskit`; used only to read the frame unitary at build time, i.e. a build-time simulation of an 8-qubit circuit). `ctx` fields read: `eta`, `states`, `h`, `theta`, `new_builder`. Reading `ctx.states` and `ctx.h` is allowed by the spec ("everything about the problem comes through `ctx`") but note the program is not a fixed circuit: it derives the frame phases and multiplexer from the case's generator at build time. Because `h` and `states` do not depend on $\theta$, the structure cannot; verified below. There is no `ctx.case` and no trial/full switch; module-level state is constants only; no caching.
- (d) Z/8 solve: `solve_mod8` is a deterministic Smith-type elimination over $\mathbb{Z}/8$; its input matrix comes from the code trajectories of the valid states `S` (theta-free) and the chain structure of `h1` (theta-free), and with a hint the chain signs are given, so a solution exists and is unique in procedure. It did not fail in any of the 3 cases x 7 angles (1 configuration tried and succeeded every time) and the resulting gate list is identical at 0.001, 3.1 and the other angles (check 5d). Angle-independence is therefore by construction and by test. The only data it reads is `h` and `states`, which are identical between angles for a given case; it differs between cases (eta changes `h1` only through a diagonal conjugation, and the program handles the phase `eta` by $p(-\varphi)$, $p(\varphi)$ outside).
- Scope notes (not defects): the hint list is tuned to the 80-state generator of these cases; for another generator the program would use the fallback, as shown valid and exact; hopping phases other than $i,\pm1$ are untested (outside the spec).

## Verdict
PASS. The new `twelve-hop` best (r03-F1-003, key (82, 1054, 150, 8)) is confirmed independently: exact on the full pattern-complete lattice cover for 2x2 and 2x3 at five angles (worst $3.8\times10^{-14}$ against $10^{-10}$; negative control fails at $1.2\times10^{-3}$ to $2.9\times10^{-2}$), key reproduced exactly with the task's `max` rule, evaluator output equals an in-process rebuild gate for gate, hash and mode right, skeleton and call order independent of the angle, and the general fallback is valid and builds in 0.11 s. It improves the round-2 best (102 CX) by 20 CX (19.6%) and the seed (544) by a factor 6.6. The other three round-3 entries (F2 99, F4 100, F3 122 CX) also reproduce exactly and are consistent (all three eta cases exact for F2-003); the archive is consistent (13 entries); locks intact.

Counts: checks 24 passed, 0 failed, 0 pending; no new failures vs. report 050.

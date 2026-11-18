# Tester report 049: M7 step 7.4, round 2, task `twelve-hop`, independent check of the new task best

- Date: 2026-11-17. Git: `49e933d4` plus uncommitted round-2 programs and archive entries (dirty study folder). Machine: omnicommander, cores 12-14, `ulimit -v 3000000`, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5). Mode: `step`.
- Related reports: 043-048 (047 is the same check for round 1 of this task). Raw numbers: `scratch/tester/049/*.json|*.log`. (`~/.claude/bin/next-num` returned 001 for this folder; I used the number 049 the caller gave.)
- Candidate: `compress/programs/twelve-hop/F4/002-relay-tau-rccx-weakframe.py`, entry `compress/archive/twelve-hop/entries/r02-F4-002.json`, archived key (CX, T(1e-6), depth, wires) = (102, 1112, 156, 10), evaluator error $3.78\times10^{-14}$. Previous best (round 1) (134, 1128, 183, 10); seed (544, 1932, 975, 12).

Glossary. *CX* = CNOT gate, the two-qubit gate whose count is the main cost. *Key* = (CX, T-count at precision $10^{-6}$, depth, wires), compared lexicographically. *Aggregation rule of this task* = `max` over the three cases (`eta=i`, `eta=+1`, `eta=-1`) for CX and T, maximum for depth and wires (spec table and `task.aggregate == "max"`). Round-1 twelve-hop (report 047) used `max`; `spinnet-hop` (report 048) uses `sum` over its 21 cases, which is where the slip in 048 came from. The script `check23.py` here asserts `aggregate == "max"` and printed it. *Pattern-complete cover* = the set of basis states showing every bit pattern the circuit's wires can take in the sectors $2B=0,2$, not only the "label" patterns. *Term* = the hopping part of one link. *Skeleton* = the sequence of multi-qubit gates with their qubits. *Ancilla* = helper qubit that must end in $\lvert 0\rangle$.

## Commands (from the study folder, with the environment above)
- Check 1: `python scratch/tester/049/check1.py <program> <out.json>` (same method as 047: `fenc.compress.evaluate.embedded_terms(program, "twelve-hop", "full", theta)` for each angle, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` from `tests/acceptance/conftest.py` loaded directly; both sectors $2B=0,2$; uncapped; angles 0.37, -0.91, 1.7, 0.123, -2.9). Negative control: same script on `scratch/tester/049/neg/neg_F4.py` (copy in scratch with $\theta\to1.01\,\theta$).
- Checks 2 and 3: `python scratch/tester/049/check23.py compress/archive/twelve-hop/entries/r02-<F4|F2|F1|F3>-002.json`.
- Check 4: `python -m fenc.compress.archive --task twelve-hop --check`.
- Check 5 extras: `skel.py <program>` (skeleton at 7 angles incl. 0.001, 3.1 x 3 cases), `order.py <program> fwd|rev <out.json>` (call-order), and the ancilla-remap control `scratch/tester/049/neg/remap_F4.py` run through `check1.py`.
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. lattice error 2x2 (4 terms x 5 angles), worst | $\le10^{-10}$ | $1.14\times10^{-14}$ | $10^{-10}$ | PASS |
| 1. lattice error 2x3 (7 terms x 5 angles), worst | $\le10^{-10}$ | $4.23\times10^{-14}$ (eta=-1, hop4, $\theta=1.7$) | $10^{-10}$ | PASS |
| 1. at the evaluator's angle 0.37 my worst equals the archive's | equal | $3.78\times10^{-14}$ = archived error | - | PASS |
| 1. negative control ($\theta\to1.01\theta$) | $\gg10^{-10}$ in every term | $3.70\times10^{-3}$ (0.37) up to $2.90\times10^{-2}$ (-2.9), all 55 rows | - | PASS (checker can fail) |
| 2. key from a fresh in-process build, `fenc.counts`, F4-002 | (102, 1112, 156, 10) | (102, 1112, 156, 10); per-case rows equal (102, 1112, 156, 10 in all 3 cases) | exact | PASS |
| 2. same for F2-002, F1-002, F3-002 | (104,1110,195,9), (128,910,220,10), (130,1852,222,8) | all three equal exactly, per case too | exact | PASS |
| 3. in-process rebuild vs evaluator worker output, gate for gate (name, qubits, params to 12 digits, global phase, wire count), 3 cases x 3 angles, each of the 4 entries | 0 mismatches | 0 of 9 for each of F4, F2, F1, F3 | exact | PASS |
| 3. sha256 equals `program_sha256` | equal | equal for all 4 (F4: `28cf3a3b...93e2b`) | exact | PASS |
| 3. program file mode | 0444 | 0444 for all 4 | exact | PASS |
| 4. `archive --task twelve-hop --check` | consistent | "consistent (9 entries)", exit 0 | - | PASS |
| 4. r02 entries: `valid` true, `reason` ok, 11 lattice rows each, cover `pattern`, worst archived lattice error | $\le10^{-10}$ | F4 $3.78\times10^{-14}$, F2 $4.07\times10^{-14}$, F1 $3.52\times10^{-14}$, F3 $3.09\times10^{-14}$ | $10^{-10}$ | PASS |
| 5. program read by hand (below); skeleton equal at 7 angles x 3 cases | 0 mismatches | 0 | - | PASS |
| 5. call-order independence: 15 builds (3 cases x 5 angles) in two fresh processes, forward vs fully reversed order | identical | identical (15 of 15) | exact | PASS |
| 5. ancilla remap control: ancillas moved to wires 8, 9, 10 in reversed order (a dummy ancilla takes wire 7) | same error | worst 2x2 $1.14\times10^{-14}$, 2x3 $4.23\times10^{-14}$ (identical to the original to all printed digits) | $10^{-10}$ | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines; `git status` of the same paths also empty) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (worst error per term over the 5 angles; $g^2=4$, $m=0.75$; 55 rows in `scratch/tester/049/check1_F4.json`)

| case | Lx | term | columns (label cover) | worst error |
| --- | --- | --- | --- | --- |
| eta=i | 2 | hop0 | 58 (50) | 1.14e-14 |
| eta=i | 2 | hop2 | 58 (50) | 1.14e-14 |
| eta=i | 3 | hop0 | 217 (152) | 2.05e-14 |
| eta=i | 3 | hop2 | 217 (152) | 2.72e-14 |
| eta=i | 3 | hop3 | 217 (152) | 2.74e-14 |
| eta=i | 3 | hop5 | 217 (152) | 2.15e-14 |
| eta=+1 | 2 | hop1 | 30 (30) | 1.01e-14 |
| eta=+1 | 3 | hop1 | 36 (36) | 1.01e-14 |
| eta=+1 | 3 | hop6 | 36 (36) | 1.01e-14 |
| eta=-1 | 2 | hop3 | 30 (30) | 1.01e-14 |
| eta=-1 | 3 | hop4 | 166 (166) | 4.23e-14 |

Worst overall $4.23\times10^{-14}$, about $2.4\times10^{3}$ below $10^{-10}$. Per angle the worst is 3.78e-14, 3.94e-14, 4.23e-14, 3.77e-14, 4.22e-14. Embedded circuits have 10 wires (2x2) and 12 wires (2x3: two extra Jordan-Wigner mode wires), 3 ancillas.

Bonus (same check on the other round-2 programs): worst 2x2 / 2x3 error F1-002 $2.9\times10^{-14}$ / $1.44\times10^{-13}$, F2-002 $1.2\times10^{-14}$ / $4.6\times10^{-14}$, F3-002 $2.0\times10^{-14}$ / $4.3\times10^{-14}$; all below $10^{-10}$ (F1-002 has the smallest margin, factor about 700).

### Check 5: reading `002-relay-tau-rccx-weakframe.py`
- Imports: only `math`. No `open`, `exec`, `eval`, `compile`, `__import__`, no file or module cache (no module-level mutable state; the module constants `TAU`, `WFRAME`, `WCELLS`, `WCTRL` are immutable-by-use lists of gate recipes). Gates emitted: `cx cz h s sdg t tdg x rz p ch rccx` (a "mrg" pseudo-op is lowered by hand into `cx` and Ry built from `sdg h t h s`); all in the spec's list.
- `ctx` fields used: `ctx.new_builder()`, `ctx.theta`, `ctx.eta` only. Nothing reads `ctx.case`, `ctx.states`, `ctx.h`, `ctx.wires`, `ctx.task` or the lattice, and the words trial/full/mode do not occur. So there is no per-case table and no trial-versus-full branching. The eta phase is `atan2(eta.imag, eta.real)` applied as `p(-phi)` / `p(+phi)` on $x_0,x_1$, valid for any phase, not tied to the three trial values.
- Hard-coded constants: the circuit recipe (wire numbers 0..6 fixed by the spec's wire order, the 19-gate `WFRAME`, the `WCELLS` weak-rotation pattern) is one fixed design reused for all three cases, not a table of per-case answers; angles are $\theta$, $2\theta$ or multiples of $\pi/2$, $\pi/4$ (no tuned numbers). The rotation multiplexers are Gray-code Walsh fits of a function of the control bits, whose CX positions do not depend on $\theta$; skeleton equality at 7 angles including 0.001 and 3.1 confirms it.
- Ancilla remap: the three ancillas are `A1, A2, A3 = b.alloc(3)`; every use goes through the string tokens `"A1"`, `"A2"`, `"A3"` substituted by `_ops`. The substitution only touches string elements starting with the letter A (gate names are lower-case, so none collide). Nothing uses absolute wire numbers 7, 8, 9. I proved it by the remap control: moving the ancillas to wires 8, 9, 10 in reverse order leaves the lattice error unchanged.
- Provenance: `PARENT = "001"` but the comment says the datapath follows r01-F2-001; it re-implements the tau frame and strong segment in its own code (no import or read of another program file). Provenance note only, not a validity issue.
- Scope notes (not defects): hopping phase other than $i,\pm1$ untested (outside the spec); the circuit is only required to be exact on the valid local codes of this task's cases, which is what the contract asks. Nothing suspicious found.

## Verdict
PASS. The new `twelve-hop` best (r02-F4-002, key (102, 1112, 156, 10)) is confirmed independently: exact on the full pattern-complete lattice cover for 2x2 and 2x3 at five angles (worst $4.2\times10^{-14}$ against $10^{-10}$; negative control fails at $3.7\times10^{-3}$ to $2.9\times10^{-2}$), key reproduced exactly with the task's `max` rule, evaluator output equals an in-process rebuild gate for gate, hash and mode right, no ancilla-wire dependence, no call-order dependence, locks intact. It improves the round-1 best (134 CX) by 32 CX (24%) and the seed (544) by a factor 5.3; the other three round-2 entries (F2 104, F1 128, F3 130 CX) also reproduce exactly and are consistent.

Counts: checks 16 passed, 0 failed, 0 pending; no new failures vs. report 048.

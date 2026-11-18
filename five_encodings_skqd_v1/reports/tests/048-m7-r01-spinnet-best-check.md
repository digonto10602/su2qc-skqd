# Tester report 048: M7 step 7.4, round 1, task `spinnet-hop`, independent check of the new task best

- Date: 2026-11-17. Git: `c6a38181` plus uncommitted round-1 programs and archive entries (dirty study folder). Machine: omnicommander, cores 12-14, `ulimit -v 3000000` (3 GB) on every process, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset. Note: `~/.claude/bin/next-num` returned `001` for this folder; I used the number 048 the caller gave.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5). Mode: `step`.
- Related reports: 043-047 (047 is the identical check for `twelve-hop`; same method). Raw numbers: `scratch/tester/048/*.json|*.log`.
- Candidate: `compress/programs/spinnet-hop/F2/001-class-mux.py`, entry `compress/archive/spinnet-hop/entries/r01-F2-001.json`, archived key (CX, T(1e-6), depth, wires) = (902, 21680, 202, 11), evaluator error $1.56\times10^{-14}$. Seed key (5596, 209760, 8412, 9).

Plain-English glossary. *CX* = CNOT gate (the two-qubit gate whose count is the main cost). *Key* = the tuple (CX, T-count at precision $10^{-6}$, depth, wires), compared lexicographically; for this task CX and T are summed over the 21 cases and depth and wires are the maximum. *Pattern-complete cover* = the set of basis states that shows every bit pattern the circuit's qubits can take in the two charge sectors $2B=0,2$ (not only the "label" patterns), so a circuit that is wrong on one pattern is caught. *Term error* = the norm distance between (circuit applied to an encoded state) and (exact $e^{-i\theta H_\gamma}$ applied to it), maximised over the cover, after removing one global phase; dirty-ancilla leakage is included. *Chunked* = for 2x4 (37165-dimensional space) the cover is processed 400 columns at a time; the helper returns the phase of every chunk, which I checked agree.

## Commands (from the study folder, with the environment above)
- Check 1: `python scratch/tester/048/check1.py compress/programs/spinnet-hop/F2/001-class-mux.py scratch/tester/048/check1_F2.json 0.37,-0.91,1.7,0.123,-2.9` (calls `fenc.compress.evaluate.embedded_terms(program, "spinnet-hop", "full", theta)` for each angle, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` (2x2, 2x3) / `conftest.term_error_chunked` (2x4) from `tests/acceptance/conftest.py`, loaded directly, both sectors, uncapped). Negative control: same script on `scratch/tester/048/neg/neg_F2.py` (a copy in scratch of the program with the rotation angle $\theta$ multiplied by 1.01; not in `compress/`), angles 0.37 and -2.9.
- Checks 2 and 3: `python scratch/tester/048/check23b.py compress/archive/spinnet-hop/entries/r01-<F1|F2|F3|F4>-001.json`. (`check23.py`, copied from 047, aggregated CX and T with `max`; the task's aggregate is `sum`, so it printed false mismatches (74, 72, 78 CX). I fixed the script into `check23b.py`, which asserts `task.aggregate == "sum"`; per-case values were equal already in the first run. Only `check23b` numbers are used below.)
- Check 4: `python -m fenc.compress.archive --task spinnet-hop --check`.
- Check 5 extras: `python scratch/tester/048/skel.py <program>`; `python scratch/tester/048/order.py <program> fwd|rev <out.json>` (call-order test, below).
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. lattice error, 2x2 (4 terms x 5 angles = 20 rows), worst | $\le 10^{-10}$ | $1.86\times10^{-14}$ (2x2-hop3, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. lattice error, 2x3 (7 terms x 5 angles = 35 rows), worst | $\le 10^{-10}$ | $3.17\times10^{-14}$ (2x3-hop4, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. lattice error, 2x4 (10 terms x 5 angles = 50 rows, chunked 400 columns, memory cap 3 GB not raised), worst | $\le 10^{-10}$ | $5.51\times10^{-14}$ (2x4-hop5, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. one global phase across the chunks of the 2x4 terms (max spread of chunk phases) | $\approx 0$ | $3.6\times10^{-17}$ rad | - | PASS |
| 1. negative control (rotation angle scaled by 1.01) | error $\gg10^{-10}$ in every term | $3.70\times10^{-3}$ at $\theta=0.37$ and $2.90\times10^{-2}$ at $\theta=-2.9$, same value in all 21 of 21 terms (all above $10^{-10}$) | - | PASS (checker can fail) |
| 2. key from a fresh in-process build with `fenc.counts` at $\theta=0.37$, F2-001 | (902, 21680, 202, 11) | (902, 21680, 202, 11), all 21 per-case (cx, T, depth, wires) rows equal the archive's | exact | PASS |
| 2. same for the other three entries | F1 (974, 23134, 167, 11); F3 (1084, 21738, 157, 12); F4 (1116, 22492, 219, 11) | all three equal exactly, per case too | exact | PASS |
| 3. in-process rebuild vs the circuits the evaluator worker delivered, gate for gate (name, qubits, parameters to 12 digits, global phase, wire count), 21 cases x 3 angles = 63 builds, each of the 4 entries | 0 mismatches | 0 of 63 for each of F1, F2, F3, F4 | exact | PASS |
| 3. sha256 of the program equals `program_sha256` | equal | equal for all 4 (F2: `dea24d6f...3874b`) | exact | PASS |
| 3. program file mode | 0444 | 0444 for all 4 (and the seed) | exact | PASS |
| 4. `archive --task spinnet-hop --check` | consistent | "consistent (5 entries)", exit 0 | - | PASS |
| 4. entries consistent in themselves: `valid` true, `reason` ok, finite error, lattice rows, key | as above | F1 $1.08\times10^{-14}$, F2 $1.56\times10^{-14}$, F3 $6.8\times10^{-15}$, F4 $1.12\times10^{-14}$; worst archived lattice row $\le1.11\times10^{-14}$ in all four | $10^{-10}$ | PASS |
| 5. F2 program read by hand; skeleton equal at 7 angles (0.37, -0.91, 1.7, 0.123, -2.9, 0.001, 3.1) x 21 cases (147 builds) | 0 mismatches | 0 | - | PASS |
| 5. call-order / cache independence: all 21 cases x 5 angles built in two fresh processes, forward order vs completely reversed order, compared gate for gate | identical | identical (105 of 105 circuits) | exact | PASS |
| 5. F2 does not import, open or exec the F1 file | none | none (only `itertools`, `math`, `numpy`; zero hits for `F1`, `vertex-frame`, `open`, `exec`, `eval`, `compile`, `__import__`, `os`, `sys`, `pathlib`, `__file__`) | - | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines; `git status` of the same paths also empty) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (columns per term; worst error over the five angles 0.37, -0.91, 1.7, 0.123, -2.9; $g^2=4$, $m=0.75$)

"Columns" = size of the pattern-complete cover, with the label-cover size in brackets (they differ for terms that jump over a site). The per-term worst error is over the 5 angles; 105 rows in all (`scratch/tester/048/check1_F2.json`). At $\theta=0.37$ my numbers equal the archive's own `lattice` rows (e.g. 7.32e-15, 9.12e-15, 1.08e-14).

| case | lattice | term | columns (label cover) | worst error | max chunk-phase spread (rad) |
| --- | --- | --- | --- | --- | --- |
| 2x2-hop0 | 2x2 | hop0 | 50 (50) | 3.09e-15 | 0 |
| 2x2-hop1 | 2x2 | hop1 | 30 (30) | 9.84e-15 | 0 |
| 2x2-hop2 | 2x2 | hop2 | 50 (50) | 3.08e-15 | 0 |
| 2x2-hop3 | 2x2 | hop3 | 30 (30) | 1.86e-14 | 0 |
| 2x3-hop0 | 2x3 | hop0 | 152 (152) | 7.51e-15 | 0 |
| 2x3-hop1 | 2x3 | hop1 | 36 (36) | 9.84e-15 | 0 |
| 2x3-hop2 | 2x3 | hop2 | 223 (152) | 7.56e-15 | 0 |
| 2x3-hop3 | 2x3 | hop3 | 223 (152) | 1.63e-14 | 0 |
| 2x3-hop4 | 2x3 | hop4 | 166 (166) | 3.17e-14 | 0 |
| 2x3-hop5 | 2x3 | hop5 | 152 (152) | 9.27e-15 | 0 |
| 2x3-hop6 | 2x3 | hop6 | 36 (36) | 1.86e-14 | 0 |
| 2x4-hop0 | 2x4 | hop0 | 156 (156) | 7.51e-15 | 0 |
| 2x4-hop1 | 2x4 | hop1 | 36 (36) | 9.84e-15 | 0 |
| 2x4-hop2 | 2x4 | hop2 | 234 (156) | 7.56e-15 | 0 |
| 2x4-hop3 | 2x4 | hop3 | 510 (340) | 1.42e-14 | 3.6e-17 |
| 2x4-hop4 | 2x4 | hop4 | 170 (170) | 3.17e-14 | 0 |
| 2x4-hop5 | 2x4 | hop5 | 508 (340) | 5.51e-14 | 1.7e-17 |
| 2x4-hop6 | 2x4 | hop6 | 234 (156) | 1.63e-14 | 0 |
| 2x4-hop7 | 2x4 | hop7 | 170 (170) | 3.17e-14 | 0 |
| 2x4-hop8 | 2x4 | hop8 | 156 (156) | 9.27e-15 | 0 |
| 2x4-hop9 | 2x4 | hop9 | 36 (36) | 1.86e-14 | 0 |

Worst per lattice: 2x2 $1.86\times10^{-14}$, 2x3 $3.17\times10^{-14}$, 2x4 $5.51\times10^{-14}$, against $10^{-10}$ (a margin of about $1.8\times10^{3}$ at worst). Chunk counts for 2x4: at most 2 chunks (510 and 508 columns); peak memory stayed under the 3 GB cap with chunk 400, so no change of cap was needed.

### Check 5: reading `001-class-mux.py`
- Imports: `itertools`, `math`, `numpy` only; all in the spec's list. No file access, `exec`, `eval`, `compile`, `__import__`. Gates emitted: `x z h s sdg t tdg rz cx cz ch` (all basic or allowed macros). No reference to F1 or any other program file; the F1 "3-valent frame" idea is re-implemented in its own code, so only a provenance note.
- `ctx` fields used: `ctx.roles`, `ctx.h`, `ctx.states`, `ctx.n_data`, `ctx.theta`, `ctx.new_builder()`, and `ctx.task` / `ctx.case`. The last two appear only once, as the key of a memo `_CACHE = {}` of the theta-independent plan (frame choice, Walsh support of the phase polynomial, walk order). No branch on `ctx.case`, `ctx.task`, `Lx`, trial or full; no per-lattice or per-link table of gates or angles. The circuit is derived numerically per case from the exact generator `ctx.h` on the case's code words (so every case is exact by construction, then checked by me independently on the lattice).
- Module-level cache: the plan is theta-independent (theta enters only the rotation angles $2\theta\,c_S$ in `build`; the 0.37 inside `plan` is used only to rank candidate frames by CX count, which does not depend on the angle). I confirmed by building in forward and in reversed order in two fresh processes: 105 of 105 circuits identical. Seeded randomness is a fixed `default_rng(12345)`. Skeleton identical at 7 angles including the unseen 0.001 and 3.1.
- Mild items, flagged as notes, not defects: (a) `VARIANTS_2 = (15, 155, 255, 395)` and `VARIANTS_3 = (97, 99, 198, 337, ...)` are hard-coded indices into the program's own generated list of frame variants, preferred first; they are only a search order (a variant is accepted only if the exact pivot test on `ctx.h` passes, and the full list is the fallback), so they cannot make a wrong circuit pass, but they were evidently found by an earlier search on these very cases; (b) the program raises `RuntimeError` if no frame variant works, i.e. it fails loudly on an unseen case rather than guessing; (c) the walk and Walsh fit use the `ctx.h` of the case, so a case whose `ctx.h` differs in $g^2$ or $m$ dependence would need re-running; for the hopping term the generator has no $g^2$ or $m$ dependence, and the lattice check at $g^2=4$, $m=0.75$ passes.
- Nothing suspicious found.

## Verdict
PASS. The new best of `spinnet-hop` (r01-F2-001, key (902, 21680, 202, 11)) is confirmed independently: the circuit equals the exact hopping evolution on the full pattern-complete cover for 2x2, 2x3 and 2x4 at five angles (worst $5.5\times10^{-14}$ against $10^{-10}$; the negative control fails at $3.7\times10^{-3}$ to $2.9\times10^{-2}$), the key reproduces exactly from a fresh build, the evaluator's circuits match an in-process rebuild gate for gate (0 of 63), the file hash and mode are right, and locks are intact. It beats the seed (5596, 209760, 8412, 9) in CX by a factor 6.2 and the other round-1 entries F1 974, F3 1084, F4 1116, whose keys also reproduce exactly and whose entries are consistent.

Counts: checks 16 passed, 0 failed, 0 pending; no new failures vs. report 047. Tester-side slip, disclosed above: the first `check23.py` run used `max` instead of `sum` for CX/T aggregation (copied from the twelve-hop check) and printed false key mismatches; corrected in `check23b.py`.

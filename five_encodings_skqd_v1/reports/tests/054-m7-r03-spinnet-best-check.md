# Tester report 054: M7 step 7.4, round 3, task `spinnet-hop`, independent check of the new task best

- Date: 2026-11-18. Git: `54c15502` (study folder; the working tree has unrelated uncommitted files, `git status --short compress tests` is empty, so the program, archive and tests are exactly the committed ones). Machine: omnicommander, cores 12-14 only, `ulimit -v 6000000` (6 GB) on every process, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset, `PYTHONPATH=src`. Mode: `step`.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4).
- Related reports: 050 (round-2 spinnet best, template), 048 (round-1 spinnet best), 053 (twelve-hop final best). Raw numbers, scripts and logs: `scratch/tester/054/` (nothing was written outside this report and that folder; no process left running).
- Candidate: program `compress/programs/spinnet-hop/F3/003-z8-slot-walks.py`, entry `compress/archive/spinnet-hop/entries/r03-F3-003.json`, archived key (CX, T-count at $10^{-6}$, depth, wires) = (843, 21716, 177, 11), archived error $1.39\times10^{-14}$. Previous best r03-F1-003 (845, 21672, 164, 11); round-2 best r02-F4-002 (872, 21712, 164, 11).

## (1) What was asked
Check independently that the new `spinnet-hop` best really implements the hopping evolution $e^{-i\theta H_\gamma}$ on every link, that its recorded cost is right, that the archive was not forged, and that its internal shortcuts (hints) are only search aids with an exact fallback.

Glossary. *CX* = CNOT gate, the two-qubit gate whose count is the main cost. *Key* = tuple (CX, T-count, depth, wires) compared in that order; for this task CX and T are summed over the 21 link cases, depth and wires are the maximum. *Pattern-complete cover* = the set of basis states that show every bit pattern the circuit's qubits can take in the charge sectors $2B=0,2$. *Term error* = norm distance between (circuit applied to an encoded state) and the exact $e^{-i\theta H_\gamma}$ applied to it, worst over the cover, after removing one global phase; dirty-ancilla leakage is included. *Chunked* = 2x4 (37165-dimensional space) processed 400 columns at a time by the locked helper, which returns one phase per chunk. *Hint* = a table inside the program (`_HINTS3`, keyed by the case name, and two index lists `_HINT2`/`_HINT3`) that says which gate frame, sign pattern and Walsh support (set of Pauli-$Z$ parities) to try first. *Fallback* = the program's own general search, used when no hint passes the exact check.

## (2) What was done (commands, from the study folder, `taskset -c 12-14`, wrapper `scratch/tester/054/run.sh`)
- Check 1: `python scratch/tester/054/check1.py <program> <out.json> 0.37,-0.91,1.7,0.123,-2.9` (copy of the 048/050 script: `fenc.compress.evaluate.embedded_terms(program,"spinnet-hop","full",theta)`, then LOCKED `conftest.pattern_cover` and `conftest.term_error` (2x2, 2x3) or `conftest.term_error_chunked` (2x4), both sectors, uncapped cover). Negative control: the same script on `scratch/tester/054/neg/F3/003-neg.py`, a scratch copy in which the emitted circuit AND the program's own self-check both use $1.01\,\theta$ (`diff`: lines 1877, 1878, 1887 only), angles 0.37 and -2.9.
- Checks 2, 3, 5: `python scratch/tester/054/check23b.py compress/archive/spinnet-hop/entries/r03-F3-003.json` (asserts `task.aggregate == "sum"`; key recomputed with `fenc.counts` from a fresh in-process build of the 21 cases; then the evaluator's worker builds are re-done in a fresh process, 63 jobs = 21 cases x 3 angles, and compared with an in-process rebuild gate for gate: name, qubit indices, parameters to 12 digits, global phase, wire count). `python -m fenc.compress.archive --task spinnet-hop --check`.
- Check 6: reading the program (below), `check5a.py` (instrumented hint path, fresh module per angle, 5 angles), `skel.py` (entangling skeleton at 11 angles), `order.py` (call order forward vs reversed, two fresh processes), `check5b.py` and `evalnohint.py` on two scratch copies: **A** = `nohint/F3/003-nohint.py` (identical except `_USE_HINTS = False`, i.e. the per-case `_HINTS3` is off) and **B** = `nohint2/F3/003-nohint2.py` (A plus `_HINT2 = _HINT3 = ()`, i.e. also the search-order lists inside the fallback are empty: truly hint-free).
- Check 7: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| # | check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- | --- |
| 1a | 2x2 lattice error (4 terms x 5 angles = 20 rows), worst | $\le10^{-10}$ | $5.11\times10^{-15}$ (2x2-hop3, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1b | 2x3 (7 terms x 5 angles = 35 rows), worst | $\le10^{-10}$ | $3.77\times10^{-14}$ (2x3-hop4, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1c | 2x4 (10 terms x 5 angles = 50 rows, chunked 400 columns), worst | $\le10^{-10}$ | $3.77\times10^{-14}$ (2x4-hop7, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1d | one global phase over the chunks of 2x4 (max spread of chunk phases) | $\approx0$ | $6.0\times10^{-17}$ rad | - | PASS |
| 2 | negative control ($1.01\,\theta$ in emission and self-check) | error $\gg10^{-10}$ everywhere | 42 of 42 rows fail; error $3.70\times10^{-3}$ ($\theta=0.37$) to $2.90\times10^{-2}$ ($\theta=-2.9$), min over all rows $3.70\times10^{-3}$ | - | PASS (checker can fail) |
| 3 | key from fresh `fenc.counts` build | (843, 21716, 177, 11) | (843, 21716, 177, 11); all 21 per-case (cx, T, depth, wires) equal the archive's | exact | PASS |
| 4 | forgery: in-process rebuild vs evaluator worker circuits, gate for gate, 21 cases x 3 angles | 0 mismatches | 0 of 63, no worker failure | exact | PASS |
| 5a | sha256 of program equals `program_sha256` (`f932a8e1...f6d`); program file mode | equal; 0444 | equal; 0444 (`-r--r--r--`) | exact | PASS |
| 5b | entry file sha256 and mode | recorded; as the other entries | `4032f538...a50d2`; mode 0644, the same as all 13 spinnet entries (the archive writes entries 0644, only programs are 0444); entry `valid` true, reason ok, error $1.39\times10^{-14}$, 21 lattice rows worst $8.30\times10^{-15}$, 63 build jobs, limit 345 s | $10^{-10}$ | PASS (see note 1) |
| 5c | `archive --task spinnet-hop --check` | consistent | "consistent (13 entries)", exit 0 | - | PASS |
| 6a | program read: circuit derived from `ctx`, hints only as search order, general fallback present | yes | yes (details below) | - | PASS |
| 6b | hints with all 5 angles, fresh module per angle: any hint rejected, any fallback search entered? | none | none: 0 rejected hint plans, 0 `_plan_frame` calls, 0 `_plan` calls in 105 builds; all 21 cases have a hint entry; hinted cold build per angle 2.2-5.9 s for 21 cases, slowest single 3.5 s | - | PASS |
| 6c | hints carry no numbers that the circuit could use directly | no floats | `_HINTS3` leaves: 1247 int, 81 str, 18 None, 0 float; bits and Walsh masks are re-fitted from `ctx.h` and accepted only if they reproduce the exact diagonal to $10^{-9}$ (`_fit_support`) and `_verify` (comparison of the finished circuit with $e^{-i\theta H}$ on the code columns, $10^{-9}$) passes | - | PASS |
| 6d | imports and forbidden constructs | spec list only | `itertools`, `math`, `numpy`; no `open`, `exec`, `eval`, `compile`, `__import__`, `os`, `sys`, `pathlib`, `__file__`; `getattr(b, ...)` only to dispatch Builder methods from internal gate-name tables | - | PASS |
| 6e | skeleton (multi-qubit gates) identical across angles; full gate list identical too | 0 mismatches | 0 over 11 angles (0.37, -0.91, 1.7, 0.123, -2.9, 0.001, 3.1, $\pi/8$, $\pi/4$, $\pi/2$, 0) x 21 cases = 231 builds, including one-qubit gates | - | PASS |
| 6f | call-order / cache independence, forward vs reversed, 2 fresh processes | identical | 0 of 105 circuits differ | exact | PASS |
| 7a | fallback A (`_USE_HINTS=False`) exact and within the build budget | exact; total $\le$ 345 s | locked lattice check at $\theta=0.37$: 2x3 all 7 terms, 2x4-hop3, 2x4-hop5 worst $7.79\times10^{-15}$; evaluator run on the copy: valid, reason ok, error $8.42\times10^{-15}$, wall 125.4 s, key (896, 21668, 173, 11) | $10^{-10}$; 345 s | PASS |
| 7b | fallback B (also `_HINT2=_HINT3=()`) exact and within budget | same | lattice worst $7.79\times10^{-15}$ (same cases); evaluator: valid, error $8.42\times10^{-15}$, wall 161.3 s (limit 345 s), key (896, 21668, 173, 11) | $10^{-10}$; 345 s | PASS |
| 7c | slowest single build in the fallback vs the 30 s figure | $<30$ s | A: 11.2 s (loaded), 8.3 s (quiet); B: 40.4 s (loaded), 29.2 s (quiet); all 2x4-hop5 | 30 s | A PASS, B at the line (see note 2) |
| 8a | lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines) | - | PASS |
| 8b | vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (worst over the 5 angles; $g^2=4$, $m=0.75$; columns = size of the pattern-complete cover, label-cover size in brackets)

| case | columns (label) | worst error | max chunk-phase spread (rad) |
| --- | --- | --- | --- |
| 2x2-hop0 | 50 (50) | 2.91e-15 | 0 |
| 2x2-hop1 | 30 (30) | 3.86e-15 | 0 |
| 2x2-hop2 | 50 (50) | 3.58e-15 | 0 |
| 2x2-hop3 | 30 (30) | 5.11e-15 | 0 |
| 2x3-hop0 | 152 (152) | 3.51e-14 | 0 |
| 2x3-hop1 | 36 (36) | 3.86e-15 | 0 |
| 2x3-hop2 | 223 (152) | 2.73e-14 | 0 |
| 2x3-hop3 | 223 (152) | 1.08e-14 | 0 |
| 2x3-hop4 | 166 (166) | 3.77e-14 | 0 |
| 2x3-hop5 | 152 (152) | 6.35e-15 | 0 |
| 2x3-hop6 | 36 (36) | 5.11e-15 | 0 |
| 2x4-hop0 | 156 (156) | 3.51e-14 | 0 |
| 2x4-hop1 | 36 (36) | 3.86e-15 | 0 |
| 2x4-hop2 | 234 (156) | 2.73e-14 | 0 |
| 2x4-hop3 | 510 (340) | 1.14e-14 | 2.5e-17 |
| 2x4-hop4 | 170 (170) | 3.77e-14 | 0 |
| 2x4-hop5 | 508 (340) | 1.24e-14 | 6.0e-17 |
| 2x4-hop6 | 234 (156) | 1.08e-14 | 0 |
| 2x4-hop7 | 170 (170) | 3.77e-14 | 0 |
| 2x4-hop8 | 156 (156) | 6.35e-15 | 0 |
| 2x4-hop9 | 36 (36) | 5.11e-15 | 0 |

Worst per lattice: 2x2 $5.1\times10^{-15}$, 2x3 $3.8\times10^{-14}$, 2x4 $3.8\times10^{-14}$, against $10^{-10}$ (margin $\ge2.6\times10^{3}$). 105 rows in all. The error grows with $|\theta|$: the worst values occur at $\theta=-2.9$ for the 55-CX cases (hop4, hop7) and are still 2.6 orders of magnitude from the tolerance. The cover has more columns than the label cover for hop2, hop3 (223 vs 152) and 2x4-hop2/3/5/6 (234, 510, 508): the pattern-complete states are covered.

### Per-case cost (key components, from `check23b.py`)
CX per case: 2x2: 25, 23, 25, 23; 2x3: 46, 23, 48, 50, 55, 36, 23; 2x4: 46, 23, 48, 71, 55, 59, 50, 55, 36, 23. Sum 843. Depth max 177 (2x4-hop3), wires max 11 (2x4-hop3). Relative to r02-F4-002 (872) this saves 29 CX; relative to r03-F1-003 (845) 2 CX, with depth 177 against 164 (the key is lexicographic, CX decides).

### Reading the program (check 6a)
- `build(ctx)` takes everything from `ctx`: `ctx.n_data`, `ctx.states` (the code states), `ctx.h` (the exact link generator, as a matrix), `ctx.theta`, `ctx.roles` through `_frame_family`/`_ends`. `ctx.case` is used only as the dictionary key of `_HINTS3` and of two memo caches that also contain `ctx.n_data`, the code states and (fallback) the rounded matrix `ctx.h`; `ctx.task`, `ctx.Lx`, `ctx.link` are never read.
- Hint path: `_from_hint` rebuilds the hinted frame, then re-derives the pair form, sign pattern, Walsh fit and mod-8 phases from `ctx.h` and the code columns, and returns `None` on any mismatch. Then `_verify` compares the finished circuit with $e^{-i\theta H}$ on the code columns. Only after that is the hint candidate used.
- If the hint path returns nothing or fails `_verify`, `_plan_frame` (full scan of the frame family; `_HINT2`/`_HINT3` only reorder the scan and the whole family is scanned when none is valid) is run, then `_plan` (the older general planner), then `ctx.baseline()` (the general circuit). A general fallback therefore exists at four levels.
- Not hint-free in the strict sense: the hint table is keyed by the case NAME (e.g. `'2x4-hop3'`). A link case with another name (e.g. 2x5) falls to the fallback, which is exact but 53 CX heavier on this set.

### Hints off (check 7), forced fallback
Copies A and B above, $\theta=0.37$, one cold process per measurement, build timed per case (CX the same in A and B: 896 in total, hints on: 843).

| measurement | A (`_HINTS3` off) | B (A and `_HINT2/3` empty) |
| --- | --- | --- |
| sum of 21 builds in-process, with my other jobs running on cores 12, 13 | 39.9 s | 97.5 s |
| the same, nothing else of mine running | 33.1 s | 78.5 s |
| slowest single build, loaded / quiet | 2x4-hop5: 11.2 s / 8.3 s | 2x4-hop5: 40.4 s / 29.2 s |
| 2nd slowest (2x4-hop3), loaded / quiet | 7.1 s / 4.6 s | 25.8 s / 20.2 s |
| whole evaluator (`evaluate_program(..., "full")`: 63 worker builds + lattice check), two evaluators in parallel on cores 12, 13 | valid, 125.4 s | valid, 161.3 s |
| evaluator limit | 345 s | 345 s |
| key | (896, 21668, 173, 11) | (896, 21668, 173, 11) |
| error (evaluator) | $8.42\times10^{-15}$ | $8.42\times10^{-15}$ |

The fallback key (896, 21668, 173, 11) is identical to the round-2 F3 entry's (r02-F3-002). Without hints this program would not be the task best (896 against 843), but it stays valid, exact (locked lattice check $7.8\times10^{-15}$) and inside the evaluator build budget with a factor 2.1 (A) and 2.7 (B) to spare.

### Comparison with the proposer's claim
The proposer claimed 240 s for 63 builds and 20.0 s for the slowest build (2x4-hop5). I measure for the whole evaluator 125 s (A) and 161 s (B), both below 240 s; for the slowest single build 8-11 s (A) and 29-40 s (B), against 20.0 s. The proposer's figure sits between my A and B numbers, so it probably refers to a state with the `_HINT2/3` order lists still present (A is the same state: my 8.3-11.2 s is faster, so the claim is conservative for A) and a different load. The order of magnitude agrees, and the exactness claim is confirmed.

## (3) What it means
The new best `r03-F3-003` (843 CX, down from 845 for the previous best, 872 for the round-2 best and 5596 for the seed) is confirmed: the circuit equals the exact hopping evolution $e^{-i\theta H_\gamma}$ on the whole pattern-complete cover for 2x2, 2x3 and 2x4 at five angles (worst $3.8\times10^{-14}$ against $10^{-10}$); a deliberately wrong circuit fails by 11 orders of magnitude ($3.7\times10^{-3}$ and up); the key reproduces exactly; the evaluator's circuits match a fresh rebuild gate for gate; hash and archive check are consistent; the skeleton does not depend on $\theta$; no hint is ever rejected into the fallback; and the fallback is exact and fast enough (A: 125 s, B: 161 s against 345 s). Locks and vendor intact.

## (4) Problems, notes, assumptions
1. Entry file mode: the entry JSON (`r03-F3-003.json`) is 0644, as are all 13 spinnet entries (and the twelve-hop ones); the 0444 mode of the request applies to the program file, which is 0444. The archive check (which the plan relies on) is consistent. If the owner expects 0444 on entries, that is a convention gap in `fenc.compress.archive`, not specific to this entry.
2. Fallback B (no hint at all, also the order lists inside the fallback empty) has a slowest single build of 29.2 s on a quiet machine, i.e. 0.8 s under the 30 s figure, and 40.4 s when two other jobs are on neighbouring cores. The evaluator limit (345 s for the whole worker) is not a per-build limit, so the evaluator runs still passed with 161 s; I record the 30 s line as "at the line" for B only. With the program as archived (A-level) the slowest build is 8-11 s and with hints 3.5 s.
3. The program is tuned to the 21 cases (a table keyed by the case name, not only by link signature as in the round-2 program). A new case would use the fallback at +53 CX in total on this set (896 against 843) and a longer build time.
4. Memory stayed under the 6 GB cap for all processes (2x4 chunked check included).
5. Measurement noise: timings were taken with other jobs of mine on cores 12-14, and the machine is shared; I report both loaded and quiet figures. The archived `wall_s` of the entry (33.8 s) is the evaluator with hints.

## Verdict
**PASS.** Checks: 21 passed (table rows 1a-1d, 2, 3, 4, 5a, 5b, 5c, 6a-6f, 7a, 7b, 7c, 8a, 8b), 0 failed, 0 pending. Row 7c is a PASS for the archived path and "at the line" for the strict hint-free copy B (29.2 s quiet); no check failed. No new failures versus report 050.

# Tester report 050: M7 step 7.4, round 2, task `spinnet-hop`, independent check of the new task best

- Date: 2026-11-18. Git: `5e1479e6` (study folder; the working tree has unrelated uncommitted files, none of them a program, test or archive file I checked). Machine: omnicommander, cores 12-14, `ulimit -v 3000000` (3 GB) on every process, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset, `PYTHONPATH=src`. Mode: `step`.
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4 of section 5).
- Related reports: 048 (same check for the round-1 best, `r01-F2-001`), 047 (twelve-hop). Raw numbers and scripts: `scratch/tester/050/` (check1_F4.json, check1_neg.json, check5a.json, check5b.json, evalnohint.json, ord_fwd/rev.json, logs). Nothing was written outside this report and that folder.
- Candidate: program `compress/programs/spinnet-hop/F4/002-phasepoly-sign-classframe.py`, entry `compress/archive/spinnet-hop/entries/r02-F4-002.json`, archived key (CX, T(1e-6), depth, wires) = (872, 21712, 164, 11), archived error $1.11\times10^{-14}$. Previous best (round 1) was (902, 21680, 202, 11); seed (5596, 209760, 8412, 9).

Plain-English glossary. *CX* = CNOT gate (the two-qubit gate whose count is the main cost). *Key* = the tuple (CX, T-count at precision $10^{-6}$, depth, wires), compared lexicographically; for this task CX and T are summed over the 21 cases, depth and wires are the maximum. *Pattern-complete cover* = the set of basis states showing every bit pattern the circuit's qubits can take in the charge sectors $2B=0,2$ (not only the label patterns). *Term error* = norm distance between (circuit applied to an encoded state) and the exact $e^{-i\theta H_\gamma}$ applied to it, worst over the cover, after removing one global phase; dirty-ancilla leakage included. *Chunked* = 2x4 (37165-dimensional space) processed 400 columns at a time by the locked helper, which returns one phase per chunk (I check they agree). *Hint* = a table entry inside the program that proposes, per link "signature", which gate frame and which set of Pauli-Z parities (the "Walsh support", a list of wire subsets) to try first. *Fallback* = the program's own general search, used only when no hint passes its exact verification.

## Commands (from the study folder, environment above, `taskset -c 12-14`)
- Check 1: `python scratch/tester/050/check1.py <program> scratch/tester/050/check1_F4.json 0.37,-0.91,1.7,0.123,-2.9` (copy of the 048 script: `fenc.compress.evaluate.embedded_terms(program, "spinnet-hop", "full", theta)` for each angle, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` (2x2, 2x3) / `conftest.term_error_chunked` (2x4) loaded directly from `tests/acceptance/conftest.py`, both sectors, uncapped). Negative control: same script on `scratch/tester/050/neg/F4/002-neg.py`, a scratch copy in which both the emitted rotation angles and the program's own self-check use $1.01\,\theta$ (so the program's self-check passes and only an outside check can catch it), angles 0.37 and -2.9.
- Checks 2 and 3: `python scratch/tester/050/check23b.py compress/archive/spinnet-hop/entries/<entry>.json` for r02-F4-002, r02-F2-002, r02-F1-002, r02-F3-002. The script asserts `task.aggregate == "sum"`.
- Check 4: `python -m fenc.compress.archive --task spinnet-hop --check`.
- Check 5: `check5a.py` (hint instrumentation), `check5b.py` + `evalnohint.py` on the scratch copy `scratch/tester/050/nohint/F4/002-nohint.py` (identical to the program except one added line `HINTS = {}`, verified with `diff`), `hinttypes.py`, `skel.py`, `order.py`, `coldtime.py`.
- Check 6: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` (repo root); `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results

| check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- |
| 1. lattice error 2x2 (4 terms x 5 angles = 20 rows), worst | $\le10^{-10}$ | $3.65\times10^{-15}$ | $10^{-10}$ | PASS |
| 1. lattice error 2x3 (7 terms x 5 angles = 35 rows), worst | $\le10^{-10}$ | $1.02\times10^{-14}$ (2x3-hop2) | $10^{-10}$ | PASS |
| 1. lattice error 2x4 (10 terms x 5 angles = 50 rows, chunked 400 columns, 3 GB cap not raised), worst | $\le10^{-10}$ | $1.40\times10^{-14}$ (2x4-hop3, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1. one global phase across the chunks of the 2x4 terms (max spread of chunk phases) | $\approx0$ | $3.1\times10^{-17}$ rad | - | PASS |
| 1. negative control ($1.01\,\theta$ in emission and in the program's self-check) | error $\gg10^{-10}$ in every term | $3.70\times10^{-3}$ ($\theta=0.37$) and $2.90\times10^{-2}$ ($\theta=-2.9$), in all 21 of 21 terms | - | PASS (checker can fail) |
| 2. key from a fresh in-process build with `fenc.counts`, F4-002 | (872, 21712, 164, 11) | (872, 21712, 164, 11); all 21 per-case (cx, T, depth, wires) rows equal the archive's | exact | PASS |
| 2. same for F2-002, F1-002, F3-002 | (890, 21680, 202, 11); (890, 21672, 163, 11); (896, 21668, 173, 11) | all three equal exactly, per case too | exact | PASS |
| 3. in-process rebuild vs the circuits the evaluator worker delivered, gate for gate (name, qubits, parameters to 12 digits, global phase, wire count), 21 cases x 3 angles = 63 builds, for each of the 4 entries | 0 mismatches | 0 of 63 for each of F4-002, F2-002, F1-002, F3-002 | exact | PASS |
| 3. sha256 of the program file equals `program_sha256`; file mode 0444 | equal; 0444 | equal and 0444 for all 4 | exact | PASS |
| 4. `archive --task spinnet-hop --check` | consistent | "consistent (9 entries)", exit 0 | - | PASS |
| 4. entries consistent in themselves (`valid` true, `reason` ok, finite error, 21 lattice rows, build budget 345 s with 63 jobs) | as stated | F4 $1.11\times10^{-14}$, F2 $1.16\times10^{-14}$, F1 $9.1\times10^{-15}$, F3 $8.4\times10^{-15}$; worst archived lattice row $\le1.06\times10^{-14}$ in all four; archived keys ordered F4 (872) < F1 (890, 21672) < F2 (890, 21680) < F3 (896) | $10^{-10}$ | PASS |
| 5a. hints with all 5 angles, fresh module per angle: any signature with all hints rejected (fallback entered)? | none | none: 0 fallback entries in 105 builds; 8 of the 21 cases have a second hint entry (mirror variant) that is rejected by design (2x2-hop0-3, 2x3-hop1,6, 2x4-hop1,9), each with the other entry accepted; identical at all 5 angles | - | PASS |
| 5b. fallback forced (hints off), exactness on the LOCKED lattice check at $\theta=0.37$: 2x3 (all 7 terms), 2x4-hop3, 2x4-hop5 | $\le10^{-10}$ | worst $7.3\times10^{-15}$ (2x4-hop3); 2x3 worst $6.3\times10^{-15}$ | $10^{-10}$ | PASS |
| 5b. whole evaluator run on the hints-off copy (`E.evaluate_program(..., "full")`) | valid | valid, reason ok, error $8.09\times10^{-15}$, key (878, 21712, 164, 11); total wall 352 s (worker build limit 345 s was not hit) | - | PASS (margin thin, see below) |
| 5c. do the hints carry anything beyond search order | no numeric angles | all leaves of `HINTS` are int (135), bool (18, the signature flags), str (474, wire labels and mode names); no float | - | PASS |
| 5d. imports | spec list only | `itertools`, `math`, `numpy`; no `open`, `exec`, `eval`, `compile`, `__import__`, `os`, `sys`, `pathlib`, `__file__` (grep) | - | PASS |
| 5d. trial/full branching, per-lattice branching | none | none: `ctx.task`, `ctx.Lx`, `ctx.link` unused; `ctx.case` appears once, as part of the key of a memo (`_CHOICE`) that also contains `ctx.n_data` and the case's code states | - | PASS |
| 5d. skeleton (multi-qubit gates, as in the evaluator) identical across angles | 0 mismatches | 0 over 11 angles (0.37, -0.91, 1.7, 0.123, -2.9, 0.001, 3.1, $\pi/8$, $\pi/4$, $\pi/2$, 0) x 21 cases = 231 builds | - | PASS |
| 5d. call-order / cache independence: 21 cases x 5 angles built in two fresh processes, forward vs fully reversed order, compared gate for gate | identical | identical, 105 of 105 circuits | exact | PASS |
| 6. lock diff vs `fenc-acceptance-v3` (`tests/acceptance`, `pytest.ini`) | empty | empty (0 lines; `git status` of the same paths also empty) | - | PASS |
| 6. vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (worst error over the 5 angles; columns = size of the pattern-complete cover, label-cover size in brackets; $g^2=4$, $m=0.75$)

| case | columns (label) | worst error | max chunk-phase spread (rad) |
| --- | --- | --- | --- |
| 2x2-hop0 | 50 (50) | 3.05e-15 | 0 |
| 2x2-hop1 | 30 (30) | 3.39e-15 | 0 |
| 2x2-hop2 | 50 (50) | 3.65e-15 | 0 |
| 2x2-hop3 | 30 (30) | 3.24e-15 | 0 |
| 2x3-hop0 | 152 (152) | 8.33e-15 | 0 |
| 2x3-hop1 | 36 (36) | 3.39e-15 | 0 |
| 2x3-hop2 | 223 (152) | 1.02e-14 | 0 |
| 2x3-hop3 | 223 (152) | 6.89e-15 | 0 |
| 2x3-hop4 | 166 (166) | 8.30e-15 | 0 |
| 2x3-hop5 | 152 (152) | 6.39e-15 | 0 |
| 2x3-hop6 | 36 (36) | 3.24e-15 | 0 |
| 2x4-hop0 | 156 (156) | 8.33e-15 | 0 |
| 2x4-hop1 | 36 (36) | 3.39e-15 | 0 |
| 2x4-hop2 | 234 (156) | 1.02e-14 | 0 |
| 2x4-hop3 | 510 (340) | 1.40e-14 | 2.2e-17 |
| 2x4-hop4 | 170 (170) | 8.30e-15 | 0 |
| 2x4-hop5 | 508 (340) | 7.23e-15 | 3.1e-17 |
| 2x4-hop6 | 234 (156) | 6.89e-15 | 0 |
| 2x4-hop7 | 170 (170) | 8.30e-15 | 0 |
| 2x4-hop8 | 156 (156) | 6.39e-15 | 0 |
| 2x4-hop9 | 36 (36) | 3.24e-15 | 0 |

Worst per lattice: 2x2 $3.65\times10^{-15}$, 2x3 $1.02\times10^{-14}$, 2x4 $1.40\times10^{-14}$, against $10^{-10}$ (margin $\ge7\times10^{3}$). 105 rows in all. The 2x4 hop3 and hop5 need 2 chunks (510, 508 columns); peak memory stayed under the 3 GB cap with chunk 400.

### Check 5 detail: hints, fallback, and timing

(a) Hint acceptance. Hints are keyed by link signature (number of other links at each end, whether an intertwiner rotation exists there, number of pure in-between links). `choose()` verifies each hint of the signature exactly (alignment of the frame on the case's own exact generator `ctx.h`, then a least-squares fit of the Walsh coefficients on the hinted support that must reproduce the diagonal to $10^{-9}$, `strict`), keeps the cheapest passing one, and enters the general search only if none passes. I wrapped `mod.choose` and `mod._fallback_descs` (module globals that `build` calls) in a harness, with a fresh module (cold caches) at each of the 5 angles. All 9 signatures present in the 21 cases have a hint entry; every case has at least one accepted hint; the fallback was never entered (0 of 105 builds). The hint decision does not depend on $\theta$ at all (the hopping generator has no $\theta$, the Walsh coefficients come from `ctx.h`; $\theta$ only multiplies the rotation angles), and the accepted/rejected pattern was identical at all 5 angles. Cold build time with hints, 21 cases at one angle: 0.25 s in total (slowest 2x4-hop3, 0.085 s). The whole evaluator run (`wall_s` in the archive, including the lattice check) was 30.7 s.

(b) Forced fallback (hints disabled, scratch copy, one cold process, $\theta=0.37$, core 14 while two other jobs ran on cores 12-13): per-case build time and CX in the table. All 21 circuits exact on the program's own self-check; independent lattice check of the 2x3 terms and of 2x4-hop3 and hop5 passes (table above).

| case | build time, hints off (s) | CX hints off | CX hints on |
| --- | --- | --- | --- |
| 2x2-hop0 / hop2 | 10.3 / 10.3 | 26 / 26 | 26 / 26 |
| 2x2-hop1 / hop3 | 2.0 / 1.9 | 24 / 24 | 24 / 24 |
| 2x3-hop0 | 8.3 | 48 | 48 |
| 2x3-hop1 / hop6 | 0.24 / 0.25 | 24 / 24 | 24 / 24 |
| 2x3-hop2 / hop3 | 14.6 / 14.2 | 50 / 52 | 50 / 52 |
| 2x3-hop4 | 15.5 | **58** | **56** |
| 2x3-hop5 | 2.7 | 38 | 38 |
| 2x4-hop0 / hop2 | 3.5 / 4.6 | 48 / 50 | 48 / 50 |
| 2x4-hop3 | **70.3** | 72 | 72 |
| 2x4-hop4 | 6.5 | **58** | **56** |
| 2x4-hop5 | **41.3** | 60 | 60 |
| 2x4-hop6 / hop7 | 7.2 / 10.6 | 52 / **58** | 52 / **56** |
| 2x4-hop8 / hop9 | 2.0 / 0.46 | 38 / 24 | 38 / 24 |
| total | 227 s (in-process, one angle) | 878 | 872 |

So the proposer's "18-37 s" for the 2x4 hop3 / hop5 fallback is slower in my measurement (70 s and 41 s) on a loaded machine (three of my processes plus the proposers on 15-17); the order of magnitude agrees. Without any hint the program loses 6 CX (the Walsh supports of 2x3-hop4 and 2x4-hop4/7 are 2 CX better with the hints, the free-sign trick of its DISCOVERY 3), and its key becomes (878, 21712, 164, 11), still better than every round-1 entry (best 902) and better than the other round-2 entries (890+). Against the evaluator budget: the evaluator's worker limit is 30 s + 5 s x 63 jobs = 345 s for the whole worker. The whole hints-off evaluator run finished valid with total wall 352 s, of which the lattice check is roughly 40 s (my estimate from the hints-on run's 30.7 s total); so the worker build was about 310 s, i.e. inside 345 s by about 10 %. The fallback is therefore usable but would be at the edge of the budget on a slower or busier machine; the hints-on path (0.25 s) is nowhere near it, and since no hint is rejected at any angle the fallback is not entered on these 21 cases.

(c) Content of the hints. The `HINTS` table holds integers (frame descriptor indices: gauge flags, Bell orientation, gate-order permutations), booleans (the signature flags), and strings (wire role labels such as `vx`, `xo0`, `b1`). No floating-point number, no rotation angle, no coefficient. The coefficients on the hinted support are re-derived from `ctx.h` by least squares and accepted only if the fit reproduces the exact diagonal to $10^{-9}$; a wrong hint is rejected, never emitted. The hints do carry a CX-quality choice (which support gives the shortest parity walk), found offline on these 21 cases; correctness is not delegated to them. The emitted circuit is additionally checked by the program against `ctx.h` at $\theta$ with threshold $10^{-9}$ (self-check; I do not rely on it).

(d) Skeleton: 0 differences of the multi-qubit gate sequence at 11 angles. When one-qubit gates are included, 37 of the 231 builds differ, only at $\theta=0$ (21) and $\theta=\pi/2$ (16): there the rotation angle is a multiple of $\pi/4$ and the program emits S/T/Z instead of `rz`. The contract allows one-qubit gates to differ; the evaluator compares multi-qubit gates only. These angles are not among the task's angles.

## Notes (not defects)
1. The program is tuned to the 21 cases: 9 hand-found signatures with Walsh supports. Unseen link geometries (e.g. a 2x5 ladder, or a different signature) would use the fallback, which is exact but 6 CX heavier on the cases where hints help and slow (up to 70 s for a 9-qubit link on this machine).
2. The memo `_CHOICE` is keyed by `ctx.case`, `ctx.n_data` and the code states; it contains only the theta-independent choice, and the call-order test (105 of 105 identical) shows no dependence on prior calls.
3. `getattr(b, name)` is used to dispatch Builder methods from an internal fixed table of gate names; all emitted names are in the allowed gate set (the evaluator confirms: `gate_set` not raised).

## Verdict
PASS. The new best of `spinnet-hop` (r02-F4-002, key (872, 21712, 164, 11), 872 CX against 902 for the previous best and 5596 for the seed) is confirmed independently: the circuit equals the exact hopping evolution on the full pattern-complete cover for 2x2, 2x3 and 2x4 at five angles (worst $1.4\times10^{-14}$ against $10^{-10}$; the negative control fails at $3.7\times10^{-3}$ to $2.9\times10^{-2}$), the key reproduces exactly from a fresh build for all four round-2 entries, the evaluator's circuits match an in-process rebuild gate for gate (0 of 63 for each entry), hash and mode are right, the archive check is consistent (9 entries), the skeleton is angle independent, no hint is ever rejected into the fallback, the fallback itself is exact (878 CX, valid in the evaluator in 352 s against a 345 s worker limit, thin margin), and locks are intact.

Counts: checks 24 passed, 0 failed, 0 pending; no new failures vs. report 048.

# Tester report 057: M7 step 7.4, round 1, task `lsh-diag` (priority P4), independent check of the round-1 best

- Date: 2026-11-18. Git: `d6ee8f47` (study folder `five_encodings_skqd_v1`). `git status --short compress src tests` is empty, so program, archive entry, evaluator and tests are exactly the committed ones. Machine: omnicommander, cores 13-14 only (one process at a time on core 13), `ulimit -v 6000000` (6 GB), `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `PYTHONPATH=src`. Mode: `step`. No random numbers are involved (fixed angles, deterministic builds).
- Plan in force: `prompts/004` (amends `prompts/003`; row 7.4, task `lsh-diag`, tolerance T20 / $10^{-10}$).
- Related reports: 056 (final `spinnet-hop` best), 055 (template of this report), 053 (final `twelve-hop` best).
- Candidate: program `compress/programs/lsh-diag/F1/001-codeword-linear.py` (sha256 `60fb1671e786...f9131`, mode 0444), entry `compress/archive/lsh-diag/entries/r01-F1-001.json` (mode 0644, like the seed entry), archived key (CX, $T(10^{-6})$, depth, wires) = (2, 2310, 3, 36), archived error $5.6\times10^{-14}$. Seed `r00-seed-000`: (504, 5220, 84, 36).
- Scripts, logs, raw JSON: `scratch/tester/057/` (wrapper `run.sh`; nothing written outside this report and that folder; no process left running).

## (1) What was asked

Independently verify that the diagonal-term program really implements $e^{-i\theta H_{bb}}$ with $H_{bb}=mM+\tfrac{g^2}{2}E$ on every code word of both charge sectors, that it stays exact at couplings other than the evaluator's (all evaluator triples share $g^2/m=16/3$, which the evaluator cannot test), that a wrong circuit is rejected, that the recorded cost key is right, that the archive was not forged, that the program derives its physics from `ctx` with a working fallback, and that the locks (acceptance tests, vendor) are intact.

Glossary. *LSH* = loop-string-hadron encoding of the gauge-matter Hilbert space into qubits; a *code word* = the bit string that stands for one physical basis state. *Sectors $2B=0,2$* = the two sets of states with total baryon-type charge 0 and 2 that the study uses. $M$ = staggered quark occupation $\sum_x(-1)^{x_1+x_2}n_x$; $E=\sum_{\text{links}}j(j+1)$ = electric (Casimir) energy; for a link with spin $j\in\{0,\tfrac12\}$ (truncation $j_{\max}=\tfrac12$), $j(j+1)=\tfrac34\,(2j)$. *CX* = CNOT gate (the two-qubit gate, the main cost). *$T$-count at $\varepsilon=10^{-6}$* = number of $T$ gates after approximating every $z$-rotation to precision $10^{-6}$ (`fenc.counts.t_count`). *Key* = (CX, $T$, depth, wires), compared in that order; for this task CX and $T$ are summed over the three lattices (`aggregate = sum`), depth and wires are the maximum. *Pattern-complete cover* = a set of basis states that shows every bit pattern the circuit's wires can take; for a diagonal term on the whole register this is the whole sector (n_columns equals the sector size, checked below). *Skeleton* = the sequence of multi-qubit gates with their wires. *Fallback* = the program returns `ctx.baseline()` (the production circuit) instead of its own circuit when its internal exactness test fails. *Negative control* = a deliberately wrong circuit that a sound check must reject.

## (2) What was done (from `five_encodings_skqd_v1`, `CORE=13 bash scratch/tester/057/run.sh <script> ...`)

- Check 1: `check1.py <program> check1_F1.json 0.37,-0.91,1.7,0.123,-2.9`. It builds the program through the evaluator's own worker (`fenc.compress.evaluate.embedded_terms`, mode `full`), takes the LOCKED `conftest.pattern_cover` (whole sector) and the LOCKED `conftest.term_error_chunked` (diagonal path, one phase per chunk) for 2x2, 2x3, 2x4; for 2x2 and 2x3 also the LOCKED `conftest.term_error` (dense `expm_multiply` reference). Additionally my own classical simulator: every `cx` flips a bit, every `rz(t)` adds the phase $\mp t/2$ for bit $1/0$, on every code word; the result must equal `tasks.diag_target` up to one global phase and the circuit must return every code word to itself. Triples $(g^2,m)$: the three evaluator ones at $\theta=0.37,-0.91,1.7$ and $(4,0.75)$ at $\theta=0.123,-2.9$.
- Check 2: `check2.py` with my own `ctx` stand-in (fields `task, case, n_data, theta, Lx, g2, m, layout, states, outputs, amps, new_builder, baseline`). `states` are the code words of both sectors from `fenc.codecs.get_codec("lsh", Lx)`; `amps` are computed by me from the package's label diagonals, $e^{-i\theta(m\,\mathrm{mass}+\frac{g^2}{2}\mathrm{electric})}$ on the sector labels (`M.terms.mass`, `M.terms.electric`), not through `tasks.diag_target`. `ctx.baseline` raises, so any fallback is detected. 15 points per lattice: the 5 triples of check 1, plus $(g^2,m)\in\{(1,1),(4,0.1),(0.5,2),(3,0),(0,1)\}$ at $\theta=0.37$ and $2.2$. Each build is checked with the locked helper and with my simulator on all code words; skeleton compared across the 15 points per lattice (`skel2.py` lists the CX wires). `tcount_generic.py`: $T$ count per coupling.
- Check 3: scratch copies of the program under `scratch/tester/057/neg/{A,B,C,D}/001-neg.py` (`diff` against the original in the commands history; each changes only the emitted gates, never the program's own coefficient vector, because the program's self-check would otherwise detect the change and silently fall back to the exact production circuit): A all emitted rotation angles $\times1.01$; C the mass part of the emitted angles $\times1.01$ (this is "$m\times1.01$ inside the emitted angles"); D the first emitted linear `rz` dropped; B the linear `rz` on wire 0 dropped. Run through `check1.py` at $\theta=0.37,-0.91$.
- Check 4: `scratch/tester/055/check23b.py compress/archive/lsh-diag/entries/r01-F1-001.json` (key from `fenc.counts` in a fresh process, per-case values vs the archive, forgery gate) and `check4_6.py` (own CX count, own depth by an ASAP level counter, $T$ as the sum of `counts.t_count` of every single rotation, at the three evaluator triples; `ctx.baseline` instrumented).
- Check 5: forgery gate inside `check23b.py` (evaluator's worker circuits vs in-process rebuild, gate for gate, 3 cases x 3 angles = 9 jobs, a fresh process each); `sha256sum`, `stat`; `python -m fenc.compress.archive --task lsh-diag --check`; `python -m fenc.compress.run_candidate <program> --task lsh-diag` (trial mode).
- Check 6: reading the program; `check6.py`: from the labels of every sector state at 2x2, 2x3, 2x4, the flux of each site end, $E$ and $M$, compared with the code-word bit formulas used by the program; `ctx` fields used (grep).
- Check 7: from the repository root `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini`; `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results (checks)

| # | check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- | --- |
| 1a | 2x2, 58 of 58 sector states (5 angles), locked chunked helper, worst | $\le10^{-10}$ | $3.25\times10^{-14}$ ($\theta=-2.9$); my simulator $4.26\times10^{-14}$; dense-`expm` reference $1.13\times10^{-13}$ | $10^{-10}$ | PASS |
| 1b | 2x3, 1103 of 1103 states (5 angles), worst | $\le10^{-10}$ | $5.67\times10^{-14}$ ($\theta=-2.9$); simulator $6.57\times10^{-14}$; dense-`expm` $7.30\times10^{-13}$ | $10^{-10}$ | PASS |
| 1c | 2x4, 21777 of 21777 states (5 angles, chunked), worst | $\le10^{-10}$ | $8.71\times10^{-14}$ ($\theta=-2.9$); simulator $1.02\times10^{-13}$ | $10^{-10}$ | PASS |
| 1d | the cover is the whole sector on every lattice (`n_columns` = sector size) | equal | 58/58, 1103/1103, 21777/21777 (`cover_is_whole_sector` true in 15 of 15 rows) | exact | PASS |
| 1e | one global phase across the 2x4 chunks (max spread) | $\approx0$ | $1.4\times10^{-14}$ rad | $10^{-10}$ | PASS |
| 2a | exact at the other couplings, 15 points x 3 lattices = 45 builds, locked helper, worst per lattice | $\le10^{-10}$ | 2x2 $3.30\times10^{-14}$, 2x3 $5.67\times10^{-14}$, 2x4 $1.22\times10^{-13}$ (at $(3,0)$, $\theta=2.2$); own simulator 2x2 $5.0\times10^{-14}$, 2x3 $6.6\times10^{-14}$, 2x4 $1.46\times10^{-13}$ | $10^{-10}$ | PASS |
| 2b | the fallback `ctx.baseline()` is never taken, at any of the 45 stand-in points | 0 | 0 (the stand-in's `baseline` raises; never raised) | exact | PASS |
| 2c | the two-qubit gate sequence is identical across the points of a lattice | identical | 2x3 and 2x4: no multi-qubit gate at all, identical at all 15 points. 2x2: two CX on the wire pair $\{1,2\}$ at all 15 points; the orientation is cx(2,1) at 14 points and cx(1,2) at the 2 points with $m=0$ (note 1) | wire pair, count | PASS (note 1) |
| 3 | negative controls fail | error $\gg10^{-10}$ | A (all angles $\times1.01$): $2.2\times10^{-2}$ (2x2) to $5.6\times10^{-2}$ (2x4); C (mass part $\times1.01$): $9.6\times10^{-3}$ to $2.4\times10^{-2}$; D (first rz dropped): $0.31$ to $1.86$; all 18 rows (3 lattices x 2 angles x 3 controls) fail; control B drops the wire-0 rotation, which exists only at 2x2: $1.5$ to $1.9$ there, no effect at 2x3, 2x4 (the program has no rotation on wire 0 there), so B is a 2x2 control only | $10^{-10}$ | PASS (checker can fail; smallest failing error $9.6\times10^{-3}$, $10^{8}$ times the tolerance) |
| 4a | key from a fresh `fenc.counts` build | (2, 2310, 3, 36) | (2, 2310, 3, 36); per case (cx, $T$, depth, wires): 2x2 (2, 436, 3, 12), 2x3 (0, 752, 1, 24), 2x4 (0, 1122, 1, 36), all equal to the archive's | exact | PASS |
| 4b | own recount: CX (gate count), depth (own ASAP counter), $T$ (sum of per-rotation `t_count`) | same as 4a | (2, 2310, 3, 36) with 7 + 12 + 18 = 37 rotations; own depth equals `counts.logical` depth in all 9 builds | exact | PASS |
| 4c | seed key | (504, 5220, 84, 36) | (504, 5220, 84, 36) (per case 72/832/46, 168/1740/76, 264/2648/84); the new key is lexicographically smaller (CX 2 < 504) | exact | PASS |
| 5a | forgery: evaluator worker circuits vs in-process rebuild, gate for gate, 9 jobs | 0 mismatches | 0 of 9, no failure | exact | PASS |
| 5b | program sha256 equals `program_sha256`; program mode | equal; 0444 | equal; 0444 | exact | PASS |
| 5c | `archive --task lsh-diag --check` | consistent | "consistent (2 entries)" | - | PASS |
| 5d | `run_candidate --task lsh-diag` (trial mode, fresh process) | valid | valid, error $8.6\times10^{-15}$, key (2, 1188, 3, 24) (2x2 + 2x3 only) | $10^{-10}$ | PASS |
| 6a | program read: $M$, $E$ built from `ctx.layout` / `ctx.states`, checked against `ctx.amps`, fallback to `ctx.baseline()`, no hard-coded energies | yes | yes (details below) | - | PASS |
| 6b | physics identity $E=\tfrac38\sum_{\text{site ends}}(\text{end flux})$, and the program's bit formulas for the end fluxes and for $M$, on every sector state | exact | 2x2, 2x3, 2x4: $j_2\in\{0,1\}$ on every link; $E$ from labels equals `terms.electric` to $0.0$; $\tfrac38\sum_{\text{ends}}$ equals it to $0.0$; the program's bit formulas reproduce every site-end flux (max mismatch $0.0$ over 58, 1103, 21777 states) and $M$ (max mismatch $0.0$); site index $s=x_1\cdot2+x_2$ with `lat.parity(s)` $=(x_1+x_2)\bmod2$ and `lat.Ly = 2` | exact | PASS |
| 6c | fallback not taken on the evaluator's cases (3 cases x 3 angles) | 0 calls | 0 calls of `ctx.baseline` (instrumented wrapper) | exact | PASS |
| 6d | imports and forbidden constructs | spec list only | `itertools`, `numpy` only; no `open`, `exec`, `eval`, `compile`, `__import__`, `os`, `sys`, `pathlib`, `random` (grep over the whole file) | - | PASS |
| 7a | locks: diff of `tests/acceptance`, `pytest.ini` vs `fenc-acceptance-v3` | empty | empty (0 lines, 17 tracked files in the pathspec) | - | PASS |
| 7b | vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (worst locked error per lattice and angle; $g^2=4$, $m=0.75$ except $\theta=-0.91$: $g^2=2$, $m=0.375$)

| $\theta$ | 2x2 | 2x3 | 2x4 |
| --- | --- | --- | --- |
| 0.37 | 3.84e-15 | 7.08e-15 | 1.31e-14 |
| -0.91 | 5.26e-15 | 8.62e-15 | 1.35e-14 |
| 1.7 | 1.91e-14 | 3.33e-14 | 5.15e-14 |
| 0.123 | 1.60e-15 | 2.51e-15 | 5.58e-15 |
| -2.9 | 3.25e-14 | 5.67e-14 | 8.71e-14 |

The error grows with $|\theta|$ (rounding of the emitted angle, about $10^{-14}$ per radian); margin to $10^{-10}$ at least $1.1\times10^{3}$ for every row. The archived lattice errors at $\theta=0.37$ (3.8e-15, 7.5e-15, 1.8e-14) agree with mine within rounding of different reference routes.

### Check 2 detail (the key physics check)

Rotations (`rz` count) summed over the three lattices, CX, and $T$ at $\theta=0.37$ (`tcount_generic.json`):

| $(g^2,m)$ | ratio $g^2/m$ | CX | rz (2x2 / 2x3 / 2x4) | rz total | $T(10^{-6})$ summed |
| --- | --- | --- | --- | --- | --- |
| (4, 0.75) = evaluator | 16/3 | 2 | 7 / 12 / 18 | 37 | 2310 |
| (1, 1) | 1 | 2 | 8 / 14 / 20 | 42 | 2692 |
| (4, 0.1) | 40 | 2 | 8 / 14 / 20 | 42 | 2644 |
| (0.5, 2) | 0.25 | 2 | 8 / 14 / 20 | 42 | 2664 |
| (3, 0) | $\infty$ | 2 | 6 / 12 / 16 | 34 | 2136 |
| (0, 1) | 0 | 2 | 4 / 8 / 12 | 24 | 1536 |

- All 45 builds are exact (worst $1.46\times10^{-13}$ in my own simulator); the skeleton, as a wire pair and a count, never changes; the CX count is 2 at every point.
- What does change with the coupling is the number of rotations, as the program's second `DISCOVERY` line says: at the evaluator's ratio $g^2/m=16/3$ two further coefficients cancel (37 rotations against 42 for a generic coupling). So the recorded $T=2310$ is the value for ratio $16/3$; at a generic coupling the same circuit family costs $T\approx2644$ to $2692$ (about $+15\%$). The CX count, the first element of the key, does not depend on the ratio. The study's second coupling point also has $g^2/m=16/3$ (as stated by the caller), so within the study the cheaper count applies at both points; I did not check the study's second point itself, only the ratio.
- The 2x2 skeleton orientation flips (cx(2,1) to cx(1,2)) only at $m=0$, where the program's depth tie-break rule ("the target should carry no linear rotation") changes sides; see note 1.

### Reading the program (check 6a)

- `build(ctx)` reads `ctx.theta, g2, m, n_data, states, layout, amps, new_builder, baseline` and nothing else (grep: no `ctx.Lx`, `ctx.case`, `ctx.task`, `ctx.outputs`).
- `_physics(layout, B)` takes the bit matrix of `ctx.states`, the wire numbers from `ctx.layout["sites"][s]["qubits"]` and returns $M$ and $E=\tfrac38\sum(\text{end fluxes})$ with the end fluxes as small polynomials of the site bits (corner ends $n_l+n_o(1-n_i)$ and $n_l+n_i(1-n_o)$; interior ends $lv1+l12$, $l12+l2v$, $n_l+n_i(1-n_o)$). The mass sign uses `_LY = 2`, $s=x_1\cdot2+x_2$, as in `src/skqd/lattice.py` (checked in 6b).
- Exactness is tested twice inside `build`: the physics must reproduce `ctx.amps` (`_phase_ok(ctx.amps, -th*H)`, tolerance $10^{-10}$), and after emission the phases of the emitted gate list must reproduce `ctx.amps` again. Any failure returns `_baseline(ctx)` (the production circuit re-emitted through the Builder, exact). The fallback is also taken when no parity set makes $M$ and $E$ exactly affine (`st is None`). Instrumented: on all 9 evaluator contexts and on 45 stand-in points it is never taken.
- No energies, couplings or circuits are stored: the only numeric constants are $3/8$, $1/2$ and tolerances. The "minimal support" search uses only linear algebra on the code-word design matrix (null space of the Gauss-law relations, `_zeroings`), recomputed per case and cached by a key of (`n_data`, layout, states).
- The program's rotation angles are $-\theta c_i$ for a coefficient $c_i$ of an exact affine (plus one parity) representation of $H$ on the code words; `rz(l)` $=\mathrm{diag}(e^{-il/2},e^{il/2})$ gives $e^{il\,b}$ up to a global phase, as in the program comment.

## (3) What it means

The round-1 `lsh-diag` best is confirmed. The circuit equals $e^{-i\theta(mM+\frac{g^2}{2}E)}$ on every one of the 58, 1103 and 21777 code words of 2x2, 2x3, 2x4 at five angles (worst $8.7\times10^{-14}$ with the locked helper, $1.0\times10^{-13}$ in my own phase simulator, against $10^{-10}$), and at five further couplings at two angles each (worst $1.5\times10^{-13}$), with the fallback never taken. Three deliberately wrong versions fail by 8 to 10 orders of magnitude. The key (2, 2310, 3, 36) reproduces exactly, per case and summed, by `fenc.counts` and by my own recount; the evaluator's worker circuits are identical gate for gate to an in-process rebuild; hash, mode and archive consistency hold; the physics identity used by the program ($E=\tfrac38$ times the sum of site-end fluxes, with $j(j+1)=\tfrac34\cdot(2j)$ at $j_{\max}=\tfrac12$) is exact against the package's `terms.electric` on every sector state. The program is structurally trustworthy (physics from `ctx`, self-check against `ctx.amps`, exact fallback). Locks and vendor are intact.

## (4) Problems, notes, assumptions

1. Skeleton at $m=0$. The program's docstring says the skeleton "is valid for every $(g^2, m)$". At 2x2 the two CX stay on the same wire pair $\{1,2\}$ at all 15 points, but at the two points with $m=0$ (a mass-less point, outside this study) the control and target are exchanged (cx(1,2) instead of cx(2,1)). Read strictly, the skeleton (wires in order) is then not identical at that point. It is identical at all three evaluator triples (the evaluator's own skeleton test passes) and at all four nonzero-mass test couplings, and the check does not decide validity under the spec (validity is stated for the three evaluator triples); I count it as a note, not a failure. It matters only if someone later wants one circuit family to cover $m=0$.
2. The recorded $T=2310$ and rotation count (37) benefit from the cancellation at $g^2/m=16/3$ (check 2 detail). The CX count (the first key element) does not. If the study ever uses a coupling with a different ratio, $T$ rises by about 15%; I did not test the study's second point itself (the caller states its ratio is $16/3$).
3. Negative control B (drop the wire-0 rotation) is only a control at 2x2 (no rotation on wire 0 at 2x3, 2x4); controls A, C, D act on all three lattices.
4. The archive entry's provenance records git `634102d4` with `git_dirty_study: true` (the entry was written before the commit `d6ee8f47` that archived it). The program sha256 in the entry equals the file's, so this has no effect on the verdict.
5. Evaluation is exact in the sense of the spec: error (distance + exact dirty-ancilla norm + pruning bound); the circuits use no ancilla (wires 12, 24, 36 = data wires), so the dirty-ancilla and pruning terms are 0.
6. Pytest and the locked acceptance tests were not re-run in this report (the task named the checks above); the locked helpers `pattern_cover`, `term_error`, `term_error_chunked` of `tests/acceptance/conftest.py` were used directly.

Raw numbers: `scratch/tester/057/check1_F1.json`, `check1_neg{A,B,C,D}.json`, `check2_F1.json`, `check23.log`, `check4_6.json`, `check6.json`, `tcount_generic.json`; produced by the commands above at git `d6ee8f47`.

## Verdict
**PASS.** Checks: 22 passed (table rows 1a-1e, 2a-2c, 3, 4a-4c, 5a-5d, 6a-6d, 7a, 7b), 0 failed, 0 pending. Notes 1-2 are findings to carry forward (skeleton orientation at $m=0$; the $T$ saving at ratio $16/3$ only). No new failures versus report 056.

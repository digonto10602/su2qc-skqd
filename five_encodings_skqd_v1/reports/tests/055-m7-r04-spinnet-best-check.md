# Tester report 055: M7 step 7.4, round 4, task `spinnet-hop`, independent check of the new task best (and the T-versus-angle question)

- Date: 2026-11-18. Git: `d871c196` (study folder). The only difference to the commit that archived the candidate, `ea09e3b4`, is `notes/STATUS.md`; `git status --short compress tests` is empty, so program, archive and tests are exactly the committed ones. Machine: omnicommander, cores 13-14 only (one core per process), `ulimit -v 6000000` (6 GB) on every process, `OMP/OPENBLAS/MKL_NUM_THREADS=1`, `FENC_SRC` unset, `PYTHONPATH=src`. Mode: `step`. No random numbers are involved (fixed angles, deterministic builds).
- Plan in force: `prompts/003` as amended by `prompts/004` (row 7.4).
- Related reports: 054 (round-3 spinnet best, the template of this report), 050 (round-2 spinnet best), 053 (twelve-hop final best, depth recount method). Scripts, logs, raw JSON: `scratch/tester/055/` (summary: `summary.json`); nothing was written outside this report and that folder; no process left running.
- Candidate: program `compress/programs/spinnet-hop/F4/004-z8-sign-group-open-walk.py` (sha256 `06f9ef38...275362a`, mode 0444), entry `compress/archive/spinnet-hop/entries/r04-F4-004.json`, archived key (CX, T-count at precision $10^{-6}$, depth, wires) = (843, 21632, 111, 11), archived error $1.04\times10^{-14}$. Other round-4 entries: r04-F1-004 (843, 21672, 161, 11), r04-F3-004 (843, 21648, 126, 11), r04-F2-004 (843, 21632, 199, 11); previous best r03-F3-003 (843, 21716, 177, 11).

## (1) What was asked
Verify independently that the new `spinnet-hop` best really implements the hopping evolution $e^{-i\theta H_\gamma}$ on every link, that its recorded cost is right (with the depth, 111, recounted a second way because it is the deciding element against r04-F2-004), that the archive was not forged, and that the program's built-in tables are only search aids with an exact fallback. Extra, as a measurement and not a pass/fail check: does the ranking of the five equal-CX programs on the T count, which the key measures at $\theta=0.37$ only, hold at other angles?

Glossary. *CX* = CNOT gate, the two-qubit gate whose count is the main cost. *T-count* = number of T gates after approximating every rotation to precision $\varepsilon=10^{-6}$ (Ross-Selinger synthesis, via `fenc.counts.t_count`). *Key* = tuple (CX, T, depth, wires) compared in that order; for this task CX and T are summed over the 21 link cases, depth and wires are the maximum. *Depth* = length of the longest chain of gates on the circuit lowered to {cx, h, s, sdg, t, tdg, x, z, rz}, every gate counting as one layer. *Pattern-complete cover* = the set of basis states that show every bit pattern the circuit's qubits can take in the charge sectors $2B=0,2$. *Term error* = norm distance between (circuit applied to an encoded state) and the exact $e^{-i\theta H_\gamma}$ applied to it, worst over the cover, after removing one global phase; leakage into ancilla wires is included. *Chunked* = 2x4 (37165-dimensional space) processed 400 columns at a time by the locked helper, which returns one phase per chunk. *Hint* = a table inside the program (`HINTS`, keyed by the link-class signature, one entry per class) that names which gate frame, which Walsh support (set of Pauli-$Z$ parities) and which mask to try first. *Fallback* = the program's own general search over frames, used when no hint is given.

## (2) What was done (from `five_encodings_skqd_v1`, wrapper `scratch/tester/055/run.sh`, `CORE=13` or `14`)
- Check 1: `run.sh check1.py <program> check1_F4.json 0.37,-0.91,1.7,0.123,-2.9` (`fenc.compress.evaluate.embedded_terms`, then the LOCKED `conftest.pattern_cover` and `conftest.term_error` (2x2, 2x3) or `conftest.term_error_chunked` (2x4), both sectors, uncapped cover). Negative control: the same script on `scratch/tester/055/neg/F4/004-neg.py`, a scratch copy in which `theta = float(ctx.theta)` is replaced by `1.01 * float(ctx.theta)` (`diff`: line 1856 only, so the emitted circuit and the program's own self-check both use $1.01\,\theta$), angles 0.37 and -2.9.
- Check 3, 4: `run.sh check23b.py compress/archive/spinnet-hop/entries/r04-F4-004.json` (asserts `task.aggregate == "sum"`; key rebuilt from `fenc.counts` in a fresh process; the evaluator worker builds, 63 jobs = 21 cases x 3 angles, compared gate for gate with an in-process rebuild). Depth recount: `depth.py` (own per-wire counter on the lowered circuit, own longest-path relaxation, `fenc.counts`; plus equivalence lowered versus builder circuit as a matrix, up to a global phase) and `depth_qk.py` (Qiskit `QuantumCircuit.depth()` of `su2plaq.metrics.logical.lower(circuit)`). `python -m fenc.compress.archive --task spinnet-hop --check`.
- Check 5: reading the program; `check5a_F4.py` (hint path instrumented, fresh module per angle, 5 angles); `skel.py` (entangling skeleton at 11 angles); `order.py` (forward versus reversed call order in two fresh processes); hint-free scratch copy `nohint/F4/004-nohint.py` (`USE_HINTS = False` and `HINTS = {}`, `diff`: line 1810 only) timed with `check5b.py` (21 cold builds at $\theta=0.37$, locked lattice check on 7 cases) and `evalnohint.py` (whole evaluator `evaluate_program(..., "full")`).
- Item 6: `run.sh item6.py <program> item6_<id>.json 0.37,-0.91,1.7,0.123,-2.9` for the five archived programs (read-only; same pipeline as the key: `mod.build(case.context(theta)).circuit()`, `counts.t_count(circuit, 1e-6)`, summed over the 21 cases, only `theta` changed).
- Check 7: `git diff --name-only fenc-acceptance-v3 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini`; `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet`.

## Results (checks)

| # | check | expected | got | tolerance | verdict |
| --- | --- | --- | --- | --- | --- |
| 1a | 2x2 error (4 terms x 5 angles = 20 rows), worst | $\le10^{-10}$ | $3.48\times10^{-15}$ (2x2-hop1, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1b | 2x3 (7 terms x 5 angles = 35 rows), worst | $\le10^{-10}$ | $1.44\times10^{-14}$ (2x3-hop2, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1c | 2x4 (10 terms x 5 angles = 50 rows, chunked) worst | $\le10^{-10}$ | $1.44\times10^{-14}$ (2x4-hop2, $\theta=-2.9$) | $10^{-10}$ | PASS |
| 1d | one global phase over the 2x4 chunks (max spread of chunk phases) | $\approx0$ | $2.4\times10^{-16}$ rad | - | PASS |
| 2 | negative control ($1.01\,\theta$ in emission and self-check) | error $\gg10^{-10}$ | 42 of 42 rows fail; error $3.70\times10^{-3}$ ($\theta=0.37$) to $2.90\times10^{-2}$ ($\theta=-2.9$) | - | PASS (checker can fail) |
| 3a | key from fresh `fenc.counts` build | (843, 21632, 111, 11) | (843, 21632, 111, 11); all 21 per-case (cx, T, depth, wires) equal the archive's | exact | PASS |
| 3b | depth, second way: own per-wire ASAP counter, own longest-path relaxation, `fenc.counts`, all on the lowered circuit | max 111 | 111 / 111 / 111 in every one of the 21 cases (max 111 at 2x4-hop3, next 101 at 2x4-hop5); CX sum own 843; lowered circuit equals builder circuit to $2.3\times10^{-15}$; gate names only {cx,h,rz,s,sdg,t,tdg,x,z} | exact | PASS |
| 3c | depth, third way: Qiskit `depth()` of `lower(circuit)` | max 111 | 111 (2x4-hop3), same per-case values as the archive | exact | PASS |
| 4 | forgery: in-process rebuild vs evaluator worker circuits, gate for gate, 21 cases x 3 angles | 0 mismatches | 0 of 63, no worker failure | exact | PASS |
| 4b | sha256 of program equals `program_sha256`; program file mode | equal; 0444 | equal; 0444 (`-r--r--r--`) | exact | PASS |
| 4c | entry file | as the other entries | sha256 `6426ba00...e094bbc`, mode 0644 (all spinnet entries are 0644, only programs are 0444); `valid` true, reason ok, error $1.04\times10^{-14}$, 63 build jobs, limit 345 s | $10^{-10}$ | PASS (note 1) |
| 4d | `archive --task spinnet-hop --check` | consistent | "consistent (17 entries)" | - | PASS |
| 5a | program read: circuit derived from `ctx`, hints only as search order, general fallback present | yes | yes (details below) | - | PASS |
| 5b | no T table or angle-indexed data in the program | none | `HINTS` has 11 class entries (one per link class); leaves: 186 int, 496 str, 22 bool, 0 float; the only float constants of the module are $0, 0.5, 1, 10^{-14}\ldots10^{-7}$; no use of `ctx.theta` outside the emission and the exactness check | - | PASS |
| 5c | all 5 angles, fresh module per angle: any hint rejected, any fallback search entered? | none | 0 rejected hint plans, 0 `rule_descs` (fallback) calls in 105 builds; all 21 cases hit a hint entry; hinted cold build 1.7-1.8 s per 21 cases, slowest single 0.18 s | - | PASS |
| 5d | imports and forbidden constructs | spec list only | `itertools`, `math`, `numpy`; no `open`, `exec`, `eval`, `compile`, `__import__`, `os`, `sys`, `pathlib`, `__file__`, `random`; `getattr(b, name)` only to dispatch builder methods from internal gate-name tables | - | PASS |
| 5e | entangling skeleton identical across angles | 0 mismatches | 0 over 11 angles ($0.37,-0.91,1.7,0.123,-2.9,0.001,3.1,\pi/8,\pi/4,\pi/2,0$) x 21 cases = 231 builds. The full list including one-qubit gates differs only at $\theta=\pi/2$ (16 cases) and $\theta=0$ (21 cases), where the rotations become Clifford gates and are written as s/z (note 3); none of the evaluator's angles | - | PASS |
| 5f | call-order / cache independence, forward vs reversed, 2 fresh processes | identical | 0 of 105 circuits differ | exact | PASS |
| 5g | hint-free copy (`USE_HINTS=False`, `HINTS={}`) exact, within build budget | exact; total $\le345$ s | whole evaluator: valid, reason ok, error $6.2\times10^{-15}$, wall 55.7 s (limit 345 s, 63 jobs); locked lattice check at $\theta=0.37$ on 2x2-hop0, 2x3-hop0/2/4, 2x4-hop3/5/7: worst $5.1\times10^{-15}$ | $10^{-10}$; 345 s | PASS |
| 5h | hint-free slowest single build vs 30 s | $<30$ s | 3.28 s (2x4-hop5); 2x3-hop5 2.89 s, 2x3-hop4 2.88 s; 21 cold builds 22.6 s in all | 30 s | PASS |
| 6 | locks: diff of `tests/acceptance`, `pytest.ini` vs `fenc-acceptance-v3` | empty | empty (0 lines) | - | PASS |
| 7 | vendor `sha256sum -c SHA256SUMS --quiet` | silent, exit 0 | silent, exit 0 | - | PASS |

### Check 1 detail (worst over the 5 angles; $g^2=4$, $m=0.75$; columns = size of the pattern-complete cover, label-cover size in brackets)

| case | columns (label) | worst error | | case | columns (label) | worst error |
| --- | --- | --- | --- | --- | --- | --- |
| 2x2-hop0 | 50 (50) | 2.16e-15 | | 2x4-hop0 | 156 (156) | 1.14e-14 |
| 2x2-hop1 | 30 (30) | 3.48e-15 | | 2x4-hop1 | 36 (36) | 3.48e-15 |
| 2x2-hop2 | 50 (50) | 3.23e-15 | | 2x4-hop2 | 234 (156) | 1.44e-14 |
| 2x2-hop3 | 30 (30) | 2.23e-15 | | 2x4-hop3 | 510 (340) | 1.39e-14 |
| 2x3-hop0 | 152 (152) | 1.14e-14 | | 2x4-hop4 | 170 (170) | 1.08e-14 |
| 2x3-hop1 | 36 (36) | 3.48e-15 | | 2x4-hop5 | 508 (340) | 5.68e-15 |
| 2x3-hop2 | 223 (152) | 1.44e-14 | | 2x4-hop6 | 234 (156) | 4.59e-15 |
| 2x3-hop3 | 223 (152) | 4.59e-15 | | 2x4-hop7 | 170 (170) | 1.08e-14 |
| 2x3-hop4 | 166 (166) | 1.08e-14 | | 2x4-hop8 | 156 (156) | 3.28e-15 |
| 2x3-hop5 | 152 (152) | 3.28e-15 | | 2x4-hop9 | 36 (36) | 2.23e-15 |
| 2x3-hop6 | 36 (36) | 2.24e-15 | | | | |

Worst per lattice: 2x2 $3.5\times10^{-15}$, 2x3 $1.4\times10^{-14}$, 2x4 $1.4\times10^{-14}$, against $10^{-10}$ (margin $\ge7\times10^{3}$); 105 rows. The pattern-complete cover is larger than the label cover for 2x3-hop2/3 (223 vs 152) and 2x4-hop2/3/5/6 (234, 510, 508, 234): the extra states are covered.

### Per-case cost (key components, `check23b.py`)
CX per case: 2x2: 25, 23, 25, 23; 2x3: 46, 23, 48, 50, 55, 36, 23; 2x4: 46, 23, 48, 71, 55, 59, 50, 55, 36, 23. Sum 843. T per case ranges 584 (23-25 CX) to 2032 (2x4-hop3, 71 CX); sum 21632. Depth max 111 (2x4-hop3, also the maximum of wires, 11). Relative to r03-F3-003: same CX, $-84$ T, depth $-66$ (177 to 111). Relative to r04-F2-004 (same CX and T): depth 111 against 199, so F4 wins the key on the third element; relative to r04-F3-004: $-16$ T and $-15$ depth.

### Reading the program (check 5a)
- `build(ctx)` builds a `Case` from `ctx.n_data`, `ctx.roles`, `ctx.states`, `ctx.h` (the exact link generator as a matrix). `ctx.case` is used only inside the cache key of a plan memo (together with `n_data` and the code states); `ctx.task`, `ctx.Lx`, `ctx.link` are never read. `ctx.theta` appears only in `float(ctx.theta)` for the emission and the exactness check.
- Hint path: `choose` calls `plan_frame(case, desc, support_labels=sup, mask_pref=mk)` for the one hint of the link class (class = signature of the two ends, direction, and the position of the link in its row and column), which re-derives and re-solves the alignment on `ctx.h` and returns `None` if it does not fit. Then `emit_ops` writes the circuit and `check_exact` compares it with $e^{-i\theta h}$ on the code columns (limit $10^{-9}$, else `RuntimeError`). Hints therefore select among exact alternatives; they carry no angles and no counts.
- Fallback: if no hint plan exists (unknown class, or hints off), `choose` scans `rule_descs(case)` (frame descriptions) with the same exact planner and keeps the cheapest of up to 3 aligned frames; it raises `RuntimeError("no aligned class frame")` if none aligns. Unlike the round-3 program there is no further `ctx.baseline()` level (note 2).
- Not hint-free in the strict sense: classes not among the 11 hinted ones go to the scan, which is exact but, on this set (21 cases all hinted), loses 84 T at $\theta=0.37$ (hint-free 21716 against 21632) and nothing in CX or depth.
- Proposer's claim "the T-per-angle table stayed in scratch and only hint choices are stored": consistent with what I find. The hints contain frame descriptions, Walsh support labels (strings of wire names such as `'b0'`, `'vx'`, `'xo1'`) and a mask index, and no number that could be a T count or an angle. Their *selection* was, however, made by minimizing T at $\theta=0.37$ (item 6 below).

### Hints off, forced fallback (check 5g, 5h)

| measurement | proposer's claim | tester |
| --- | --- | --- |
| CX sum (hint-free) | 843 | 843 (21 builds, `check5b.py`) |
| T sum at $\theta=0.37$ (hint-free) | about 21716 | 21716 (evaluator key (843, 21716, 111, 11)) |
| sum of 21 cold builds, one angle | - | 22.6 s |
| whole evaluator, 63 build jobs + lattice check, one core | 177.7 s | 55.7 s (limit 345 s) |
| slowest single build | 6.8 s | 3.28 s (2x4-hop5) |
| error | exact | evaluator $6.2\times10^{-15}$; locked lattice (7 cases) $5.1\times10^{-15}$ |

My times are below the proposer's (likely a more loaded machine on their side; mine ran one process per core, with one other job of mine on the neighbouring core at times). Exactness and the CX/T figures agree exactly. The hint-free depth is 111, equal to the hinted depth.

## Item 6 (measurement, not a pass/fail check): is the T ranking at $\theta=0.37$ the same at other angles?

Summed $T(\varepsilon=10^{-6})$ over the 21 cases, same counting pipeline as the key ($\mathrm{T_{sum}}=\sum_{\text{cases}}\,[\,T_{\text{fixed}}+\sum_{\text{rotations}}T_{\text{gridsynth}}(\theta_{\text{rot}},10^{-6})\,]$), builds at the given $\theta$ for each program (raw: `item6_*.json`). CX is 843 for all five programs at all five angles (checked).

| program | depth | $T(\theta=0.37)$ | $T(-0.91)$ | $T(1.7)$ | $T(0.123)$ | $T(-2.9)$ | mean of the 5 | mean of the 4 other angles |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| r03-F3-003 | 177 | 21716 | **21376** | 21664 | **21420** | **21628** | 21560.8 | **21522.0** |
| r04-F1-004 | 161 | 21672 | 21380 | 21660 | 21436 | 21644 | 21558.4 | 21530.0 |
| r04-F2-004 | 199 | **21632** | 21388 | **21652** | 21444 | 21652 | 21553.6 | 21534.0 |
| r04-F3-004 | 126 | 21648 | 21388 | **21652** | 21436 | 21644 | 21553.6 | 21530.0 |
| r04-F4-004 | 111 | **21632** | 21388 | **21652** | 21444 | 21652 | 21553.6 | 21534.0 |

(bold = lowest T of the column; ties both bold). T minus T of r04-F4-004 at the five angles, in the same order:

| program | 0.37 | -0.91 | 1.7 | 0.123 | -2.9 |
| --- | --- | --- | --- | --- | --- |
| r03-F3-003 | +84 | -12 | +12 | -24 | -24 |
| r04-F1-004 | +40 | -8 | +8 | -8 | -8 |
| r04-F2-004 | 0 | 0 | 0 | 0 | 0 |
| r04-F3-004 | +16 | 0 | 0 | -8 | -8 |
| r04-F4-004 | 0 | 0 | 0 | 0 | 0 |

Findings (numbers from the tables):
- r04-F2-004 and r04-F4-004 have identical per-case T at every one of the five angles (all 21 cases, checked): they use the same rotation angles and differ only in how the circuit is wired (depth 199 vs 111).
- The ranking at $\theta=0.37$ (F2 = F4 < F3 < F1 < r03-F3, spread 84 T) holds only at $\theta=1.7$ (F2 = F3 = F4 < F1 < r03-F3, spread 12 T). At $\theta=-0.91$, $0.123$ and $-2.9$ it is reversed or partly reversed: the oldest program, r03-F3-003, is the lowest by 12 to 24 T, and F4 and F2 are the highest.
- Over the four angles other than $0.37$, r03-F3-003 has the lowest mean (21522.0) and F2/F4 the highest (21534.0), a gap of 12 T. Over all five angles F2 = F3 = F4 tie at 21553.6, F1 is 4.8 T higher, r03-F3 7.2 T higher; every spread is $\le0.03\%$ of the total.
- So the 84 T that r04-F4-004 saves against r03-F3-003 in the key is a property of $\theta=0.37$: the T count of a rotation $r_z(2\theta c)$ at precision $10^{-6}$ is an irregular function of the angle, the proposer picked among equal-CX supports the one cheapest at 0.37 (its own docstring says so), and at the other angles that choice is neutral to slightly worse (about $-24$ to $+12$ T, i.e. at most 0.11% of the total). The CX saving (843, from the round-3 program onward) and the depth saving (177 to 111, the same at every angle because the skeleton does not depend on $\theta$, check 5e) do not have this angle dependence.
- Statement for the owner's decision: since the evaluator measures T at $\theta=0.37$ only, the archived T of 21632 is the correct value of the defined key, but T is not a robust ranking criterion between these five programs; the robust ordering is by CX (all equal) and then by depth, where r04-F4-004 (111) is the best of the five.

## (3) What it means
The new best `r04-F4-004` (key 843 CX, 21632 T, depth 111, 11 wires) is confirmed. The circuit equals the exact hopping evolution on the whole pattern-complete cover for 2x2, 2x3, 2x4 at five angles (worst $1.4\times10^{-14}$ against $10^{-10}$); a deliberately wrong circuit fails in 42 of 42 rows (smallest error $3.7\times10^{-3}$, about 11 orders above the correct circuit's $10^{-14}$); the key reproduces exactly and the depth 111 was counted three more ways (own ASAP counter, own DAG relaxation, Qiskit `depth()`), all 111; the evaluator's circuits match a fresh rebuild gate for gate (0 of 63); hash and archive check are consistent; the entangling skeleton does not depend on $\theta$; no hint is ever rejected; the hint-free fallback is exact, has the same CX (843) and depth (111), costs 84 more T and builds in 55.7 s against 345 s. Locks and vendor are intact.

## (4) Problems, notes, assumptions
1. Entry file mode: `r04-F4-004.json` is 0644, like every other spinnet entry; the program file is 0444. This is a property of `fenc.compress.archive`, not of this entry.
2. Compared with the round-3 program (four fallback levels) this program has no `ctx.baseline()` level: for a link class outside the 11 hinted ones whose frames do not align, `build` raises `RuntimeError("no aligned class frame")` and the evaluator would mark the program invalid. It cannot occur on the 21 evaluated cases (all hit a hint; the hint-free scan also succeeds on all 21). I report it as a robustness difference, not a failure.
3. Skeleton at special angles: at $\theta=0$ and $\theta=\pi/2$ some rotations $r_z(2\theta c)$ become Clifford gates and are emitted as s/z gates, so the one-qubit part of the circuit differs (37 of 231 builds); the entangling skeleton never differs. These angles are not used by the evaluator.
4. The T-count at $\theta=0.37$ was the tuning target of the three round-4 programs F2, F3, F4 (item 6); this is allowed by the task definition (the key counts T at the nominal angle) but the gain is angle-specific; see item 6.
5. Commit: the study HEAD moved from `ea09e3b4` to `d871c196` (a STATUS-only commit) during my run; program, archive, tests unchanged. The `commit` field inside `check1_F4.json` is `d871c196`.
6. Timings were taken on cores 13 and 14 with one of my jobs on each at times; the shared machine has other users on other cores; memory stayed under the 6 GB cap for all processes (2x4 chunked check included).
7. A mistaken `rm -f /dev/null` was issued in one shell line after the work was complete; it was denied by permissions and had no effect.

Raw numbers: `scratch/tester/055/check1_F4.json`, `check1_neg.json`, `check5a_F4.json`, `check5b_nohint.json`, `evalnohint_F4.json`, `depth_F4.json`, `depth_qk.log`, `ord_fwd.json`, `ord_rev.json`, `skel.log`, `item6_r03F3.json`, `item6_r04F1.json`, `item6_r04F2.json`, `item6_r04F3.json`, `item6_r04F4.json`, `summary.json`; produced by the commands above at git `d871c196` (code identical to `ea09e3b4`).

## Verdict
**PASS.** Checks: 22 passed (table rows 1a-1d, 2, 3a-3c, 4, 4b-4d, 5a-5h, 6, 7), 0 failed, 0 pending. Item 6 is a measurement (no pass/fail). No new failures versus report 054.

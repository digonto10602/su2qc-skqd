# Tester report 043 — M7 step 7.1 (the evaluator: `fenc.compress.tasks`, `evaluate`, `run_candidate`)

- Date: 2026-11-17  Mode: `step`  Tester: Sonnet 5.5
- Git: HEAD `b3f60913` plus uncommitted builder changes (`src/fenc/compress/tasks.py`, `evaluate.py`, `run_candidate.py`; `tests/unit/test_compress_evaluator.py` (new), `test_compress_stubs.py`)
- Prompt in force: `prompts/003` §3.3 / §5 row 7.1 as amended by `prompts/004` §3.3, §4, §5 row 7.1; METHODS §14
- Related: `reports/tests/041-m7-step-7-0ab-pattern-cover.md`, `042-m7-step-7-0cd-verify-regen-report.md`, `reports/audits/003-m3-m4-gate.md` (N1), `reports/research/003-pattern-complete-covers.md`
- Raw material: `scratch/tester/043/` (`progs/*.py` = the 38 program files (adversarial programs plus the seed), `mkprogs.py`, `run1.sh`, `out/*.json|txt` = every verdict, `own_twelve_codes.py`, `own_g2m.py`, logs, `m7.xml`)

## Verdict: PASS on the locked ids and unit tests; 3 soundness defects found outside the locked tests (items D1-D3 of section 2), none lets a *wrong* circuit be scored valid

## 1. Done-checks (cores 12-14, 1 BLAS thread, `FENC_SRC` unset, pytest-safe `-c/--rootdir`, absolute paths, `-n 3`)

| check | expected | got | result |
|---|---|---|---|
| `m7` all rows incl. slow | green ids: E0, E1[*], E2-E8, slow E9[*]; E10, slow E10_2x4, E10_twelve, E11, E13[*], slow E12[*]; rest `NotImplementedError` only | 39 passed = the 19 of report 041 + 20 new: `test_evaluator::` E0 (1), E1 (2), E2, E3, E4, E5, E6, E7, E8 (1 each), E9 (2, slow); `test_evaluator_patterns::` E10 (1), E10_2x4 (1, slow), E10_twelve (1), E11 (1), E12 (2, slow), E13 (2). 204 failed, all 204 `NotImplementedError` (junit parse of `m7.xml`; no other error kind). 39 + 204 = 243. 123 s | PASS |
| `m1`, `m2`, `m3`, `m4`, `m5` non-slow | green | 26, 43, 149, 53, 51 passed | PASS |
| `tests/unit` non-slow | green | 476 passed in 65 s | PASS |
| lock check (plan 004 §10: `git diff --name-only fenc-acceptance-v3 -- tests/acceptance pytest.ini`; untracked in `tests/acceptance`) | both empty | both empty | PASS |
| vendor `sha256sum -c SHA256SUMS` | all OK | 0 lines not OK; `git status vendor` empty | PASS |

## 2. Soundness: "can an invalid circuit be scored valid?"

Own adversarial programs (`progs/`), run with `python -m fenc.compress.run_candidate <prog> --task <id> --trial|--full` (verdicts in `out/`). Baseline seed program = `ctx.baseline()` re-emitted through the Builder.

**Seed keys.** twelve-hop (CX, T(1e-6), depth, qubits) = **(544, 1932, 975, 12)** in trial and full (error $3.95\cdot10^{-14}$ / $2.11\cdot10^{-13}$): equal to the plan. spinnet-hop trial (1712, 57920, 2150, 8); full **(5596, 209760, 8412, 9)**, error $2.75\cdot10^{-13}$. The CX sum 5596 equals the sum of the `logical.cx` of the 21 hop rows of `results/counts/general_spinnet_2x{2,3,4}.json` (my sum: 5596). (The counts files' $T(10^{-6})$ sum is 211376, not 209760: they cost the circuits at the step angle, the evaluator at $\theta=0.37$; not a discrepancy.)

| adversarial program | task, mode | expected | got | result |
|---|---|---|---|---|
| wrong angle (`baseline(1.001 theta)`) | twelve trial / spinnet trial | invalid, `inexact` | `inexact`, $6.4\cdot10^{-4}$ / $9.1\cdot10^{-4}$ | PASS |
| constant angle 0.37 (right only at the first angle) | both, trial and full | `inexact` | `inexact`, 0.84-1.19 (all rows) | PASS |
| wrong at $\theta=1.7$ only, same skeleton | trial | valid (trial uses 2 angles, by design) | valid ($3.95\cdot10^{-14}$, $8.07\cdot10^{-14}$) | as designed |
| same | full | `inexact` | `inexact`, $1.2\cdot10^{-3}$ (twelve), $1.7\cdot10^{-3}$ (spinnet, all 21 cases) | PASS |
| wrong at $\theta=1.7$ only, via an extra ccx ladder (skeleton changes) | full | invalid | `skeleton` ("differs at theta = 1.7") | PASS |
| sign flip on pattern 1 (a pattern the label cover misses), `2x3-hop2` only | spinnet trial | `inexact`, only that case wrong | `inexact`, error 2.000; exactly 1 of 11 cases above tolerance (`2x3-hop2`) | PASS |
| sign flip on one valid code (#37 of 80) | twelve trial | `inexact` | `inexact`, 1.983 | PASS |
| sign flip on a NON-code pattern | twelve trial and full | stays valid (don't-care) | valid, $3.95\cdot10^{-14}$ / $2.11\cdot10^{-13}$ (full: all 11 lattice rows $\le2.1\cdot10^{-13}$) | as designed |
| dirty ancilla (CX data → ancilla, not undone) | twelve / spinnet trial | `inexact` (dirty norm) | `inexact`, 2.000 / 2.000 (all 11 spinnet cases) | PASS |
| relative phase ($p(10^{-3})$ on one wire) | both | `inexact` | `inexact`, $5.0\cdot10^{-4}$ / $5.4\cdot10^{-4}$ | PASS |
| **global phase differing per case and per angle** (`global_phase` of an appended circuit) | both, trial; twelve full | valid (a global phase is unobservable; the phase is fitted per case/angle, plan "one global phase") | valid, $4.8\cdot10^{-14}$ / $8.1\cdot10^{-14}$ / $2.5\cdot10^{-13}$ | as designed |
| entangling skeleton depends on the angle (extra CX pair when $\theta>0$) | both | `skeleton` | `skeleton` ("differs at theta = -0.91") | PASS |
| non-set gate through the public API (`b.rx`) | twelve trial | refused | `build_error` (`AttributeError: no attribute 'rx'`) | PASS |
| non-set gate through `append_qiskit` (`rzz`) | twelve trial | `gate_set` | `gate_set` (message lists the allowed set) | PASS |
| **non-set gate injected with `b._ops.append(("rzz"/"u"/"rxx", ...))`, or a `Builder` subclass whose `circuit()` adds `rzz`** | twelve and spinnet trial | `gate_set` | **valid** (D1) | **FAIL (defect D1)** |
| 70 ancillas | both trial | `wires` | `wires` ("7 data wires, 82 wires" / "6 data wires, 76 wires") | PASS |
| exactly 62 wires / 63 wires | twelve trial | valid / `wires` | valid (qubits 62) / `wires` (63) | PASS |
| builder with 8 data wires | twelve trial | `wires` | `wires` ("8 data wires, 8 wires") | PASS |
| empty circuit | twelve trial | `inexact` | `inexact`, 0.62, key (0, 0, 0, 7) | PASS |
| identity padding (10 CX-CX pairs) | twelve / spinnet | valid, cost grows | valid; CX 544 → 564 (+20 = 1 case × 20) / 1712 → 1932 (+220 = 11 × 20): the lowering does not cancel padding | PASS |
| returns a `QuantumCircuit`, raises `ValueError`, forbidden `import os`, no header, syntax error | twelve trial | `contract` / `build_error` | `contract`, `build_error`, `contract`, `contract`, `contract` | PASS |
| **`raise SystemExit(0)` in `build`, or `exit(0)` at import** | twelve trial | not valid; CLI exit code $\ne0$ | **`run_candidate` exits with rc 0 and prints nothing** (D2) | **FAIL (defect D2)** |
| **`while True: pass` in `build`** | twelve trial | a verdict | no verdict, hangs until my external `timeout 25` killed it (rc 124) (D3) | **FAIL (defect D3)** |
| dense `UnitaryGate` returned by a `Builder` subclass (exact by construction) | twelve trial | refused | uncaught `ValueError: gate 'unitary' cannot be lowered` (traceback, no verdict, rc 1) | not scored valid; D1 |
| non-unitary `reset` injected through `b._ops` (to "clean" a dirty ancilla) | twelve trial | never valid | uncaught `ValueError: gate 'reset' cannot be simulated` (traceback, rc 1) | not scored valid; D1 |

**Invalid-code input that a physical state can reach.** None for `twelve-hop`. Independent enumeration (`own_twelve_codes.py`; the 80 valid local codes from `_local_problem()`, bit strings of every basis state of both sectors restricted to the 7 local wires of every link): number of patterns outside the 80 codes = 0 on all 4 links of 2×2, all 7 of 2×3, all 10 of 2×4 (union of shown patterns 52, 80, 80). The sign flip on a non-code pattern stays valid in full mode with all 11 lattice rows $\le2.1\cdot10^{-13}$, consistent. For `spinnet-hop` the local states are a superset of the sector patterns (all patterns of the whole basis), so a program wrong on a pattern only the other sectors show is called inexact (conservative direction).

**Defects found (outside the locked tests; none turns a wrong circuit into a valid one).**
- **D1 gate set is only enforced on the Builder's methods and `append_qiskit`.** `evaluate_program` does not re-check the gate set of the circuit returned by `b.circuit()`; the vendored `su2plaq.compress.evaluate._gate_violations(qc)` (class identity, which the vendored evaluator applies) is unused. An out-of-set gate written into `b._ops` (private but writable), or added by a `Builder` subclass (`from su2plaq.compress.builder import Builder` is allowed by the import whitelist), is scored. Measured: 20 injected `rxx(0.0)` + 20 `u(0,0,0)` gave CX 544 → 584 (+40: `rxx` lowers to 2 CX), valid, so the cost is counted honestly and I found no way to buy a cheaper circuit with it; but "gate outside the set is refused" does not hold for this path, and non-lowerable / non-simulable gates (`unitary`, `reset`) raise an uncaught `ValueError` instead of a `gate_set` verdict. (guess: the builder relied on `Builder._emit`.)
- **D2 `SystemExit` is not caught.** The `except Exception` clauses in `evaluate_program` do not catch `BaseException`, so a program that calls `exit()` / `raise SystemExit(0)` terminates `run_candidate` with exit code 0 and no output; the CLI documents "exit 0 iff valid". A proposer that reads the exit code would count it as a valid program. (Through `evaluate_program` itself the process dies and nothing is scored valid.)
- **D3 no timeout / no isolation (builder's open point (a), confirmed).** The vendored `su2plaq.compress.evaluate.evaluate_program` builds in a subprocess with `BUILD_TIMEOUT_S = 120` and an audit hook; `fenc.compress.evaluate` imports the program (`load_program`, which executes the file) in the parent. An infinite loop hangs the loop. Recommendation: build in a subprocess with a timeout, catch `BaseException` there, apply `_gate_violations`; or at least a SIGALRM limit (the vendored `_time_limit`).

## 3. The builder's open points

**(a)** in-process, no timeout: confirmed, see D3 (rc 124 under an external 25 s timeout) and D2.

**(b) early-exit failures leave `cases` empty.** Confirmed and in line with the plan ("`cases` lists every case also when the program is inexact"; plan 004 §4 says nothing for other failures): `inexact` lists all cases (relative-phase program: 11 of 11 spinnet trial cases with their errors; the sign-flip program shows exactly one bad case; the `wrong_angle_third_only` full run lists 21 cases and 21 lattice rows). `contract`, `build_error`, `gate_set`, `wires` and `skeleton` stop at the first case: `fail_on_2x3_only` (build error on the 2x3 cases) returns `cases = []` although the 2x2 cases were fine; a program inexact on `2x2-hop1` and over-wired on `2x3-hop0` reports `wires` only. My view: acceptable for validity (a failure is a failure) but the proposer loses information; listing the cases evaluated before the stop would be cheap. Not a soundness issue.

**(c) twelve-hop scope.** In mode `trial` there is no lattice run (`lattice == []`). Per case trial checks: the program's 7-wire core on the 80 valid local codes ($\eta=i$ only, since `_twelve_cases("trial")` has the single case `eta=i`), at the first two angles, plus the entangling-skeleton, wire and gate-set checks. It does not check the $\eta=\pm1$ cores (the $y$-links) and not the Jordan-Wigner sandwich $C\cdot{\rm core}\cdot C$ or the lattice. Full mode: 3 cases; `case.lattice` = every link of 2×2 and 2×3 with that $\eta$: my run lists 11 lattice rows, `eta=i`: 2×2 `hop0`, `hop2`; 2×3 `hop0`, `hop2`, `hop3`, `hop5` (6); `eta=+1`: 2×2 `hop1`, 2×3 `hop1`, `hop6` (3); `eta=-1`: 2×2 `hop3`, 2×3 `hop4` (2); 6 + 3 + 2 = 11 = 4 + 7 links, each link exactly once, with `n_columns` / `n_label_cover` = 58/50, 217/152, 30/30, 36/36, 166/166, as in the verify files. The builder's remark "trial checks only $\eta=i$ links" is therefore: trial checks the $\eta=i$ *core*, no lattice link. OK as designed (embedded_terms "trial" = the $x$-links, used by locked E13).

**(d) lattice run at fixed $g^2=4$, $m=0.75$.** The hopping term does not depend on either. Evidence (`own_g2m.py`): $\max|H_{\rm hop}(g^2,m)-H_{\rm hop}(g'^2,m')|=0$ (exactly) over all hop groups of 2×2 and 2×3 for the points (4, 0.75), (2, 0.375), (7, 0.1) (`ks.groups`), while the diagonal group differs by 4.5 and a plaquette by 0.25 between the two study points; and `terms.build_term(enc, Lx, "hop", l, 0.37, g2, m)` gives identical circuits for (4, 0.75), (2, 0.375), (9, 0.1) for spinnet 2×2 `hop0`, 2×3 `hop2`, `hop4`, `hop5` and twelve at the same links. Fine.

**(e) `error` = max(local, lattice), lattice at the first angle only.** Sound: the program's validity at all three angles is carried by the local check (skeleton fixed, locally exact at every angle); the lattice run checks the embedding (the spectator argument, the Jordan-Wigner layers, the pattern cover) at one angle, as plan 004 §3.3 states. For `twelve` the lattice error can exceed the local error by up to $\sqrt{80}$, which makes the full-mode verdict more conservative, not less (seed: local $\le1.6\cdot10^{-13}$, lattice $\le1.6\cdot10^{-13}$). Plan wording ("at the first angle") is followed. Mixing the two in one number is cosmetic; the `lattice` list keeps them separate.

## 4. Timings (idle cores 12-14, one thread, `wall` printed by `run_candidate`)

| task | trial | full | builder's figure |
|---|---|---|---|
| twelve-hop (seed) | 1.1 s | 2.1 s | 1.1 / 2.1 s |
| spinnet-hop (seed) | 3.4 s | 40.6 s | 3.4 / 40.9 s |

Spinnet full: 21 lattice rows, largest error $2.6\cdot10^{-13}$, 636 added columns over the label covers.

## 5. Failures of locked checks
None. Defects D1-D3 are my findings against the soundness question, not locked ids; D2 and D3 and the exception-instead-of-verdict part of D1 are straightforward to close in `evaluate.py` / `run_candidate.py` (catch `BaseException`, subprocess with timeout, `_gate_violations`). I recommend closing them before the M7 gate or recording them as known limitations in METHODS §14 and the proposer brief (plan 004 §8.2), and adding unit tests.

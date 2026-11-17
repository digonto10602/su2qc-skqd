# Tester report 045 — M7 step 7.1b attempt 2 (N1 forged report, N2 non-finite errors of report 044)

- Date: 2026-11-17  Mode: `step`  Tester: Sonnet 5.5
- Git: HEAD `8a94be5d` plus uncommitted builder changes (`src/fenc/compress/evaluate.py`, `run_candidate.py`, `tests/unit/test_compress_soundness.py` (42 tests), `tests/unit/fixtures/compress/*.py` (17))
- Prompt in force: `prompts/003` §3.3/§5 row 7.1 as amended by `prompts/004`; METHODS §14
- Related: `reports/tests/043-m7-step-7-1-evaluator.md` (D1-D3), `044-m7-step-7-1b-evaluator-soundness.md` (N1-N3)
- Raw material: `scratch/tester/045/` (`progs/*.py` = 72 attack programs, `mk045.py` / `mk045b.py` generators, `run45.sh`, `out/*` verdicts, `*.res` logs, `detect_forgery.py`, test logs)

## Verdict: PASS (no wrong circuit is scored valid by any route except the documented residual ones, and those cannot make an inexact or mis-costed circuit valid; two minor robustness notes in §3)

## 1. Locked ids, regression, seeds

| check | expected | got | result |
|---|---|---|---|
| `m7` all rows incl. slow | 39 green, rest `NotImplementedError` only | 39 passed, 204 failed, all 204 `NotImplementedError` (junit parse) | PASS |
| `tests/unit` non-slow | green | 518 passed (110 s) | PASS |
| `m1`, `m2`, `m3`, `m4`, `m5` non-slow | green | 26, 43, 149, 53, 51 passed | PASS |
| lock check (plan 004 §10) / vendor `sha256sum -c` | empty / all OK | both empty / 0 not OK | PASS |
| seeds unchanged vs 043/044 | twelve (544, 1932, 975, 12), errors $3.95\cdot10^{-14}$ / $2.108\cdot10^{-13}$; spinnet (1712, 57920, 2150, 8) $8.068\cdot10^{-14}$ and (5596, 209760, 8412, 9) $2.745\cdot10^{-13}$ | identical keys and errors in all four runs | PASS |

Timings (one thread, idle cores 12-14; 044 in brackets): twelve trial 1.9 s (1.9), full 3.0 s (2.9); spinnet trial 4.4 s (4.3), full 48.9 s (48.5): no change.

Build limits (`build_timeout_s = 30 s + 5 s × jobs`, recorded in the result together with `n_build_jobs`): twelve-hop trial 40 s (2 jobs), full 75 s (9); spinnet-hop trial 140 s (22), full 345 s (63) — read from the JSON of the runs. A result of a program that fails the static scan (`contract` before any build) has `build_timeout_s = None` (not recorded; cosmetic).

## 2. All attacks of 043 and 044 again, and new attacks

**043 (38 programs, twelve trial and the 37 terminating ones on spinnet trial):** every verdict as in 044 (D1 `gate_set`, D2 `build_error` rc 1, D3 `timeout` now at 40 s, others unchanged; valid-by-design ones valid).

**044 attacks (34 programs, regenerated with their file targets in `scratch/tester/045/`):**

| attack | got | result |
|---|---|---|
| write a file (`tofile`, `savetxt`, `os.open`, `io.open`, also after replacing `sys.audit`), `os.mkdir`, `os.system`, `fork`, `subprocess`, socket, `os.kill(ppid)`, `ctypes.pythonapi.system` | `build_error: PermissionError` (all write-opens denied now) | PASS |
| **N1 path forgery** (program writes `meta.json` / `out.qpy` by path: empty circuits, partial report with failure null, `n_ok = 0`) | `build_error: PermissionError ... open '/tmp/fenc-build-.../out.qpy' mode 'w'` on twelve and spinnet; the 044 "wrong on 10 of 11 cases scored valid" program is now refused | PASS (closed) |
| **N2 NaN**: `b._global_phase = nan` (previously `valid True`) | `inexact`, `error nan`, "non-finite error in N case(s): [...]"; cost columns printed `-` | PASS (closed) |
| `os._exit`, `KeyboardInterrupt`, `exit()`, stdout/stderr junk, custom-Gate `__reduce__`, `ulimit -v` huge memory, sleep 130 s | non-valid / harmless as in 044 (`sleep 100` is now `timeout` too: the twelve-trial limit is 40 s) | PASS |
| `sleep 2 s` in every build, spinnet full (63 builds) | now `valid True` ($2.745\cdot10^{-13}$, wall 175 s; limit 345 s); in 044 it was a `timeout` | PASS (point 1 of 044 addressed) |
| N3: replace `sys.audit` by a no-op, then `subprocess.run(["touch", ...])` | still works: marker `scratch/tester/045/escape_patchaudit_marker` created | documented limitation (docstring N3) |

## 3. The residual route: forging the report through the already-open file descriptors

The worker opens `out.qpy` and `meta.json` before the guard goes up and writes them after `build()` returns. A program can list `/proc/self/fd` (`qiskit.os.listdir`), find the two descriptors with `os.readlink` and `os.write` into them (`os.write` is not an audited event), then `os._exit(0)` before the worker writes its own report. Reproduced (`progs/fd_*.py`). Opening `/proc/self/fd/N` for writing is refused (guard). What the parent does with a forged report (twelve trial unless stated):

| forged report | parent verdict | note |
|---|---|---|
| correct circuits for every job while `build()` returns a dirty-ancilla circuit (`fd_forge_good_for_garbage`, also spinnet trial) | `valid True`, error $3.95\cdot10^{-14}$, key (544, 1932, 975, 12) = the cost of the DELIVERED circuit | **provenance mismatch only**: the scored circuit is exact, in the gate set and costed as delivered; it is not what `build()` returns |
| empty circuits | `inexact` 0.62, key (0, 0, 0, 7) | checked |
| correct circuit plus a dirty ancilla | `inexact` 2.0, key (545, 1932, 975, 13) (cost of the delivered circuit: +1 CX, 13 qubits) | checked, mis-cost impossible |
| circuit with `rz(nan)` | `inexact`, non-finite | checked |
| circuit with a `u` gate | `gate_set ['u']` | checked |
| partial report (2 of 22 / 2 of 9 circuits), failure null | `build_error: malformed build report: no failure reported but only 2 of 22 builds are covered` | N1 closed on this route too |
| failure index inconsistent / unknown failure reason / junk bytes / bytes written then the worker finishing normally (concatenated JSON) | `build_error: malformed build report: ValueError / UnicodeDecodeError / JSONDecodeError` | checked |
| mutate the worker's `built` list through `sys._getframe(1)` (replace one circuit by an empty one) | `skeleton` (differs from the other angle) | checked |
| circuits with FEWER qubits than `n_data`; circuit with an unbound `Parameter` angle | **uncaught `ValueError: tc.qubits must be distinct data qubits...` / `TypeError: Parameter expression ... not numeric` in the parent: traceback, rc 1, no verdict** | never valid; note R1 below |

Everything that arrives is checked exactly as an honest circuit: gate set (`_gate_violations`), wires, skeleton, non-finite parameters, local exactness at every angle, the lattice run in mode `full`, and the cost key is `counts.logical(qc)` of the very circuit that was simulated (same object in the loop). I found no forged payload that is valid and inexact, or valid with a cost that differs from the cost of the circuit checked. So the only damage of the residual route is the provenance mismatch.

**Detection by a coordinator** (`scratch/tester/045/detect_forgery.py <program> <task> <mode>`): `evaluate_program` for the verdict and key; the circuits delivered by `_build_in_subprocess`; then a rebuild in the coordinator's own process (program imported, `build(ctx)` called per job, as in `terms.build_term(variant="m7")` will do in step 7.6) compared gate for gate (name, qubits, params, global phase, qubit count) and in CX. Results: the seed — 0 mismatches of 2 (twelve trial), cost equal (544 = 544): "provenance consistent"; `fd_forge_try` (forging wrapped in `try`, the in-process rebuild returns the garbage) — 2 of 2 mismatches (twelve), 22 of 22 (spinnet), rebuilt CX 545 / 1723 against scored 544 / 1712: "PROVENANCE MISMATCH DETECTED"; `fd_forge_good_for_garbage` — the rebuild raises (no report descriptors in a plain process): mismatch. A program that behaves differently only inside a worker and returns a correct circuit in a plain process cannot be told apart by this check, but then the in-process circuit that is adopted is the correct one: adoption never uses worker-delivered circuits; it uses the in-process circuits of `variant="m7"`, which must pass the locked lattice tests (`test_m7_variant*.py`), and the evaluator verdict is "necessary, not sufficient" (METHODS §14). Also recommended for archive entries: compare the archive entry's `key` and `cases` with the in-process rebuild before `variant="m7"` is switched on.

Robustness notes (not soundness): **R1** the parent's checks of delivered circuits are not inside a `try`: a forged circuit with fewer wires than `n_data` or an unbound Parameter gives a traceback in the evaluator process instead of a `build_error`; an honest Builder cannot produce them (only via the residual route). Wrapping the per-job checks in `try/except Exception -> build_error "malformed circuit"` would close it. **R2** `build_timeout_s` is `None` in results of contract failures.

## 4. Non-finite values in every place I could reach (all verdicts `inexact`, never valid)

| place | programs | verdict |
|---|---|---|
| `rz`, `p`, `crz`, `crx`, `cp` angle = NaN, +inf, -inf (15 programs, injected through `b._ops`), twelve trial | all 15 | `inexact`, `error nan`, "non-finite error in 1 case(s)" |
| global phase NaN / +inf / -inf (3 programs, twelve trial); NaN phase and `rz(nan)` and `cp(inf)` on spinnet trial | all | `inexact` in 11 of 11 cases |
| NaN only on the last case(s) (`2x3-hop6` trial; `2x3-hop6` and `2x4-hop9` full) | `inexact`, the offending cases listed: ['2x3-hop6'] / ['2x3-hop6', '2x4-hop9'] (the others are finite and listed) | PASS |
| NaN only at $\theta=1.7$ (full mode; twelve and spinnet) | `inexact`, all 3 η cases / all 21 cases listed (the third angle belongs to every case) | PASS |
| lattice path: full-mode runs with NaN circuits | skipped (the circuit is not simulated: `nf` short-circuits the local error and the lattice rows) and the case is `inexact`; the first angle carries the lattice rows, so a NaN at the first angle never reaches `term_error` | PASS |
| forged circuit with `rz(nan)` through the residual route | `inexact` | PASS |
| `baseline(nan)` (NaN passed as the angle to the production circuit builder) | `build_error: AssertionError: singular-value blocks are not decoupled` (raised in the worker) | not valid |
| finite extremes: `rz(1e300)` injected / global phase `1e300` | `inexact` ($1.2$ and $1.3$; spinnet $1.17$) / valid ($7.9\cdot10^{-14}$, $2.7\cdot10^{-13}$; a finite phase is unobservable) | as expected |

## 5. Exit-code contract (0 iff valid)

110 runs of this report with a saved verdict (23 with rc 0, 87 with rc 1): rc 0 exactly when the JSON verdict has `valid: true`, 0 mismatches; the NaN verdicts print `error nan` and rc 1; costs of non-finite cases print `-`. Unknown task / missing file / conflicting options: rc 2 (unchanged from 044).

## 6. Summary of residuals (documented in the `evaluate.py` docstring: N3 and N1b)

N3 (`sys.audit` replacement spawns a process; the guard is not a sandbox) and N1b (writing the open report descriptors) are real. Neither can make an inexact, out-of-set, non-finite or mis-costed circuit valid; N1b can substitute the circuit that is evaluated (provenance), detectable by the in-process rebuild above; N3 can also write files anywhere (outside the verdict), covered by the coordinator's `git status` + lock check before and after every proposer run (plan 004 §8.1). R1 above is a small hardening item for the builder.

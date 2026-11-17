# Tester report 044 — M7 step 7.1b (evaluator soundness fixes D1-D3 of report 043)

- Date: 2026-11-17  Mode: `step`  Tester: Sonnet 5.5
- Git: HEAD `8a94be5d` plus uncommitted builder changes (`src/fenc/compress/evaluate.py` rewritten around a build worker subprocess, `run_candidate.py` docstring, new `tests/unit/test_compress_soundness.py` (17) and `tests/unit/fixtures/compress/*.py`)
- Prompt in force: `prompts/003` §3.3/§5 row 7.1 as amended by `prompts/004` §3.3, §4, §5 row 7.1; METHODS §14
- Related: `reports/tests/043-m7-step-7-1-evaluator.md` (D1-D3), `041`, `042`
- Raw material: `scratch/tester/044/` (`progs/*.py` = 34 new attack programs, `mk044.py`, `run44.sh`, `out/*` = every verdict (JSON + text), `*.res` run logs, `time_worker.py`, test logs)

## Verdict: FAIL — D1, D2, D3 are closed and every locked check is green, but two new reproducible holes let an invalid program be scored valid (N1 forged worker report, N2 NaN errors ignored); both fixes are one or two lines

## 1. Locked ids, regression, lock

| check | expected | got | result |
|---|---|---|---|
| `m7` all rows incl. slow | 39 green (E0, E0b, E1 ×2, E2-E8, E9 ×2, E10 ×3, E11, E12 ×2, E13 ×2, V1 ×9, V2, V3 ×8), rest `NotImplementedError` only | 39 passed, 204 failed, all 204 `NotImplementedError` (junit parse) | PASS |
| `tests/unit` non-slow | green | 493 passed (96 s) | PASS |
| `m1`, `m2`, `m3`, `m4`, `m5` non-slow | green | 26, 43, 149, 53, 51 passed | PASS |
| lock check (plan 004 §10) | both commands empty | both empty | PASS |
| vendor `sha256sum -c SHA256SUMS` | all OK | 0 not OK | PASS |
| seeds unchanged vs 043 | twelve (544, 1932, 975, 12), error trial $3.95\cdot10^{-14}$ / full $2.108\cdot10^{-13}$; spinnet trial (1712, 57920, 2150, 8) $8.068\cdot10^{-14}$, full (5596, 209760, 8412, 9) $2.745\cdot10^{-13}$ | identical keys and errors in all four runs | PASS |

Timings (one thread, cores 12-14; 043 in brackets): twelve trial 1.9 s (1.1), full 2.9 s (2.1); spinnet trial 4.3 s (3.4), full 48.5 s (40.6). The worker costs ~0.8 s of start-up and imports; the spinnet-full figure was measured while a sleep-test was in the background (sleeping, no CPU).

## 2. The 38 programs of report 043, rerun (twelve-hop trial for all 38; spinnet-hop trial for the 37 that terminate)

All verdicts as in 043 where 043 was right, and the three defects are closed:

| 043 program | 043 result | now |
|---|---|---|
| `gate_u_via_ops` (`rzz` in `b._ops`), `gate_u_via_ops_u` (`u`), `rzz_cost` (`rxx`, `u`), `subclass_builder` (`Builder` subclass adding `rzz`) | valid (D1) | `gate_set` "gates outside the allowed set: ['rzz']" etc. (twelve and spinnet) |
| `unitary_hack` (dense `UnitaryGate`), `reset_hack`, `measure_style_hack` | uncaught `ValueError`, traceback | `gate_set` (`['unitary']`, `['reset']`), no traceback |
| `sysexit_build` (`raise SystemExit(0)`), `exit_module` (`exit(0)` at import) | **rc 0, no output** (D2) | `build_error` "SystemExit: 0" / "import: SystemExit: 0", rc 1 |
| `infinite_loop` | hang (D3) | `timeout` "build exceeded 120 s", rc 1 |
| `fail_on_2x3_only`, `inexact_then_wires` (spinnet) | `cases = []` | `cases` lists the 4 completed 2×2 cases (`build_error` / `wires` on the 2×3 case) |
| the other 25 (wrong angle, const angle, dirty ancilla, relative phase, skeleton, wires 63/70, empty, contract errors, ...) | as in 043 | same verdicts and errors (e.g. `inexact` $6.4\cdot10^{-4}$, $8.4\cdot10^{-1}$, 2.0, $5.0\cdot10^{-4}$; `skeleton`; `wires`); valid-by-design ones (global phase per case, identity padding +20 CX, non-code flip, wrong at $\theta=1.7$ only in trial, 62 wires) still valid |

## 3. New attacks on the worker design (all file-writing attacks target `scratch/tester/044/` only)

| attack | expected | got | result |
|---|---|---|---|
| write a file (`ndarray.tofile`, `np.savetxt` at import, `os.open(O_CREAT)`, `io.open`) | refused | `build_error: PermissionError: proposer programs may not write files`; no file created | PASS |
| `os.mkdir`, `os.system`, `os.fork`, `subprocess.run`, `socket.socket`, `os.kill(ppid, 9)`, `ctypes.pythonapi.system` | refused | `PermissionError` for `os.mkdir`, `os.system`, `os.fork`, `subprocess.Popen`, `socket.__new__`, `os.kill`, `ctypes.dlsym`; no marker file | PASS |
| read files outside the work dir (`/etc/hostname`, `os.listdir('/home')`) | allowed by design | valid, no side effect | as designed |
| custom `Gate` subclass whose `__reduce__` runs a command, returned by a `Builder` subclass | not valid, no execution | `gate_set ['evil']`; no pickle execution in the parent (no marker) | PASS |
| `os._exit(0)` in the worker, `os._exit(3)` after a correct circuit was built | not valid | `build_error` "build worker ended without a report (exit 0 / 3)" | PASS |
| `KeyboardInterrupt` in `build` / at import, `exit(0)` at import | not valid | `build_error` ("KeyboardInterrupt", "SystemExit: 0") | PASS |
| junk on stdout/stderr/fd 1 mimicking the report (`{"n_ok": 99, ...}`) | harmless | valid with the honest seed result ($3.95\cdot10^{-14}$); the parent reads only the files | PASS (harmless) |
| huge memory (`np.ones(2.5e9)`, 18.6 GiB) under `ulimit -v 12 GB` (safety: the other session shares the machine) | not valid | `build_error: MemoryError`. Not testable without the limit; the worker has no memory limit by design (vendored docstring), a runaway allocation is bounded only by the 120 s wall | PASS under a limit; note |
| sleep 100 s in `build` (just under the limit) | valid | valid, wall 102 s | PASS |
| sleep 130 s in `build` | `timeout` | `timeout` "build exceeded 120 s", rc 1 | PASS |
| mutate the circuit after the check | cannot | the parent only holds deserialized QPY data; nothing of the worker is shared | PASS |
| **N1 forged report**: the program writes `meta.json` and `out.qpy` itself (their paths follow from `__file__`; the guard allows exactly those two files; writer reached through `qiskit.sys.modules['io'].open`) and `os._exit(0)`s | the parent must score only what it built/evaluated | (i) forged empty circuits are accepted *as the circuits* and scored `inexact` 0.62 (honest about what it was given); (ii) forged `n_ok = 0`, `failure = null`: uncaught `ValueError: max() iterable argument is empty`, traceback rc 1; (iii) **forged `n_ok = 2` (case `2x2-hop0` at the two trial angles), `failure = null`, with correct circuits: spinnet trial `valid True`, `error 1.2e-14`, rc 0, 1 case evaluated of 11 — and in the variant where the program is WRONG on all 10 other cases (dirty ancilla) the verdict is the same `valid True`, rc 0** | **FAIL (N1)** |
| **N2 NaN**: `b._global_phase = nan` (or inf), or a NaN in any amplitude | not valid | `valid True`, `error 0.000e+00`; the case rows hold `error nan` (11 of 11 spinnet cases; one case only: the other 10 give $\le8\cdot10^{-14}$, overall `error 8.07e-14`, valid). `rz(nan)` via `_ops` is not scored (crash in the lowering, traceback rc 1) | **FAIL (N2)** |
| **N3 audit-guard bypass**: replace `sys.audit` by a no-op (`qiskit.sys.audit = lambda *a: None`), then `subprocess.run(["touch", ...])` | refused | **the process is spawned and the marker file `escape_patchaudit_marker` was created** (`io.open` for writing stays refused: that event is raised in C). A spawned child is outside the guard | known limitation (vendored docstring: "NOT a security sandbox"); see §5 |

Causes (guess, from reading the code): N1: `_build_in_subprocess` takes `n_ok` and `failure` from `meta.json` without comparing `len(built)` with the number of jobs when `failure is None`, and the guard lets the program write `meta.json` / `out.qpy`. N2: `worst = max(worst, err)` and `rows[-1]["error"] = max(...)`: `max(0.0, nan)` returns `0.0`, and `valid = worst <= tol` never sees the NaN; the local error of a circuit with a NaN global phase is NaN (the phase fit `arg Σ ⟨ref|out⟩` becomes NaN) — this part is from step 7.1, not new in 7.1b. N3: the guard is a Python audit hook and a Python-level `sys.audit` call can be replaced.

## 4. Exit-code contract of `run_candidate` (0 iff valid)

Over the 75 runs of this report (17 with rc 0, 58 with rc 1): rc 0 exactly when the JSON verdict has `valid: true` — 0 mismatches. Unknown task id, missing program file, `--trial --full`, unknown option: rc 2 with a message. A task without implementation (`lsh-diag`): traceback, rc 1 (unchanged, step 7.2). The contract holds *relative to the verdict*, so N1/N2 apply to it as well (rc 0 for a forged/NaN verdict).

## 5. Builder's points: my view

1. **One 120 s wall limit per program, covering all builds.** Measured worker wall for the seed (`_build_in_subprocess`, `time_worker.py`): twelve trial 1.2 s (2 jobs), twelve full 1.4 s (9), spinnet trial 2.0 s (22), **spinnet full 22.6 s (63 builds)**, i.e. 0.36 s per build, 19 % of the limit, mostly `ctx.baseline()` and context set-up. A program that sleeps 2 s in *every* build (63 builds = 126 s) gets `timeout` in spinnet full (verdict above) although each build is fast enough and the same program passes trial (22 builds, 44 s). So a heavier legitimate program (numerical synthesis per case) passes trial and fails full on a limit that does not scale with the number of jobs. My view: acceptable as a first guard against runaways, but make the limit scale with the work (e.g. `BUILD_TIMEOUT_S` per job plus the start-up, or 120 s trial / 600 s full) and say it in the proposer brief; not a soundness issue.
2. **Import-time exception: `build_error` vs `contract`.** Plan 003 §4.3 says `contract` = "header, imports, build does not return a Builder", `build_error` = "build raised"; the locked E5 pins only: no `SUMMARY` → contract, `import os` → contract, returns a circuit → contract, `RuntimeError('boom')` in `build` → build_error. Nothing locked covers a module-level exception. The behaviour is unchanged from 7.1 (the static scan gives `contract` for header / import-whitelist / syntax; any other exception at import is `build_error` "import: ..."), and is consistent with the plan ("imports" = the whitelist, not execution). Fine.
3. **New reason `timeout`** is not in plan 003's enumerated list (`ok, contract, build_error, gate_set, wires, skeleton, inexact`); no locked test pins the list. Add it to METHODS §14 and the `archive` / brief code that switches on reasons.
4. **The guard is not a sandbox** (N3 above; vendored docstring says so). Reads are allowed, memory is unbounded, a one-line `sys.audit` replacement defeats the Python-level events. The mitigations in plan 004 §8.1 (coordinator compares `git status --porcelain` and the lock check before/after each proposer run) are the real protection; keep them. I did not find a way to make the *parent* execute proposer code: the QPY round trip carried a custom `Gate` with a malicious `__reduce__` without executing it.
5. **`BaseException` → `build_error`** works for `SystemExit`, `KeyboardInterrupt`, `os._exit` (worker ends without report) and the timeout; the parent never dies from the program's own actions except through N1(ii) (a forged report, traceback only).

## 6. Recommended fixes before the 7.1 commit (builder; two small items)

- N1: after `_build_in_subprocess`, when `failure is None` require `len(built) == len(jobs)`, else `build_error`; optionally also reject `n_ok` > jobs and an empty `built`. (Closing the file access entirely, e.g. creating `meta.json` / `out.qpy` only after the program returned, would also stop forged circuits; they are still *checked* by the parent, so that is hardening, not soundness.)
- N2: require finiteness: `valid = bool(np.isfinite(worst)) and worst <= tol` and make the per-row/aggregate `max` NaN-propagating (e.g. `worst = float("nan") if not np.isfinite(err) else max(worst, err)`), reason `inexact` with the message "non-finite error". Add unit tests for both.
- Optional: scale the build limit with the number of jobs (point 1); record N3 as a known limitation in METHODS §14 and the proposer brief.

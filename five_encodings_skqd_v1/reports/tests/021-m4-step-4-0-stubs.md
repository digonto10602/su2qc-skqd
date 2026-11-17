# Tester report 021 -- M4 step 4.0 (stubs for M4, M5, M7), mode `step`

- Date: 2026-11-17
- Git: `83db17e3` (HEAD), working tree with uncommitted step-4.0 changes (`src/fenc/{decoder_stats,params,skqd_run}.py`, `src/fenc/terms/twelve.py` modified; `src/fenc/compress/`, `src/fenc/terms/archive.py` new)
- Prompt in force: `prompts/003-compressed-skqd-report-hopping-compression-plan.md` (tag `fenc-acceptance-v2`), step 4.0 (§4, §5, §6)
- Related reports: `reports/tests/019-m3-step-3-9-counts-verify.md` (last M3 step), report 020 (M3 gate, other tester, not read, not touched)
- Builder note read: `scratch/builder4/step-4.0-notes.md`; everything below was re-measured independently.
- Environment: `PATH=~/miniforge3/envs/coding/bin`, `FENC_SRC` unset, `taskset -c 15-17`, 1 BLAS/OMP thread, `PYTHONDONTWRITEBYTECODE=1`, `vendor/.../tools/pytest-safe -n 2`, absolute paths, one pytest call per milestone folder (`scratch/tester/021/env.sh`). Deterministic tests, no seeds. Raw logs: `scratch/tester/021/{m4,m5,m7,full_m1,full_m2,full_m3,unit}.log`, scripts `iface.py`, `cache_time.py`.

## Verdict (first pass): FAIL (one defect, one-line fix; everything else in the done-check passes) -- superseded by "Re-check after fix" below: PASS

The six done-check items pass numerically, but the diff of `src/fenc/terms/twelve.py` moves the decorator `@functools.lru_cache(maxsize=None)` from `_hop_local_gates` onto the new stub `plaquette_archive`. This is a regression of existing code that no acceptance test can see (a silent loss of memoisation, not a physics change). It should be fixed before commit.

## Check table

| # | check | expected | got | tol | result |
|---|---|---|---|---|---|
| 1 | lock intact: `git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini` and `git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance` | no output | no output from either | exact | PASS |
| 1b | vendor integrity `cd vendor/su2qc-encoding-0eb4b72 && sha256sum -c SHA256SUMS --quiet` | no output | no output, rc 0 | exact | PASS |
| 2 | collection of `tests/acceptance` | 450 tests, 118 slow, no collection errors | 450 collected; `-m slow`: 118/450 collected (332 deselected); no error lines | exact | PASS |
| 3a | m4 non-slow (`-m "not slow"`) | every failure `NotImplementedError` only | 49 failed, 4 passed; 49 `E` lines, all `NotImplementedError`; 0 hits of ImportError/AttributeError/TypeError/ModuleNotFound | exact | PASS |
| 3b | m5 non-slow | same | 48 failed, 3 passed (`test_M5_D3_default_is_unchanged[spinnet|lsh|twelve]`); 48 `E` lines all `NotImplementedError`; 0 other types | exact | PASS |
| 3c | m7 non-slow | same | 79 failed, 0 passed; 79 `E` lines all `NotImplementedError`; 0 other types | exact | PASS |
| 4 | `m4/test_helper_selfcheck.py` H1, H2 (2 rows), H3 | green | 4 passed in 1.5 s (H1, H2[1.0-0.0], H2[-1.0-0.2955...], H3) | exact | PASS |
| 5a | m1 full incl. slow | green | 27 passed (152 s) | exact | PASS |
| 5b | m2 full incl. slow | green | 47 passed (12.8 s) | exact | PASS |
| 5c | m3 full incl. slow | green | 125 passed (71.8 s) | exact | PASS |
| 5d | m1+m2+m3 total | 199 (plan §6) | 27 + 47 + 125 = 199 | exact | PASS |
| 5e | `tests/unit` | green | 251 passed (53.5 s) | exact | PASS |
| 6a | `params.SHOTS` | `(10,30,100,300,1000,3000,10^4,3*10^4,10^5)` (§3.2, §4) | identical, 9 values | exact | PASS |
| 6b | `params.VARIANTS` | `("general","compressed","m7")` | identical | exact | PASS |
| 6c | `params.ARCHIVE` | `{"twelve":"r05-F4-005","spinnet":"r02-F1-002"}` | identical | exact | PASS |
| 6d | `compress.tasks.TASKS` | `("twelve-hop","spinnet-hop","lsh-transcoder","lsh-diag")` | identical | exact | PASS |
| 6e | stub signatures vs §4.1-4.3 | `circuit_rng(seed,shots,c)`, `sample(name,Lx,psi,shots,rng)`, `subspace(name,Lx,counts,twoB,refs)`, `solve(Lx,g2,twoB,indices,m=None)`, `run_cell(name,Lx,g2,twoB,shots,seed,m=None,keep=False)`, `single_flip(name,Lx,twoB,sample=None,seed=20261116,sector_known=True)`, `plaquette_archive(Lx,index,theta,g2,m=None,entry_id="r05-F4-005",outer="none")`, `archive.entry(encoding,entry_id)`, `archive.program_circuit(encoding,entry_id,alpha,beta)`, `tasks.get(task_id)`, `evaluate_program(path,task_id,mode="trial")`, four CLI modules with `main(argv=None) -> int` | all match by `inspect.signature` | exact | PASS |
| 6f | no expected numbers hard-coded beyond §4 constants | none | new source holds only SHOTS, VARIANTS, ARCHIVE, TASKS, the default `entry_id`, and strings; no energies, counts or tolerances added | -- | PASS |
| 6g | `single_flip(sector_known=True)` unchanged; `False` raises before any work | yes | diff: 7-line change, `False` branch raises first, `True` path untouched; m5 D3 (default unchanged) 3 passed | -- | PASS |
| 7 | no unrelated change in the diff of existing code | only additions of stubs | `twelve.py`: decorator `@functools.lru_cache(maxsize=None)` at line 80 now decorates `plaquette_archive`; `_hop_local_gates` (line 89) has none; at HEAD lines 80-81 were `@functools.lru_cache` / `def _hop_local_gates` | exact | **FAIL** |

## Failure detail (check 7)

`git diff` of `src/fenc/terms/twelve.py`:
```
 @functools.lru_cache(maxsize=None)
+def plaquette_archive(Lx, index, theta, g2, m=None, entry_id="r05-F4-005", outer="none"):
+    ...
+    raise NotImplementedError(...)
+
+
 def _hop_local_gates(eta: complex, theta: float):
```
`python -I scratch/tester/021/iface.py` prints `hop_local_gates cached: False plaquette_archive cached: True`. One uncached call `_hop_local_gates(1j, 0.37)` costs 0.053 s (`scratch/tester/021/cache_time.py`); the function is called once per twelve-qubit hop term and the cache keys on `(eta, theta)` only, so it was shared across all 11/21 links. Effect today: a few percent of runtime, no change in any output (m1-m3 green, 199/199). Effect later: the M4/M7 counting scripts build many steps, and a cached `plaquette_archive` would return a shared mutable `TermCircuit` (a cache the plan does not ask for).
Best-guess cause: the stub was inserted directly under the existing decorator line. Fix (for the builder, one line): put `@functools.lru_cache(maxsize=None)` back directly above `def _hop_local_gates`, and decide separately whether `plaquette_archive` should be cached (not required by §4.1).

## Notes (not failures)

1. §4.1 prints `build_term(..., variant="compressed")` and `build_step(..., variant="compressed")`, but the code keeps the default `variant="general"`. This is correct and must stay: nine locked `m3` calls (e.g. `tests/acceptance/m3/test_circuits.py:51, 69, 111`) call them without `variant` and expect the general circuits, and every `m4` call passes `variant="compressed"` explicitly. The plan text should be read as "the new variant name", not "the new default". Flagged for the planner only if the coordinator wants the plan text amended.
2. `compress.tasks.get("bogus")` raises `NotImplementedError` (stub), not `ValueError` as §4.3 specifies for a final implementation. Acceptable at step 4.0; step 7.1 must implement the `ValueError`.
3. The "variant `m7`" path raises `NotImplementedError` through the existing `variant != "general"` guards (builder note); not re-verified beyond the m7 failures all being `NotImplementedError` (79/79).
4. The m4 and m7 logs have fewer `____ test` headers than `E` lines because of xdist grouping; counts used above are the `E NotImplementedError` lines (49 / 48 / 79), equal to the failed counts of the pytest summary lines.
5. `graphify affected` found no unique node for `single_flip` / `SHOTS`; coverage was decided by reading the diff (all changed symbols are exercised by `m1`-`m3`, `tests/unit`, and the m4/m5/m7 stubs tests above).

## Commands

```
source scratch/tester/021/env.sh     # PATH, unset FENC_SRC, 1 thread, PT="taskset -c 15-17 .../tools/pytest-safe -n 2"
git diff --name-only fenc-acceptance-v2 -- five_encodings_skqd_v1/tests/acceptance five_encodings_skqd_v1/pytest.ini   # empty
git ls-files --others --exclude-standard -- five_encodings_skqd_v1/tests/acceptance                                     # empty
$PT --collect-only -q tests/acceptance [-m slow]
$PT -m "not slow" -q tests/acceptance/{m4,m5,m7}        # separate calls
$PT -q tests/acceptance/m4/test_helper_selfcheck.py
$PT -q tests/acceptance/{m1,m2,m3}                      # separate calls, slow included
$PT -q tests/unit
python -I scratch/tester/021/iface.py ; python -I scratch/tester/021/cache_time.py
```

## Re-check after fix (coordinator moved the decorator back; same mode, same machine rules)

`git diff HEAD -- src/fenc/terms/twelve.py` is now a pure addition: the `plaquette_archive` stub (uncached, between `_plaquette` and the hopping section header); `@functools.lru_cache(maxsize=None)` sits directly above `def _hop_local_gates` again, as at HEAD.

| check | expected | got | result |
|---|---|---|---|
| `python -I scratch/tester/021/iface.py` | `_hop_local_gates` cached, `plaquette_archive` not; SHOTS/VARIANTS/ARCHIVE/TASKS and all signatures as §4 | `hop_local_gates cached: True plaquette_archive cached: False`; SHOTS (9 values), VARIANTS, ARCHIVE, TASKS all `True`; signatures unchanged from the first pass | PASS |
| m3 non-slow | green | 80 passed in 17.4 s | PASS |
| m3 full incl. slow (covers the twelve hopping slow tests) | green | 125 passed in 68.5 s (before the fix: 125 in 71.8 s) | PASS |
| m4 non-slow | NotImplementedError only | 49 failed, 4 passed; 49 `E NotImplementedError`, 0 ImportError/AttributeError/TypeError | PASS |
| m5 non-slow | same | 48 failed, 3 passed; 48 `E NotImplementedError`, 0 other | PASS |
| m7 non-slow | same | 79 failed; 79 `E NotImplementedError`, 0 other | PASS |
| `tests/unit` | green | 251 passed in 42.4 s | PASS |
| lock + vendor | no output | `git diff --name-only fenc-acceptance-v2 -- tests/acceptance pytest.ini`, `git ls-files --others ... tests/acceptance`, `sha256sum -c SHA256SUMS --quiet`: all empty / rc 0 | PASS |

Commands: `source scratch/tester/021/env.sh` then `$PT -q -m "not slow" tests/acceptance/m3`; `$PT -q tests/acceptance/m3`; `$PT -q -m "not slow" tests/acceptance/{m4,m5,m7}` (separate calls); `$PT -q tests/unit`; `python -I scratch/tester/021/iface.py`. Logs: `scratch/tester/021/re_*.log`. m1 and m2 were not re-run (the fix touches only `twelve.py`, which m1/m2 passed on before; m2 covers twelve encode/decoder and was not re-run -- say so if you want it).

### Final verdict: PASS

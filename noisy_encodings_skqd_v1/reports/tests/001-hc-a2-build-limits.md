# Tester report 001: Amendment A2 (build and assembly wall limits), workstream HC

- Date: 2026-12-08
- Git commit: 0ec27650 plus the uncommitted working tree (src/hc_evaluate.py, src/hc_assemble.py, scripts/hc_round.py, scripts/hc_report.py, tests_hc/)
- Prompt in force: `notes/PLAN-HC-vqe-compression.md`, Amendment A2 (lines ~892-1160); `prompts/` of the repo root is not the plan for this study
- Mode: step (this subproject has no `tests/acceptance/`; `~/.claude/bin/acceptance-check` answers "tests/acceptance/ does not exist", so it does not apply)
- Raw numbers: `results/hc/tester_a2_build_limits.json`
- Related: `scratch/builder/a2-precopy/README.txt` (pre-change copy), `scratch/fixer/hc-worker-state/REPORT.md`

## Commands

```
cd noisy_encodings_skqd_v1
taskset -c 0-13 /home/digimonk/miniforge3/envs/coding/bin/python -m pytest -q tests_hc -p no:cacheprovider --durations=8
git diff tests_hc/test_hc_worker_death.py                  # existing assertions
python scratch/builder/a2-precopy/make_links.py ; cp tests_hc/test_hc_round_timeouts.py <precopy>/tests_hc/
cd scratch/builder/a2-precopy/noisy_encodings_skqd_v1
OMP_NUM_THREADS=1 taskset -c 0-13 .../coding/bin/python -m pytest -q tests_hc/test_hc_round_timeouts.py -p no:cacheprovider
```
(system `python` has no pytest; the `coding` conda env was used.)  The 51 symlinks made by `make_links.py` and my copy of the test were removed afterwards (`find scratch/builder/a2-precopy -type l` gives 0).  `compress_h/archive/*/loop.json` md5 identical before and after.

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| `pytest -q tests_hc` | all pass (builder: 64) | 64 passed, 0 failed, 304.6 s, 11 DeprecationWarnings (fork in multithreaded process) | none | PASS |
| T1-T6, T9, T10, T12, T13 (`test_hc_build_limits.py`) and T7, T8, A6-still-works (`test_hc_round_timeouts.py`) | present and green | all present, all green | none | PASS |
| T11 `test_hc_worker_state`, `_assembly_parallel`, `_assembly_crasher`, `_worker_death` | green | green (inside the 64) | none | PASS |
| Constants (read from source, not only the test) | L1 150, L2 1800, L3 150, L4 172800 s; `BUILD_PER_JOB_S` 5, `BUILD_PER_FACTOR_S` 3 | `BUILD_STARTUP_S=150.0` (used for L1 and L3), `BUILD_JOB_LIMIT_S=JOB_LIMIT_S=1800.0`, `BUILD_TOTAL_LIMIT_S=172800.0`, 5.0, 3.0 | exact | PASS |
| Tolerances vs HEAD | `TOL_X1=1e-10`, `TOL_X3=1e-9`, `COVER_MIN=1e-6`, `ZERO_MAX=1e-12` unchanged | identical lines in HEAD and working tree; `git diff` has no line touching them | exact | PASS |
| Strict comparisons | hit only when elapsed is strictly greater | `worker_limit_hit`: `el > lim`; `total_limit_hit`: `tot > limit`; T13 tests 150 / 150.001, 1800 / 1800.001, L4 at and above the limit | exact | PASS |
| L4 only for candidate evaluations | `total_limit=assembly is None` | `evaluate_program` passes `total_limit=assembly is None`; `run_assembly` never passes it (default False); T4 shows verification run with `total_s` null and `build_worker_s` > limit not stopped | exact | PASS |
| No CLI flag / env var / per-round argument for any limit | none | none (`grep` of `add_argument` in hc_round / hc_run_candidate for limit/time: no match; the only environment variable read is the memory limit `HC_BUILD_MEM_GIB`, which is not among L1-L4 and was there before); `run_builds` has no `timeouts`, `run_assembly` / `_run_worker` no `timeout` parameter (T2) | none | PASS |
| Chunk weight | `5 + 3*max(1,nf)*(1+chain)` | `_job_weight` = `BUILD_PER_JOB_S + BUILD_PER_FACTOR_S*max(1,n_factors)*(1+chain_len)`; `_chunks` uses decreasing weight, ties lower index, least-loaded chunk (ties lowest), ascending indices, no empty chunk; T10 checks 6 jobs n=3 -> [[0,3],[1,4],[2,5]], n=20 -> six singletons | exact | PASS |
| `AssemblyTimeout` not an `AssemblyError` | `issubclass` false, is a `RuntimeError` | `class AssemblyTimeout(RuntimeError)`; T6 asserts `not isinstance(..., AssemblyError)` and record keys `{kind,index,case,tag,elapsed_s,limit_s}`; elapsed 5 < e <= 10 s for a 5 s limit | 5 s margin (plan T1/T6) | PASS |
| `hc_round.main` on assembly timeout | return 3, FAILED file with `assembly_timeout`, `withdraw_assembly_crasher` not called, loop.json byte-identical, no level record | T7 passes with exactly these assertions; `except E.AssemblyTimeout` placed after `except E.AssemblyError` | byte-exact | PASS |
| `hc_round.main` on verification timeout | return 3, `verification_timeout`, no `revoked`, loop.json byte-identical, verified once | T8 passes (`len(calls)==1`); the timeout test is made before `bad` is formed | byte-exact | PASS |
| Crasher rule still fires on a genuine `AssemblyError` | revokes an entry of this round | `test_round_loop_revokes_a_this_round_entry`, `..._refuses_an_earlier_round_unknown_...` pass | none | PASS |
| Evaluated failing unit still goes through A6 | revokes newest entry | `test_a_failed_unit_that_was_evaluated_still_goes_through_rule_A6` passes (also passes on the pre-change copy: unchanged behaviour) | none | PASS |
| T8 is meaningful | red on pre-change code, green on current | pre-change copy (md5 of `hc_evaluate.py` fe8a8375...): T8 FAILS with "an entry was revoked for a time limit", the log shows `A6: units [...] fail; revoking r01-flagflow-001` three times (revoke, re-verify, loop). T7 also fails there (no `AssemblyTimeout`), the A6 test passes. Current code: all three pass | none | PASS |
| Existing assertions not edited | none changed | `git diff tests_hc/test_hc_worker_death.py`: one line, `run_builds(..., chunks, [300.0, 300.0], cores=...)` -> `run_builds(..., chunks, cores=...)`. `test_hc_worker_state.py` is untracked (new with the fixer), so it has no diff; its two `run_builds` calls (lines 98, 114) have no `timeouts` argument and no assertion refers to it | none | PASS |
| No stale reads | no `build_timeout_s` read from a record, no `timeouts=` / `timeout=` passed to build functions | `grep` over src/ scripts/ tests_hc/: `build_timeout_s` / `assembly_timeout_s` appear only as the two reference-figure functions (docstrings say "decides nothing") and in tests; `hc_assemble.py`, `hc_round.py`, `hc_report.py` read `build_worker_s`, `build_job_s`, `timeout` only; `hc_selftest.py` calls `run_assembly(jobs)` | none | PASS |
| Per-job isolation and parallel assembly intact | `JobModules`, `_build_one`, `assembly_chunks` present and used | present; `test_hc_worker_state` (2 tests, 27 s each) and `test_hc_assembly_parallel` (incl. 1-way == 2-way identical IRs) pass | none | PASS |
| `acceptance-check` | not applicable | "tests/acceptance/ does not exist" (this study has no locked acceptance tests) | n/a | N/A |

## Not done / not covered

- The check (iii-a) of A1.4 on the 2x3 cases of `spinnet-start` (A2.10, tester duty) was not in this task and was not run; T10's `ir_sha256` equality for `jobs=1` vs `jobs=3` covers the same statement on a test program only.
- L3 (exit after `end`) is covered by the pure function in T13 only; no test makes a live worker hang at exit.  Not a failure of the plan's T5, which patches `BUILD_STARTUP_S` and therefore exercises L1.
- The A2.5 item 4 `MemoryPeak` of a 14-worker evaluation (builder duty) was not examined.
- Timing-sensitive tests (T1, T6, T4) were run once, alone on cores 0-13; T6 took 59 s because its two hung workers must spin to the 5 s limit plus warm-up.

## Observations (no failures)

1. `src/hc_context.py` also differs from HEAD (a `.copy()` of matrix parameters returned from the term cache in `Ctx.term_ir`).  It is not in the A2 file list; it looks like the fixer's change, but I could not tell from the diff alone.  It does not change any value.
2. `hc_assemble.choose` now takes `jobs, cores` and `hc_round.py` passes `a.jobs, a.cores` to it (the 14-worker assembly).  The A2 text lists only `build_s` for `choose`; the extra wiring is consistent with A2.3 / A2.5 (assembly workers, `assembly_chunks`) and `choose`'s result is independent of `jobs` by isolation, but it is a change the coordinator should know about.
3. The T8 failure on the old code is a real revocation (3 verify calls, `revoking r01-flagflow-001`), so finding 5 of A2.1 is confirmed and the escalation clause "T8 not red on the old code" does not apply.

## Verdict

PASS: 64 passed, 0 failed, 0 pending, no new failures (first report in this folder).

## Addendum: check (iii-a), parallel = serial, spinnet-start 2x3 (requested by the coordinator, A2.10 tester duty)

Definition: plan A1.4 (iii-a).  Same code path as `scripts/hc_selftest.py::cmd_parallel` (same `seed_program`, `_x1_index`,
`_OnCore`, the same pass criteria), restricted to `spinnet-start`, lattice 2x3.  I did not call `cmd_parallel` itself,
because it would run all four tasks and overwrite `results/hc/selftest/parallel.json`; the driver is
`/tmp/claude-1000/s/777463290331/scratchpad/iii_a.py` (scratchpad, not in the repo).
Command: `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 taskset -c 0-3 python iii_a.py`; serial run
`evaluate_program(seed 000-h3-start.py, "spinnet-start", "full", jobs=1, cores=[3], only_lattices=[3], use_cache=False, with_p0=False)`
in the process pinned to core 3; parallel run the same with `jobs=3, cores=[0,1,2]`.  Run on the working tree on top of 0ec27650,
i.e. with the per-job-isolation and A2 changes.  Raw numbers: `results/hc/tester_a2_iii_a_spinnet_start.json`.

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| verdicts and reasons per case | equal | 6 cases, all equal; both runs `valid` true, reason `ok` | exact | PASS |
| same X1 units | same set | 36 units in each run, identical keys | exact | PASS |
| largest error, difference serial vs parallel | 0 | 0.0 (max error itself 9.7705e-13 in both runs, below 1e-10) | 1e-15 | PASS |
| global phases, difference (36 values) | 0 | 0.0 | 1e-12 | PASS |
| wall time (information) | n/a | serial 32.3 s, 3 workers 24.9 s | n/a | n/a |

Result: (iii-a) PASS for spinnet-start 2x3.  Real programs, not test stubs: the seed segment program.  No archive write
(`compress_h/archive/*/loop.json` md5 unchanged); no source edited.  Limit of the check: the seed program only, not an
adopted chain (the plan's check is defined on the seed); the equality of 0.0 reflects deterministic builds and X1, as expected under per-job isolation.

Updated verdict: PASS (64 passed in tests_hc; (iii-a) PASS).

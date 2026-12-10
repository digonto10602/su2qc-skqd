# Tester report 001: HC build-worker orphan fix (PR_SET_PDEATHSIG)

- Date: 2026-12-10
- Git commit: 560ab490 (+ uncommitted change in `src/hc_evaluate.py`, new `tests_hc/test_hc_worker_orphan.py`)
- Prompt in force: `notes/PLAN-HC-vqe-compression.md`, Amendment A2
- Related: `reports/fixes/001-hc-round5-startup.md` (fixer report), `reports/tests/001-hc-a2-build-limits.md`
- Mode: step.  Raw numbers: `results/hc/tester-001-worker-orphan.json`
- Note on numbering: `next-num` returned 001 although `reports/tests/001-hc-a2-build-limits.md` exists (it apparently counts from another root); not renamed.

## Commands (python = `~/miniforge3/envs/coding/bin/python`; system python has no pytest)
All under `OMP_NUM_THREADS=1 systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 -- taskset -c 0-5`:
1. `git diff -- src/hc_evaluate.py tests_hc/`; `grep -nE "threading|ThreadPool|concurrent.futures|Thread" src/hc_*.py scripts/hc_*.py`
2. red: scratch copy `scratchpad/red1` (src/ copy with `hc_evaluate.py` = `git show HEAD:...`, scripts/ symlinked, new test copied): `pytest -q tests_hc/test_hc_worker_orphan.py`
3. green: same test in the repo
4. `pytest -q tests_hc --ignore=tests_hc/test_hc_worker_death.py --durations=8`
5. `~/.claude/bin/acceptance-check`

## Results

| check | expected | got | tolerance | verdict |
|---|---|---|---|---|
| diff touches only `_start_worker` + 3 new helpers | no limit constants / tolerances / existing assertions changed | +30/-1 in hc_evaluate.py; no BUILD_*/TOL_* line in diff; no existing test file modified (only new test untracked) | exact | PASS |
| builds started from non-main thread | none | no `threading`/`Thread`/`ThreadPool` in `src/hc_*.py`, `scripts/hc_*.py`; the only `concurrent.futures` uses are `ProcessPoolExecutor` for X1 (processes, not threads; they do not call `run_builds`) and `Future` in `_Sync`; `run_builds` called at hc_evaluate.py lines 1417, 1718, 1910, all main thread (`while_waiting=prep` runs in the same thread) | - | PASS |
| new test red without fix | 2 failures | 2 failed (`worker ... outlived its parent`, SIGKILL and SIGTERM, 20.5 s) | - | PASS |
| new test green with fix | 2 pass | 2 passed, 0.44 s | - | PASS |
| `tests_hc` minus worker_death | all pass | 60 passed, 0 failed, 294 s | - | PASS |
| `acceptance-check` | n/a | `FAIL: tests/acceptance/ does not exist` (this study has no acceptance dir; fails identically with no relation to the change) | - | N/A, see concerns |

Red run first failed for an unrelated reason (missing `skqd` / `scripts` on the path of my scratch copy); fixed the scratch layout and re-ran, the failure quoted above is the real one (the stand-in worker was alive 10 s after the parent was killed).

## Concerns (non-blocking)
- PDEATHSIG is bound to the forking thread of the parent; verified no thread-based caller in hc code, but any future caller using threads would kill the worker when that thread exits.
- Pool workers (`ProcessPoolExecutor`, fork) never start builds, so are unaffected.
- `tests_hc/test_hc_worker_death.py` not run, by instruction; coordinator to run it (pins cores 12-13).
- The test uses a stand-in `sleep` worker, so it proves the process relation, not a real build; the real-build path is covered by the 60 existing passing tests (they all go through the new `pre()`).

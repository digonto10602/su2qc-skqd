# Tester report 005: group-cap control file, run-total stop and `uncap` in `scripts/h_queue.py` (prompts/001 part A), plus part B checksums

- Date: 2026-12-15
- Commit: `acd8ee94` (HEAD). The change under test is uncommitted: `scripts/h_queue.py` modified, `tests_h/run_tests.sh` modified (one file added to the list), `tests_h/test_h_queue_caps.py` new.
- Prompt in force: `prompts/001-h5-hc-v1-group-cap-ruling.md` (parts A and B). Mode: step. Related reports: `reports/tests/004-h5-hc-v1-path.md`.
- Numbering: `next-num` returned `005-h5-hc-v1-caps.md`, free; used.
- Raw files, scripts, logs: `results/h/tester/005-h5-hc-v1-caps/` (`README.json` has commit, parameters, machine; no random numbers are involved, so there is no seed).
- Settings: `taskset -c 5` (tests via `H_TEST_CORE=5`), `OMP_NUM_THREADS=1`, test run inside `systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=8G`. Before starting: `skqd-h5hc2.scope` and `skqd-h5hc3.scope` inactive, no `queue/caps.json`, no `STOP`, `ctl.json` = `{"workers": 2}`. I did not run the live queue, did not create the live `caps.json`, did not commit, and wrote nothing under `results/h/noisy_hc_v1` (checked at the end: no file there newer than my checksum file, apart from `tmp/`).

## Commands

1. `git diff HEAD -- scripts/h_queue.py src/h_chunk.py tests_h/run_tests.sh` and a grep of the diff for the six constants.
2. `H_TEST_CORE=5 bash tests_h/run_tests.sh` (log: `run_tests_B2.log`).
3. `python -I b3_plan_checks.py`: in-process `make_plan()` against `results/h/noisy/queue/plan.json`; loading `results/h/noisy_hc_v1/queue/plan.json` through `_plan_guard` under `H_CIRCUITS=hc_v1`.
4. `find results/h/noisy_hc_v1/chunks -name '*.npz' | sort | xargs sha256sum > results/h/tester/005-h5-hc-v1-caps/chunks_before.sha256` (then `sha256sum -c` at the end).
5. `python -I e2e_caps.py`: my own end-to-end checks of `run()`, `handle_cap`, `uncap` with a fake thread pool and fake tasks (chunk and export files written with chosen `timing_s.total`; no trajectory simulated), loading both `git show HEAD:scripts/h_queue.py` (old) and the working tree (new) in one process, both in sandboxes (`H_QUEUE_SANDBOX`).
6. Dry run of part C2 and C3 and of `write_summary` on a sandbox COPY of the live hc_v1 trees (`results/h/noisy_hc_v1`, `results/h/export_hc_v1`) with the part-A1 `caps.json` content, through the real command line (`h_queue.py uncap --group dupflux__4__HPD__3 --circuits hc_v1 --timing .../timing.json`) and `dry_summary_on_copy.py`.

## Results

| # | check | expected | got | tolerance | verdict |
|---|---|---|---|---|---|
| B1a | `git diff HEAD -- src/h_chunk.py` | empty | empty (0 lines) | exact | PASS |
| B1b | constants `CAP_CORE_H`, `N4_TOL`, `N5_SIGMA`, `N6_SIGMA`, `TARGET_CHUNK_S`, `LAST_GROUP` | no assignment line in the diff | none of the six assignments is in the diff. The diff touches them only where A2 requires: `cap_of` returns `CAP_CORE_H`, `handle_cap` flag text, the capping test in `run`. `make_plan` (lines 247-328) lies between two hunks, untouched. | exact | PASS |
| B1c | no existing test file changed except the one added list entry | only `run_tests.sh` | `git diff HEAD` of `tests_h/`: one line in `run_tests.sh` (`test_h_queue_caps.py` appended); the new file is untracked; the 7 older test files are unmodified (not in `git status`). | exact | PASS |
| B1d | only `scripts/h_queue.py` changed in production code | yes | yes. `scripts/h_report.py` also shows as modified in `git status`, but its mtime is 2026-12-08 00:28, before this step (h_queue.py 2026-12-15 18:34); it is an earlier uncommitted change, not part of this diff. | none | PASS (note) |
| B2 | `H_TEST_CORE=5 bash tests_h/run_tests.sh` | all pass | **94 passed in 60.3 s**. Collected per file (collect-only): ansatz 24, circuits 8, noisy 11, chunk 3, spsa 6, report 3, hc_v1 8 = 63 old, plus 31 in `test_h_queue_caps.py`. | none | PASS |
| B3a | in-process `h_queue.make_plan()` (h3) vs `results/h/noisy/queue/plan.json` | equal apart from `utc` | equal; 20 groups, 80 cells | exact | PASS |
| B3b | `results/h/noisy_hc_v1/queue/plan.json` through `_plan_guard` (hc_v1) | passes | passes; `(circuits, n6_mode) = (hc_v1, inherit)`, 22 groups, 88 cells; `dupflux__4__HPD__3` is a plan group (so the A1 key validates); last group `dupflux__4__HD__3` | exact | PASS |
| B3c | no `caps.json`: `load_caps` is `None`, `cap_of` | 6.0 for all 22 groups | `True`, all 6.0; `CAPS` path `results/h/noisy_hc_v1/queue/caps.json` | exact | PASS |
| B4 | checksum file of the chunk files | 148 `*.npz` | `results/h/tester/005-h5-hc-v1-caps/chunks_before.sha256`, 148 lines, paths relative to the study dir (`sha256sum -c` from there). `sha256sum -c` re-run at the end of my work: 148 OK, 0 not OK. I added `chunks_before_json.sha256` (148 sidecar `*.json`, 148 OK) as an extra; the prompt did not ask for it. | exact | PASS |

### My own checks (not in the prompt's part B; each uses fake tasks, numbers from `e2e_caps_results.json`, 32 checks, 0 failed)

| # | check | expected | got | verdict |
|---|---|---|---|---|
| A1-A10 | no `caps.json`: HEAD code and new code run the same hc_v1 scenario (non-last group 6.076 core-h after one chunk, so it is capped) | identical behaviour | same exit code; same BLOCKED reason `desktop group exceeded 6 core-hours` and `rule`; same tasks started in the same order (4); `state.json` identical after dropping `utc` and the wall-clock `capped_at_core_h`; `h5_summary.json` identical after normalising sandbox paths and `utc`/`provenance` (incl. `core_hours_used`, `status`, `rows`, `events`, old per-group fields). The only differences are the additions the prompt asks for: BLOCKED detail gains `cap_core_h` 6.0 and `cap_source` "default"; summary gains `caps` (None), `core_hours_used_this_tree`, `n6_inherited_core_hours`, and per group `cap_core_h`/`cap_source`. | PASS |
| B1-B3 | same scenario with override 12.5 for the group | no stop, group completes | no BLOCKED, no `capped`, all chunks done, no `cap`/`BLOCKED` events; summary shows 12.5 and the authority for that group only, 6.0/default for the others | PASS |
| C1-C4 | the real story: block under 6, write caps, `uncap`, rerun | one `uncap` event, nothing after it | `uncap` rc 0, `BLOCKED.json` renamed (1 resolved file), rerun finishes all chunks, events `[BLOCKED, uncap]`, no flags left on the group | PASS |
| D1-D7 | run total with chunks in flight (1 and 2 workers) | no new task after the crossing, running ones finish, then BLOCKED with R6 text | 1.8 core-h stop: one chunk started (1 worker) / two (2 workers), none after the crossing; both in-flight chunk files complete; BLOCKED `used_core_h` = 1.8342 and 2.6675, equal to my recount (finished + in-flight + exports) to 1e-9; rule text names the coordinator and the owner, not the planner | PASS |
| E1-E3 | run total exceeded at start; run total together with a group stop | no task started; group block text kept | E1/E2: no task started, BLOCKED = run total. E3: BLOCKED.json is the group stop and the state has exactly one BLOCKED event | PASS |
| F1-F2 | invalid `caps.json` (empty authority) during `run` | raises, nothing started | `ValueError`, no task started | PASS |
| G1-G2 | hc_v1, last group capped | new: BLOCKED, no Perlmutter label; HEAD: the label | HEAD code calls `merge_cell(final_reason="PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER")` (the bug of R4); new code: no merge call, `BLOCKED.json` written | PASS |
| G3 | h3 branch, HEAD vs new, last group and a non-last group through `handle_cap` | identical | identical return values, `merge_cell` calls (`PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER`), cell flag text (`cap 6.0, coordinator rule ...`), `cap` event, BLOCKED reason/rule; only the extra detail keys differ | PASS |
| P1 | dry run of C2/C3 on a copy of the live hc_v1 tree with the A1 `caps.json` | uncap works on the real state | `status` reads 148/254 chunks, 50/88 cells merged. `uncap` of `dupflux__4__HD__3` (no override) rc 2, of `nope` rc 2, `state.json` byte-identical (`cmp`). `uncap --group dupflux__4__HPD__3` rc 0: used 6.026075564622879 core-h (equals `BLOCKED.json`), new stop 12.5, event `uncap` appended, groups entry becomes `{}`, nothing else in `state.json` changed, `BLOCKED.json` renamed to `BLOCKED.resolved-20261215T234240Z.json` | PASS |
| P2 | `write_summary` on that copy | `core_hours_used` unchanged, new keys | `core_hours_used` 9.231419667402903 = the live summary's value; `core_hours_used_this_tree` 8.462969484395451; `n6_inherited_core_hours` 0.7684501830074523 (sum 9.2314: matches the prompt's 8.463 + 0.768); group `dupflux__4__HPD__3` cap 12.5, every other 6.0; status INCOMPLETE 49/88 as in the live file; every old key still present | PASS |

## The executor's three flagged choices

1. **Run-total BLOCKED.json written even when all work finished.** Judged consistent with the prompt. A3 says "at or above `run_total_core_h`: no new task is started, tasks in flight finish, then `blocked(...)`" and puts no condition on pending work. It also agrees with pass criteria 5 and 6 (a final total above 22 fails criterion 5 whether or not a file is written). The check runs at the top of every loop pass, so the total after the last task is also tested (executor's `test_run_total_with_nothing_pending`, passed; my D-series). Consequence for the coordinator: a queue that ends exactly at the stop leaves `BLOCKED.json` next to a complete summary; read `h5_summary.json` `status` before reacting.
2. **Run-total block does not overwrite an earlier BLOCKED.json from the same run** (group stop, double worker kill, N6 FAIL). Judged acceptable and better than the literal reading: the group stop has a different destination (planner) and the later write would erase the first reason. My E3 confirms one BLOCKED event and the group reason in the file. Cost: in that case the run-total crossing exists only as a log line, not in `state.json` or the summary. Minor.
3. **`uncap` is not refused on a group that is not capped.** A4 lists exactly two refusal conditions (no override, or override not above used core-hours); this choice follows the text. Observed on the copy: a second `uncap` of the same group succeeds (rc 0) and appends a second `uncap` event. Pass criterion 3 asks for "exactly one `uncap` event", so the runner must run C3 once and check the exit code and `BLOCKED.resolved-*.json`; repeating it would break the criterion without any error message. Suggestion only, not a failure.

## Other notes (none blocking)

- A bad `caps.json` raises inside the running loop (my F1), as the prompt demands ("a bad file raises"). If the coordinator ever edits `caps.json` during a run and makes an error, the queue dies with a traceback while spawned workers still hold their chunks; the chunk files are written by the workers and the next start recovers from the files on disk. Edit the file atomically (write a temp file, then `mv`).
- `H_QUEUE_SANDBOX` needs `H_CIRCUITS=hc_v1` in the environment too (the module configures itself at import before the arguments are read). This is the existing behaviour at HEAD, not new; the real command of part C does not use the sandbox.
- `cap_core_h` entries in `plan.json` stay at 6.0 for the ruling's group (R5: plan not rewritten); the summary reports the effective value from `caps.json`.
- Part C reminder: `sha256sum -c results/h/tester/005-h5-hc-v1-caps/chunks_before.sha256` must be run from the study directory (paths are relative).

## Verdict

PASS. B1 to B4 all hold; 94/94 unit tests pass (63 old + 31 new); my 32 independent checks pass; with no `caps.json` the new code reproduces the old code's state, BLOCKED and summary content except for the added keys the prompt asks for. Nothing under `results/h/noisy_hc_v1` was modified; the 148 chunk checksums verify.

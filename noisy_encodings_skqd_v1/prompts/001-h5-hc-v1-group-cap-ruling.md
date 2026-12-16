# 001 — H5 rerun on hc_v1: ruling on the 6 core-hour group stop, and how to resume (2026-12-15)

executor: executor (Opus, high) for part A; `tester` for part B; runner (Sonnet, low) for part C
time budget: A 90 min, B 45 min, C 5 to 7.5 h of wall time on 2 workers (unattended)   machine: desktop (omnicommander)
git commit when written: `acd8ee94` (working tree dirty; nothing committed by the planner)
plans in force: `notes/PLAN-H-vqe.md` (sections 4 to 6), `notes/PLAN-HC-vqe-compression.md` section 6
planner probe (read-only on the run's files, 0.07 s on core 0): `results/h/probe/p4_h5hc_cap.py` -> `results/h/probe/p4_h5hc_cap.json`.
Every number below is read from that JSON, from `results/h/noisy_hc_v1/`, from `results/hc/frozen/timing.json`,
or from the systemd journal line quoted in it. Figures marked "projection" or "scenario" are not results.

Words used here. *Group* = one (encoding, lattice, variant, L) row of the timing table (PLAN-H calls it a "cell" in
its escalation list). *Cell* = group x sector x device, one output file. *Chunk* = a block of faulty trajectories
(simulated noisy circuit runs) of one cell. *N4* = the plan's check on the statistical error of the post-selected
energy $E_{\mathrm{PS}}$: standard error at most 0.2 at 2x4, otherwise the number of trajectories $N_f$ is doubled
once and the cell is flagged. *Core-hour* = one hour of one worker's wall time (the chunk's `timing_s.total`).

## Failure (from `results/h/noisy_hc_v1/BLOCKED.json`, `queue/state.json`, `logs/h5_run.log`)

- rule: PLAN-H section 6, "a desktop cell exceeds 6 core-hours -> stop, return to the planner"
  (`scripts/h_queue.py`: `CAP_CORE_H = 6.0`, `handle_cap`, `blocked`).
- group `dupflux__4__HPD__3` (duplicated flux, 2x4, HPD, L=3): 6.026 core-h (6.009 in chunks, 0.017 in exports).
- queue stopped 2026-12-15T23:18:40Z; summary INCOMPLETE, 49 of 88 cells ok, 148 chunk files on disk.

## Diagnosis

**The stop was not caused by a slowdown.** The group's finished chunks used 6.009 core-h against 6.194 core-h
predicted for the same chunks at the `timing.json` rates: ratio 0.970. The "1.3x slower" in the escalation message
comes from single chunks; a chunk of this group holds 14 to 50 trajectories whose times range from under 0.01 s
to 98.7 s, so one slow trajectory moves a chunk by a third.

| cell (2x4, HPD, L=3) | trajectories done | s per trajectory, measured | timing table (trajectories timed) | ratio |
|---|---|---|---|---|
| H2-2, B=0 | 280 of 400 | 14.66 ± 0.74 | 21.25 (2) | 0.690 |
| Helios-1, B=0 | 380 of 400 | 13.46 ± 0.53 | 14.47 (2) | 0.930 |
| H2-2, B=1 | 733 of 800 | 7.67 ± 0.28 | 8.12 (3) | 0.945 |
| Helios-1, B=1 | 800 of 800 | 8.28 ± 0.26 | 5.65 (3) | 1.465 |

**The cause is the plan's own N4 rule, which the 6 core-hour figure never counted.** `timing.json` predicted
5.511 ± 1.791 core-h for this group at the base $N_f$ = 400, listed it under `cells_near_limit`, and states under
`not_included`: "N4 doubling of N_f (would double the cost of a flagged cell)". Both B=1 cells missed N4 at 400
trajectories (standard error 0.260 and 0.269 against 0.2) and were doubled, as the plan orders. Split of the
6.009 core-h: 4.412 in base chunks, 1.596 in doubling chunks; the base chunks not yet run are 0.803 core-h at
timing rates. So the base allotment alone would have stayed under 6. The stop rule was mine (PLAN-H) and it
measured the wrong thing: it was meant to catch a wrong timing prediction, and it fired on a correct prediction
plus a mandated extension.

**What is still to come in this group.** Both B=0 cells will also be doubled: standard error 0.2935 with 380 of
400 trajectories (Helios-1) and 0.345 with 280 (H2-2; projection to 400 by $1/\sqrt{n}$: 0.289), against 0.2.
The same happened on the uncompressed circuits (`results/h/noisy/h5_summary.json`: all four cells of this group
doubled). Remaining work of the group: 12 planned chunks plus 2 x 400 doubling trajectories.

**Side finding 1, memory.** The journal line of the run's scope reads "skqd-h5hc2.scope: Consumed 7h 40min 9.246s
CPU time over 3h 52min 9.153s wall clock time, 8G memory peak, 7G memory swap peak". The scope sat on its 8 GiB
ceiling and pushed 7 GiB to swap. Consequences: (i) the per-chunk `peak_rss_MiB` of this group (up to 8081 MiB,
17 chunks above 6 GiB) is clipped by the scope limit and is a lower bound on what a chunk needs; (ii) PLAN-H's
second stop, "a job exceeds its memory cap twice", cannot fire while swap is allowed; (iii) swap cost almost no
time: 27609 s of CPU in 2 x 13929 s of worker wall time, a ratio of 0.991. The timing table's memory figure for
this group (3330 MiB, from 2 to 3 trajectories per cell) was too low by a factor of at least 2.4.

**Side finding 2, accounting.** `h5_summary.json` says `core_hours_used` 9.23. This run spent 8.463 core-h
(8.121 chunks + 0.342 exports); the other 0.768 is the N6 cross-check of the earlier run on the uncompressed
circuits, which `write_summary` adds in `--n6 inherit` mode although this run did not spend it.

## Ruling

R1. **Option (a): continue on the desktop.** Option (b), Perlmutter, is rejected: `scripts/h_perlmutter.py`
packages uncompressed (h3) exports only, a canary and the owner's enabling would be needed, and the amount at
stake is about 4 to 6.5 core-h.

R2. **The group stop becomes a per-group number in a control file; the default stays 6 core-h.** For
`dupflux__4__HPD__3` the stop is **12.5 core-h** = 6.009 used + 1.3 x 4.994 (the 12 planned chunks plus both B=0
doublings at timing rates; scenario `coordinator_factor_1.3`). The factor 1.3 is the coordinator's pessimistic
figure and equals one standard error of the timing prediction (1.791 / 5.511). Expected group total at the
measured cell rates: 9.84 core-h (projection; remaining 3.83 ± 0.12, the ± is rough because trajectory times
are heavy-tailed). A hit at 12.5 means the remaining chunks ran more than 1.3x over the timing rates, against
0.97 so far: a real anomaly, stop and return to the planner.

R3. **No other group gets a higher stop.** The largest remaining base prediction is 1.63 core-h; doubled and at
1.3x that is 4.2, below 6.

R4. **The stop of the last group (`dupflux__4__HD__3`) stays at 6 core-h**, but under `--circuits hc_v1` a hit
must block like any other group. Today it would label the cells `PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER` while the
Perlmutter hook is off for hc_v1, which would be a false statement in a result file. The group is predicted at
0.64 core-h (1.66 doubled and at 1.3x), so the stop should not fire. The h3 behaviour is unchanged.

R5. **N4 is unchanged.** The two B=0 cells get their doubling like the B=1 cells. No tolerance, seed rule,
$N_f$, chunk partition or circuit changes. `src/h_chunk.py` is not edited. `queue/plan.json` is not rewritten.

R6. **A run-total stop of 22 core-h** (chunks + exports of the hc_v1 tree; the inherited N6 is not counted) is
added. 22 is the figure of the H5 row of PLAN-H section 6 ("about 22 core-hours"), which I take as the
authorised envelope of one H5 pass; this reading is an assumption the owner may correct. A hit stops the queue
and goes to the coordinator and the owner, not to the planner.

R7. **Memory.** Swap stays allowed for this run (ledger row of this session: "10 GiB + swap", owner rule of
2026-12-10); `MemoryMax` stays at 8G as launched, never above 10G. Workers stay at 2 while `dupflux__4__HPD__3`
has chunks to run. Afterwards the coordinator may set `ctl.json` to 3 workers if every chunk peak logged for the
group being run is below 2500 MiB, and goes back to 2 at the first chunk above it. The existing stop "a worker is
killed twice" stays. In every report, `peak_rss_MiB` of this run is to be called "resident peak under an 8 GiB
scope limit with swap, a lower bound".

## Part A — executor: change `scripts/h_queue.py` only (plus one new test file and one line in `tests_h/run_tests.sh`)

Orient with graphify first (`graphify query "<question>"`, `graphify explain "<symbol>"`, `graphify affected
"<symbol>"` at the repository root) before grepping or reading many files; run `graphify update .` after the
change. The graph is navigation, never evidence. Use cores 0-6 only, one thread per process.

A1. Control file `results/h/noisy_hc_v1/queue/caps.json` (module path `CAPS = QDIR/caps.json`), read in every
loop pass like `ctl.json`. Absent file = today's behaviour exactly. Schema, validated on every read (a bad file
raises; nothing is silently ignored):

```json
{"authority": "noisy_encodings_skqd_v1/prompts/001-h5-hc-v1-group-cap-ruling.md",
 "group_cap_core_h": {"dupflux__4__HPD__3": 12.5},
 "run_total_core_h": 22.0}
```

Rules: `authority` a non-empty string; every key of `group_cap_core_h` must be a group key of `plan.json`
(unknown key -> `ValueError`); every number finite and positive; both number fields optional. The numbers live
in this file, not in the source.

A2. `cap_of(plan_group_key)` = the override if present, else `CAP_CORE_H`. Use it in the capping test of `run`
(`used + run_s >= cap`), in the log line, and in `handle_cap`. `blocked(...)` detail gains `cap_core_h` and
`cap_source` (`"default"` or the `authority` string). `CAP_CORE_H` itself stays 6.0.

A3. Run-total stop: in each loop pass, total = sum over groups of `group_used_s` + the running seconds of all
tasks in flight. At or above `run_total_core_h`: no new task is started, tasks in flight finish, then
`blocked("run total core-hours reached", {"used_core_h": ..., "run_total_core_h": ..., "authority": ...})`.

A4. New subcommand `uncap --group <key>`. It refuses (non-zero exit, state untouched) unless `caps.json` holds an
override for `<key>` that is larger than the group's `group_used_s / 3600`. Otherwise it removes `capped`,
`capped_at_core_h` and `cap_handled` from `state["groups"][<key>]`, appends the event
`{"utc", "event": "uncap", "group", "used_core_h", "new_cap_core_h", "authority"}`, writes `state.json`, and, if
`BLOCKED.json` exists and its `detail.group` equals `<key>`, renames it to `BLOCKED.resolved-<UTC stamp>.json`
in the same folder (kept, never deleted).

A5. Ruling R4: in `handle_cap`, the branch that flags cells as moved to Perlmutter runs only when
`CIRCUITS == "h3"`; for any other circuit source a capped last group goes to `blocked(...)`.

A6. `write_summary`: per group add `cap_core_h` and `cap_source`; add a top-level `caps` (the file's content or
`null`). In `--n6 inherit` mode add `core_hours_used_this_tree` (sum over groups only) and
`n6_inherited_core_hours`. Do **not** change the meaning of the existing `core_hours_used` key: `h_compare.py`,
`h_report.py`, `h_provenance.py` and `h_import_perlmutter.py` read the summary (check with `graphify affected`).

A7. New `tests_h/test_h_queue_caps.py` (sandbox through `H_QUEUE_SANDBOX`, small synthetic plan and chunk
records, no trajectory simulated), added to `tests_h/run_tests.sh`. It must show:
  1. no `caps.json`: `cap_of` is 6.0 for every group, and `make_plan()` for h3 equals the stored
     `results/h/noisy/queue/plan.json` apart from its `utc` field;
  2. an override applies to the named group only;
  3. unknown group key, non-positive or non-finite number, empty `authority`: each raises;
  4. `uncap` refuses with no override and with an override at or below the used core-hours; with a valid one it
     clears exactly the three keys, logs the event and renames `BLOCKED.json`;
  5. the run-total stop blocks with the reason of A3;
  6. hc_v1: a capped last group blocks and no cell gets `PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER`; h3: the old
     branch is still taken;
  7. summary: the new keys exist; `core_hours_used` equals the old formula.

A8. Run `H_TEST_CORE=6 bash tests_h/run_tests.sh` (63 existing tests + the new ones, all pass), then
`graphify update .`. Do not run the queue. Do not create `caps.json` in the real tree (part C does).

## Part B — tester (independent, mode `step`)

B1. `git diff -- src/h_chunk.py` is empty; in the diff of `scripts/h_queue.py` the constants `CAP_CORE_H`,
`N4_TOL`, `N5_SIGMA`, `N6_SIGMA`, `TARGET_CHUNK_S`, `LAST_GROUP` are untouched; no existing test file changed
except the one added line in `run_tests.sh`.
B2. `H_TEST_CORE=5 bash tests_h/run_tests.sh`: all pass.
B3. In-process `h_queue.make_plan()` equals the stored `results/h/noisy/queue/plan.json` (h3), and loading
`results/h/noisy_hc_v1/queue/plan.json` passes `_plan_guard` under `--circuits hc_v1`.
B4. Write `results/h/tester/005-h5-hc-v1-caps/chunks_before.sha256`: sha256 of every `*.npz` under
`results/h/noisy_hc_v1/chunks/` (148 files expected). Part C compares against it.
B5. Report: path from `~/.claude/bin/next-num noisy_encodings_skqd_v1/reports/tests h5 hc v1 caps` (the helper
has returned a taken number in this folder before: if the file exists, use the next free number; 005 expected).
FAIL on any of B1-B3 -> back to the executor; the queue is not started.

## Part C — runner: resume (only after the tester's PASS)

Run from `~/Projects/su2qc-skqd/noisy_encodings_skqd_v1`, with `PY=/home/digimonk/miniforge3/envs/coding/bin/python`.

C1. Nothing of this queue is running: `systemctl --user is-active skqd-h5hc2.scope skqd-h5hc3.scope` prints
`inactive` twice; `results/h/noisy_hc_v1/queue/STOP` does not exist; `queue/ctl.json` reads `{"workers": 2}`.
C2. Create `results/h/noisy_hc_v1/queue/caps.json` with exactly the content of A1.
C3. `$PY scripts/h_queue.py uncap --group dupflux__4__HPD__3 --circuits hc_v1 --timing "$PWD/results/hc/frozen/timing.json"`
    Expected: exit 0, an `uncap` event in `queue/state.json`, `BLOCKED.json` gone, one `BLOCKED.resolved-*.json`.
C4. Launch (same properties as the scope `skqd-h5hc2`; if the coordinator's earlier launch line used another
`MemorySwapMax`, keep that value; `MemoryMax` stays 8G):

```
systemd-run --user --scope -q --unit=skqd-h5hc3 -p MemoryMax=8G -p MemorySwapMax=20G -p OOMPolicy=continue \
  taskset -c 0-6 $PY -u scripts/h_queue.py run --circuits hc_v1 \
  --timing "$PWD/results/hc/frozen/timing.json" --workers 5 --no-perlmutter-hook \
  >> results/h/noisy_hc_v1/logs/h5_run.log 2>&1
```

`--workers 5` is only the pool size; `ctl.json` holds the number in flight at 2 (ruling R7). Message the
su2qc-encoding session at start and end, as for round 5.
C5. Check no more often than every 30 minutes: `$PY scripts/h_queue.py status --circuits hc_v1 --timing "$PWD/results/hc/frozen/timing.json"`.
C6. When the scope has ended: `journalctl --user -u skqd-h5hc3.scope --no-pager | tail -n 3 >> results/h/noisy_hc_v1/logs/scope_journal.txt`
(CPU time, wall time, memory peak, swap peak), then
`sha256sum -c results/h/tester/005-h5-hc-v1-caps/chunks_before.sha256` (148 files OK).

## Predicted remaining cost (scenarios from the probe JSON; none of them is a result)

| scenario | this group | other 9 groups | queue remaining | run total |
|---|---|---|---|---|
| measured rates of this group's cells, timing rates elsewhere, no further doubling elsewhere | 3.83 | 5.93 | 9.76 | 18.22 |
| timing rates everywhere, both B=0 cells doubled | 4.99 | 5.93 | 10.92 | 19.39 |
| the same, and `dupflux 2x4 HPD L=2` and `HD L=3` doubled as they were on the uncompressed circuits | 4.99 | 7.79 | 12.79 | 21.25 |
| the coordinator's factor 1.3 on the second row | 6.49 | 7.71 | 14.20 | 22.66 |
| factor 1.3 on the third row | 6.49 | 10.13 | 16.62 | 25.08 |
| factor 1.3 and every remaining cell doubled (upper bound) | 6.49 | 15.51 | 22.01 | 30.47 |

All figures in core-hours, from `cost_table_core_h` of the probe JSON; run total = 8.463 spent + queue remaining. The measured factor of this group is 0.97,
not 1.3; the one chunk run so far of another 2x4 group (`spinnet 2x4 HPD L=2`) ran at 0.50 of its prediction.
Wall time on 2 workers: half the "queue remaining" column, 4.9 to 7.1 h for the first four rows.

## Pass criteria (all script-checkable)

1. Tester report verdict PASS (B1-B3).
2. `results/h/noisy_hc_v1/h5_summary.json`: `"status": "PASS"`, `cells_ok` 88 of 88, `N6.status` PASS (inherited).
3. `queue/state.json`: exactly one `uncap` event; no `BLOCKED`, `cap`, `worker_killed` or `task_error` event after it.
4. `h5_summary.json` `groups["dupflux__4__HPD__3"]`: `used_core_h` below 12.5, `cap_core_h` 12.5, `cap_source` =
   this prompt's path; every other group: `cap_core_h` 6.0 and `used_core_h` below 6.0.
5. `core_hours_used_this_tree` at most 22.0 (or the owner's raised figure, with the owner named in `authority`).
6. The 148 earlier chunk files are unchanged (C6). No `BLOCKED.json` in `results/h/noisy_hc_v1/`.
7. `git diff -- src/h_chunk.py` empty.

An N4 `FLAGGED` cell is a result, not a failure (plan section 4). An N5 or N7 `FAIL` is a failure: escalate.

## Outputs

- `scripts/h_queue.py` (changed), `tests_h/test_h_queue_caps.py` (new), `tests_h/run_tests.sh` (one file added).
- `results/h/noisy_hc_v1/queue/caps.json`, `BLOCKED.resolved-<stamp>.json`, the remaining cell files,
  `h5_summary.json`, `logs/scope_journal.txt`; tester report and `results/h/tester/005-h5-hc-v1-caps/`.
- One entry per part in `notes/HC-ROUND-LOG.md`, numbers copied by script from the JSON files (group totals,
  run total, the scope's journal line), never typed.
- Commit by the coordinator after part B and after part C. No push without the owner.

## Escalation

- Group stop at 12.5 core-h, any other group at 6 core-h, a worker killed twice, N5 or N7 FAIL, a changed chunk
  file in C6, or a tester FAIL that the executor cannot clear in one attempt: stop, leave `BLOCKED.json` in
  place, return to the planner. Do not raise a number in `caps.json` yourself.
- Run total at 22 core-h: stop; the coordinator asks the owner (see below). After a written owner answer the
  coordinator, and only the coordinator, edits `run_total_core_h` and sets `authority` to
  `"owner <date>, prompts/001"`, then relaunches with the line of C4 (no `uncap` needed for this stop; rename
  `BLOCKED.json` by hand to `BLOCKED.resolved-<stamp>.json`).
- A run past 2026-12-16 13:30 local overruns the ledger's "about 1-2 days" for cores 0-6: the coordinator
  updates the ledger row and tells the other sessions before that time.

## For the owner (through the coordinator)

1. **Nothing has to be approved to resume.** The expected run total is 18.2 to 21.3 core-h, inside the 22 of the
   H5 row. It is above the 14.9 ± 1.9 core-h that the timing pass forecast, because that forecast excluded the
   N4 doublings (it says so) and all four cells of this one group need them (two done, two expected).
2. **Approval is needed for anything above 22 core-h.** If the rest runs 1.3x over the timing rates the total is
   about 22.7; with the two likely doublings of other groups on top, 25.1. Recommended: approve 26 core-h now, so that a stop
   two core-hours before the end does not cost a day. The upper bound of the table is 30.5.
3. To confirm: my reading that "about 22 core-hours" (PLAN-H, H5 row) is the envelope of this rerun.

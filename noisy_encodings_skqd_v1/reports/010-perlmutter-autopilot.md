# 010 -- Workstream G: skqd-auto, automatic submission and return of the Perlmutter CPU runs

- Date: 2026-11-30 (US Eastern; 2026-12-01 UTC).  Git commit (repo root): `b055fbdb`.  Nothing in this report is
  committed; every file below is new and untracked.
- Plan in force: `notes/PLAN.md`, extended by the owner request of 2026-12-01 ("automate this job submitting and
  extracting the results for analysis process", via the coordinator) and the owner's hard requirement of the same day
  ("i have cron and scrontab setup on perlmutter, make sure this keep those intact").
- Related: `005-perlmutter-cpu-path.md` (workstream C: runner, parts, `c_merge.py`), `008-dupflux-class-a-b.md`
  (workstream E: the dupflux 2x4 Perlmutter package).  Run sheets: `perlmutter/RUN_TWELVE_HELIOS.md`,
  `perlmutter/RUN_DUPFLUX_2X4.md`.  User guide: `perlmutter/auto/README.md`.
- Machine: desktop (i7-12700KF), cores 15-17 at `nice -n 10`.  No Perlmutter login, no commit, no push, no timer or
  scrontab installed.

## 1. What was asked

Replace the manual loop (ssh, `git pull`, chained `sbatch`, `squeue`, `tar`, `scp`, `c_merge.py` dry run then
`--apply`) by: (1) a Perlmutter autopilot run from the owner's scrontab, reading a request file from master, submitting
with `afterany`/`afternotok` chaining, following up on exit 2, stopping on exit 1 or a canary mismatch, enforcing
limits that live only on Perlmutter, and pushing finished results plus a status file to an orphan branch
`perlmutter-results`; (2) a desktop fetcher on a systemd user timer that runs `c_merge.py` dry, applies only when
clean, runs analysis hooks and notifies; (3) tests with a fake Slurm and a local bare git repo; (4) a request file
that adopts the running twelve chain and dupflux pair and holds the optional twelve parts disabled; (5) a README and
this report.  Added by the owner mid-task: the installer may touch only one delimited scrontab block, verified byte
for byte with automatic restore, with an uninstaller and dry-run modes, own names everywhere, and tests for all of it.

Terms.  *scrontab*: Slurm's cron, commands Slurm runs on a schedule on the login-node pool.  *Orphan branch*: a git
branch with no shared history with master.  *Worktree*: an extra checkout of a clone at another commit.  *Adopt*: take
over the bookkeeping of jobs submitted by hand without resubmitting them.  *Node-hour*: one hour of one whole CPU node
(regular CPU QOS charge factor 1, <https://docs.nersc.gov/jobs/policy/>).

## 2. What was built (all new files)

| file | side | role |
|---|---|---|
| `perlmutter/auto/g_autopilot.py` | Perlmutter | the driver (Python standard library only): one cycle = fetch own clone, read `requests.json` from master, observe jobs (`squeue`, `sacct` with `TZ=UTC`, `telemetry.json`), decide, submit, export, push `status.json` |
| `perlmutter/auto/g_autopilot.sh` | Perlmutter | what scrontab runs: unsets every `SLURM_*` variable (NERSC scrontab page: inherited `SLURM_MEM_PER_CPU` breaks batch jobs), then the driver |
| `perlmutter/auto/g_scron.py` | Perlmutter | adds / replaces / removes the one `# >>> skqd-auto >>>` ... `# <<< skqd-auto <<<` block; backup, byte-for-byte verify, automatic restore, `--dry-run` |
| `perlmutter/auto/install_autopilot.sh` | Perlmutter | owner's installer: copies the three driver files to `~/skqd-auto/`, creates the config once (never overwrites), installs the block; `--dry-run`, `--uninstall` |
| `perlmutter/auto/requests.json` | repo | the three requests of section 5 |
| `perlmutter/auto/README.md` | docs | owner steps on both machines, trust model, life cycle, what is still manual, what is not confirmed |
| `scripts/g_fetch.py` | desktop | fetch `perlmutter-results` (only `refs/remotes/origin/perlmutter-results` moves), copy tarballs out with `git cat-file`, sha256 check, `c_merge.py` dry run, `--apply` only if 0 rejected, 0 conflicts and every manifest chunk accounted for; hooks (`results/g/hooks.json`, empty); `notify-send` + `results/g/notify.log`; `results/g/HOLD` on anything else |
| `scripts/g_install_fetch_timer.sh` | desktop | owner's installer of `skqd-auto-fetch.{service,timer}` (every 30 min at :05/:35, `CPUAffinity=15-17`, `Nice=10`); `--dry-run`, `--uninstall` |
| `tests_g/test_g.py`, `tests_g/run_tests.sh`, `tests_g/fakeslurm/fakeslurm.py` | tests | 22 tests, fake `sbatch squeue sacct scancel scontrol scrontab`, local bare repo as GitHub, sandbox study for `c_merge` |
| `tests_g/fixtures/` (52 kB) | tests | two real production chunks and their telemetry, made for this test with the real runner (below), and the 5-shot bit-check chunk of report 008 (rejected by `c_merge` rule M6) |

Fixture chunks (made on the desktop with `perlmutter/run_chunks.py` / `e_run_chunks.py`, 1 worker, cores 15-17,
nice 10; part files `tests_g/fixtures/part_*_one_chunk.json`): `twelve_m7_2x4 / quantinuum_helios_1 / B1_ref103_k5`
chunk 119 (3 shots, block engine, wall 35.1 s) and `dupflux_classB_v2_2x4 / quantinuum_h2_2 / B1_ref230_k1` chunk 5
(80 shots, fast engine, wall 5.3 s), both exit 0.  `c_merge.py` dry run on them: `would_copy 2, rejected 0`; on the
5-shot chunk: `rejected 1` (`M6 (start, shots) = (764, 5) != A's plan (764, 764)`).

### How a cycle decides (per request)

1. Adopt requests register their job ids before anything is observed, so they count against the limits.
2. Each job that ended since the last cycle is classified once: `COMPLETED` exit 0 -> ok; `FAILED` exit 2,
   `TIMEOUT`, `PREEMPTED`, `NODE_FAIL`, `BOOT_FAIL`, `DEADLINE` -> chunks left; `CANCELLED` by someone else -> stop;
   anything else (exit 1, `OUT_OF_MEMORY`, ...) -> stop; a telemetry canary with `all_identical: false` -> stop.
3. A pending job whose reason is `DependencyNeverSatisfied` (an `afternotok` follow-up whose parent exited 0) is
   cancelled.
4. Chunks present = files `OUT/<cell>/<device>/<cid>/cNNN.npz` and `.json` for every chunk of every listed part
   (duplicates once).
5. Complete and nothing queued/running -> export: tarballs of exactly those files (no canary or other tag), each
   at most 90 MB, plus `manifest.json` and every job's telemetry, committed as new files under
   `requests/<id>/<seq>/` of `perlmutter-results`.
6. Nothing queued/running and incomplete -> first job (after `depends_on` is complete) or a follow-up, until
   `max_followups`; every new job gets `-d afterany:` on all tracked queued/running jobs and all of the user's jobs
   named `noisy-cpu` / `dupflux-cpu` (no two jobs on one output tree).  `presubmit` mode queues an `afternotok`
   follow-up while a job runs.
7. Every sbatch first passes: kill switch absent, walltime <= `MAX_WALLTIME`, sbatch sha256 in
   `ALLOWED_SBATCH_SHA256`, the sbatch runs the requested runner, part files exist at the pinned commit, queued + 1
   <= `MAX_QUEUED_JOBS`, node-hours (used in 24 h + still committed + new) <= `MAX_NODE_HOURS_24H`.  Otherwise the
   request is `deferred` with the reason in `status.json`.
8. `status.json` (per request: state, reason, job ids, exit codes, chunks done/planned, node-hours used, canary
   flags, latest rate ratio, follow-ups, exports; globally: limits, node-hours in 24 h, queued count, kill switch,
   errors, actions) is committed and pushed every cycle.

## 3. Test results

Command (from the repo root): `bash noisy_encodings_skqd_v1/tests_g/run_tests.sh` (runs under
`taskset -c 15-17 nice -n 10`; the autopilot side under `python3 -I -S`, i.e. no site-packages; the desktop side
under the `coding` env for `c_merge.py`).  Result: **22 of 22 pass, 25.4 s wall** (last run 2026-12-01 ~04:15 UTC).

| group | tests | what is checked |
|---|---|---|
| autopilot (13) | submit | `-A m4135 -q regular -t 06:00:00 -D <worktree at the pinned sha> -o $WORK/joblogs/...`, `--export=ALL,PARTS=...,OUT=...`, no `SLURM_*` variable reaches sbatch although the test sets `SLURM_MEM_PER_CPU` |
| | adopt | 4 adopted jobs, 0 sbatch; chain continues; dead `afternotok` follow-up cancelled; both requests exported, 0 sbatch |
| | afterany chain | serialized behind a hand-submitted `noisy-cpu` job; `depends_on` waits; later job `afterany:5001:<job>` |
| | exit 2 | main + 2 follow-ups, then `stopped_followups_exhausted`, no 4th sbatch |
| | exit 1 | presubmitted `afternotok:<job>` follow-up cancelled, `stopped_failure`, nothing more submitted |
| | canary | `[True, False, True]` -> `stopped_canary`, no follow-up |
| | node-hour cap | 6 h used + 6 h new > 10 -> deferred; allowed after raising to 12 |
| | sbatch sha | allowlist mismatch and an edited sbatch in a newer commit both refused |
| | max queued / kill switch | deferred with reason; STOP -> 0 sbatch, `kill_switch: true`; resumes after removing STOP |
| | completion | tarball holds exactly the 2 planned chunks (canary folder excluded), manifest + telemetry on `perlmutter-results`, master sha unchanged, one status commit per cycle |
| | split | `MAX_TAR_BYTES=3000` gives 2 tarballs of 1 chunk |
| | invalid / lock | short sha -> `invalid`, rc 1; held lock -> refused |
| real request file (1) | | `requests.json` validates; parts at `b055fbdb` give 3777 / 2380 / 1542 planned chunks; sbatch at `b055fbdb` = today's; optional disabled and dependent |
| scrontab (6) | | owner scrontab with `#SCRON` blocks, comments, blank lines, `VAR=`, `#DISABLED`, `@daily`, tabs survives install, re-install (identical bytes) and uninstall byte for byte; config kept on re-install; block moved by hand is replaced in place; `scrontab -l` failure -> 0 writes; dry run -> 0 writes, no backup, no config; unexpected rewrite -> backup restored and verified (or a loud "restore it by hand" if the restore is rewritten too); dangling `#SCRON`, unparseable line, missing final newline -> abort, 0 writes |
| desktop (2) | apply | dry run `would_copy 2`, apply `copied 2` into the sandbox's `results/d/samples` and `results/campaign/samples`; hook ran; notify line; desktop repo HEAD, branch and working tree unchanged; a second run does nothing |
| | rejected | dry run `rejected 1` -> not applied, nothing copied, `HOLD` written, next run skips (rc 2) |

Every desktop test also asserts that the real `results/d/samples` and `results/campaign/samples` paths of the fixture
chunks are untouched (existence and mtime before = after).

## 4. What this means

The by-hand steps between "jobs are queued" and "chunks are in the desktop's results tree" can run unattended, with
the same checks as by hand (`c_merge.py` unchanged, dry run first) and with allocation limits that a repo push cannot
raise.  Until the owner installs both sides, nothing changes: no job, no scrontab line, no timer exists.

## 5. Requests in `perlmutter/auto/requests.json`

All pinned to `b055fbdba545f04fa59949982020ae17958caa0f` (the commit the hand-submitted jobs run).

| id | mode | jobs / parts | OUT | planned chunks |
|---|---|---|---|---|
| `twelve_m7_2x4_helios_1` | adopt | 62324665 -> 62324666 -> 62324668 -> 62324669 (afterany); p01-p04 | `$SCRATCH/noisy_cpu_out` | 3777 |
| `dupflux_2x4` | adopt | 62335010, follow-up 62335011 (afternotok); the three p01 parts | `$SCRATCH/noisy_cpu_out_dupflux` | 2380 |
| `twelve_m7_2x4_helios_1_optional` | submit, **enabled false**, depends on the twelve request | optional_p01, optional_p02 | `$SCRATCH/noisy_cpu_out` | 1542 |

Both adopt requests allow 2 reactive follow-ups (6 h each) if their chains end with chunks left.

## 6. Problems, assumptions, open items

1. **Limits versus the adopted jobs.**  The six adopted jobs commit up to 36 node-hours of walltime, above the
   default `MAX_NODE_HOURS_24H=30`, so the autopilot will submit nothing (follow-ups included) until enough of them
   have ended.  This is intended caution; the owner may raise the value in `~/skqd-auto/config`.  Only jobs the
   autopilot tracks are counted, not other jobs of the account.
2. **NERSC/Slurm behaviour not confirmed** (README "Not confirmed"): whether reinstalling the scrontab file cancels
   and resubmits unchanged entries (NERSC says a *modified* entry is cancelled and resubmitted; the Slurm man page is
   silent on unchanged ones), what `scrontab -l` prints with no scrontab, and the `sacct` time zone (handled with
   `TZ=UTC`, untested there).  The cron QOS limits and the `SLURM_MEM_PER_CPU` advice are from
   <https://docs.nersc.gov/jobs/workflow/scrontab/> and <https://docs.nersc.gov/jobs/policy/>.
3. **Python on Perlmutter.**  Tested under Python 3.14 (and the 3.6 grammar parses); the installer records the
   `module load python` interpreter.  Untested on Perlmutter itself.
4. **Repository growth.**  Each export adds its tarballs to GitHub history on `perlmutter-results`; by the measured
   fixture sizes (about 3-6 kB per chunk file pair) the twelve and dupflux exports are of order 20-40 MB in all
   (estimate, not measured on real 163-764-shot chunks).  The status commit every 30 min adds about 48 small commits a
   day.  The autopilot's own clone fetches all branches, including `perlmutter-results`.
5. **Desktop fetch credentials.**  `origin` on the desktop is `https://github.com/...`; the systemd service needs a
   git credential helper if the repository is private (untested here: the tests use a local bare repo).
6. **What the autopilot does not do**: it does not cancel hand-submitted chain jobs on a stop (only reports them)
   unless `CANCEL_ADOPTED_ON_STOP=1`; it never removes worktrees; it re-exports nothing after the first export of a
   request (a new request id is needed for new parts).
7. `tests_g/__pycache__/` and `perlmutter/auto/__pycache__/` were created by test runs (a removal was not
   permitted in this session); they must not be committed (`perlmutter/.gitignore` covers the second only).
8. `graphify update .` (repo root, cores 15-17, nice 10) was stopped by its 300 s timeout (exit 143); the graph may
   not list the new files yet.  Re-run it without a timeout before handing the code to another agent.

## 7. Files for the coordinator to commit (explicit paths from the repo root)

```
noisy_encodings_skqd_v1/perlmutter/auto/README.md
noisy_encodings_skqd_v1/perlmutter/auto/g_autopilot.py
noisy_encodings_skqd_v1/perlmutter/auto/g_autopilot.sh
noisy_encodings_skqd_v1/perlmutter/auto/g_scron.py
noisy_encodings_skqd_v1/perlmutter/auto/install_autopilot.sh
noisy_encodings_skqd_v1/perlmutter/auto/requests.json
noisy_encodings_skqd_v1/scripts/g_fetch.py
noisy_encodings_skqd_v1/scripts/g_install_fetch_timer.sh
noisy_encodings_skqd_v1/tests_g/run_tests.sh
noisy_encodings_skqd_v1/tests_g/test_g.py
noisy_encodings_skqd_v1/tests_g/fakeslurm/fakeslurm.py
noisy_encodings_skqd_v1/tests_g/fixtures/chunks/twelve_m7_2x4/quantinuum_helios_1/B1_ref103_k5/c119.npz
noisy_encodings_skqd_v1/tests_g/fixtures/chunks/twelve_m7_2x4/quantinuum_helios_1/B1_ref103_k5/c119.json
noisy_encodings_skqd_v1/tests_g/fixtures/chunks/dupflux_classB_v2_2x4/quantinuum_h2_2/B1_ref230_k1/c005.npz
noisy_encodings_skqd_v1/tests_g/fixtures/chunks/dupflux_classB_v2_2x4/quantinuum_h2_2/B1_ref230_k1/c005.json
noisy_encodings_skqd_v1/tests_g/fixtures/rejected/dupflux_classB_v2_2x4/quantinuum_h2_2/B1_ref103_k1/c001.npz
noisy_encodings_skqd_v1/tests_g/fixtures/rejected/dupflux_classB_v2_2x4/quantinuum_h2_2/B1_ref103_k1/c001.json
noisy_encodings_skqd_v1/tests_g/fixtures/telemetry_twelve.json
noisy_encodings_skqd_v1/tests_g/fixtures/telemetry_dupflux.json
noisy_encodings_skqd_v1/tests_g/fixtures/part_twelve_one_chunk.json
noisy_encodings_skqd_v1/tests_g/fixtures/part_dupflux_one_chunk.json
noisy_encodings_skqd_v1/reports/010-perlmutter-autopilot.md
```

The autopilot needs the `perlmutter/auto/` files on master before the owner installs; the pinned commit `b055fbdb`
already holds everything the adopted and optional requests run.

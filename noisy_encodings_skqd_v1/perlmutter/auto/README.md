# skqd-auto: automatic submission and return of the Perlmutter CPU runs

Workstream G of `noisy_encodings_skqd_v1` (report `reports/010-perlmutter-autopilot.md`).  It replaces the by-hand
loop of `RUN_TWELVE_HELIOS.md` and `RUN_DUPFLUX_2X4.md` (ssh in, `git pull`, `sbatch` chained jobs, watch `squeue`,
`tar`, `scp`, `c_merge.py`) with two timers that talk only through git:

```
 desktop (owner / coordinator)                GitHub (origin)                    Perlmutter (owner's account)
 edit perlmutter/auto/requests.json  --push-> master  --------- fetch -------->  ~/skqd-auto/g_autopilot.sh
                                                                                 (scrontab, every 30 min)
                                                                                   sbatch / scancel, own clone
 scripts/g_fetch.py (systemd timer)  <-fetch- perlmutter-results <---- push -----  status.json every cycle,
   c_merge.py dry run, then --apply           (orphan branch, never master)        tarballs + telemetry when done
```

Terms.  *scrontab*: Slurm's cron (a list of commands Slurm runs on a schedule on the login-node pool; NERSC page
<https://docs.nersc.gov/jobs/workflow/scrontab/>).  *cron QOS*: the Slurm quality of service for those commands
(no charge, at most 40 running cron/workflow jobs per user, up to 24 h; NERSC <https://docs.nersc.gov/jobs/policy/>).
*Orphan branch*: a git branch that shares no history with master, so its files never appear in a master checkout.
*Worktree*: a second checkout of the same git clone at another commit (`git worktree`).  *Node-hour*: one hour of one
whole CPU node; regular-QOS CPU jobs are charged 1 node-hour per node-hour (NERSC policy page above).  *Adopt*: take
over the bookkeeping of jobs that were submitted by hand, without resubmitting them.

## What runs where

| piece | where | what it may do |
|---|---|---|
| `g_autopilot.sh`, `g_autopilot.py` | Perlmutter, copied to `~/skqd-auto/` by the installer, run by scrontab at :13 and :43 | read `requests.json` from master; `sbatch` (only allowlisted sbatch files, within the limits), `scancel` (only its own follow-ups or a follow-up that can never start), tar finished chunk files, push to `perlmutter-results` |
| `g_scron.py` | Perlmutter, used by the installer | add / replace / remove ONE block in your scrontab |
| `requests.json` | repo, master | asks for runs; cannot change any limit |
| `~/skqd-auto/config` | Perlmutter only | the limits: account, node-hours per 24 h, queued jobs, walltime, follow-ups, allowed sbatch sha256 |
| `scripts/g_fetch.py` | desktop, systemd user timer at :05 and :35 | fetch `perlmutter-results`, `c_merge.py` dry run, `--apply` only when clean, hooks, notification; never commits or pushes |

The jobs themselves run from `$SCRATCH/skqd-auto/wt/<first 12 of the commit sha>/`, a worktree of the autopilot's own
clone at the pinned commit.  The checkout `/pscratch/sd/d/digonto/su2qc-skqd-noisy` that today's hand-submitted jobs
read from, and the CI clone `$SCRATCH/su2qc-skqd`, are never touched.

## Trust and safety model

- **The driver is copied out of the repo** at install time (`~/skqd-auto/g_autopilot.py`), as `ci/install_skqd_ci.sh`
  does for the CI poller.  A push to master cannot change what the driver does; only re-running the installer can.
- **The limits live only on Perlmutter**, in `~/skqd-auto/config`.  A request that would exceed one is not submitted;
  `status.json` says which limit and why (state `deferred`), and it is tried again next cycle.
  - `MAX_NODE_HOURS_24H=30`: node-hours used by the autopilot's jobs (adopted and its own) in the last 24 h, plus the
    remaining walltime of every queued or running one, plus the new job's full walltime, must stay at or below this.
    This is deliberately conservative: the six adopted jobs alone commit 36 node-hours, so nothing new is submitted
    until they have drained.  Jobs you submit by hand outside the autopilot are not counted.
  - `MAX_QUEUED_JOBS=6`: queued + running jobs the autopilot tracks (adopted ones included).
  - `MAX_WALLTIME=06:00:00`, `MAX_FOLLOWUPS=4` (a request's own `max_followups` is capped by this).
  - `ALLOWED_SBATCH_SHA256`: sha256 of the sbatch files it may submit (set at install to today's `noisy_cpu.sbatch`
    and `dupflux_cpu.sbatch`).  An edited sbatch file in a later commit is refused until you add its hash.
  - `ACCOUNT=m4135`, `QOS=regular` are put on the sbatch command line (they override the file's `#SBATCH` lines).
  - `OUT_PREFIX=$SCRATCH`: a request's output directory must be under it.
- **What still comes from the repo**: the runner code (`run_chunks.py`, `e_run_chunks.py`, the engines and exported
  cells) at the commit a request pins, and the parts files.  This is the same trust model as the existing CI: whoever
  can push to master can choose which committed runner code runs, but not the sbatch file, the account, or how much
  allocation it may use.  The runner itself refuses to start on a code-hash mismatch against the cell manifest.
- **Kill switch**: `touch ~/skqd-auto/STOP`.  While it exists the autopilot submits nothing, cancels nothing and
  exports nothing; it still reads squeue/sacct and pushes `status.json` (with `"kill_switch": true`).
- **Stops**: a job that ends with exit code 1 (a chunk failed), `OUT_OF_MEMORY`, or that was cancelled by someone
  else stops its request (`stopped_failure`, `stopped_cancelled`); a canary that is not bit-identical to the desktop
  stops it too (`stopped_canary`; set `"accept_canary_mismatch": true` in the request to accept, see the run sheet on
  what that means).  On a stop the autopilot cancels its own pending follow-ups and a pending `afternotok` follow-up;
  hand-submitted chain jobs are only reported unless `CANCEL_ADOPTED_ON_STOP=1`.  To clear a stop after fixing the
  cause, change the request's `resume_token` to any new string and push.
- **One output tree, one job at a time**: every new job gets `-d afterany:` on every queued/running job the autopilot
  tracks and every job of yours named in `SERIALIZE_JOB_NAMES` (`noisy-cpu dupflux-cpu`), as the run sheets ask.
- **Lock**: `~/skqd-auto/lock.d` (a directory, atomic on network file systems; broken after 2 h); Slurm also does not
  start a new scrontab run while the previous one runs (NERSC/Slurm scrontab docs).

## Request life cycle

`disabled` (enabled false, nothing submitted) / `waiting_dependency` / `deferred` (a limit or a check refused it;
reason given) -> `queued` / `running` -> after each job: exit 0 ok; exit 2, `TIMEOUT`, `PREEMPTED`, `NODE_FAIL`
= chunks left -> follow-up (up to `max_followups`) -> `complete` (every planned chunk file present, no job left) ->
`exported` (tarballs on `perlmutter-results`).  Stops: `stopped_failure`, `stopped_canary`, `stopped_cancelled`,
`stopped_followups_exhausted`.  `followup_mode`: `reactive` (default: the follow-up is submitted after the job ended
with chunks left, so a failure is seen before anything else runs) or `presubmit` (an `afternotok` follow-up is queued
while the job runs: less waiting, but if the job fails with exit 1, Slurm may start the follow-up before the next
cycle cancels it).  A follow-up whose dependency can never be satisfied (its parent exited 0) is cancelled
(`CANCEL_DEAD_FOLLOWUPS=1`).

"Complete" counts the files `OUT/<cell>/<device>/<cid>/cNNN.npz` and `.json` of every chunk in the request's parts
files (a chunk in two parts counts once) - the same keys `c_merge.py` checks.  The tarballs hold exactly those files
(`<export_name>.part001.tar.gz`, ... each at most `MAX_TAR_BYTES` = 90 MB, under GitHub's 100 MB file limit), so
canary and other tag folders are never included, as in the run sheets.  Next to them: `manifest.json` (sha256 of
every tarball, chunk count, job ids, exit codes, the request) and `telemetry/<jobid>.json` for every job.

The current `requests.json`: the twelve chain 62324665 -> 62324666 -> 62324668 -> 62324669 (adopt, 3777 chunks of
p01-p04, OUT `$SCRATCH/noisy_cpu_out`), the dupflux pair 62335010 + 62335011 (adopt, 2380 chunks, OUT
`$SCRATCH/noisy_cpu_out_dupflux`), and the twelve optional parts (submit, **enabled false**, depends on the twelve
request, 1542 chunks).  All pinned to `b055fbdba545f04fa59949982020ae17958caa0f`.

## One-time owner steps on Perlmutter (copy-paste, login node)

0. The coordinator must first commit and push the `perlmutter/auto/` files to master.
1. The autopilot's own clone, and a worktree of it to install from (nothing here touches your other checkouts):

```bash
module load python
mkdir -p $SCRATCH/skqd-auto
git clone --no-checkout git@github-skqd:digonto10602/su2qc-skqd.git $SCRATCH/skqd-auto/repo
git -C $SCRATCH/skqd-auto/repo worktree add --detach $SCRATCH/skqd-auto/install origin/master
cd $SCRATCH/skqd-auto/install/noisy_encodings_skqd_v1/perlmutter/auto
```

2. **Dry run first** - prints the config it would create, the resulting scrontab and a diff against your current one,
   and writes nothing (no file, no backup, no scrontab change):

```bash
bash install_autopilot.sh --dry-run
```

   The diff must show only added lines between `# >>> skqd-auto >>>` and `# <<< skqd-auto <<<`.
3. Install:

```bash
bash install_autopilot.sh
```

   It copies the driver to `~/skqd-auto/`, creates `~/skqd-auto/config` (only if missing; it never overwrites it),
   backs up `scrontab -l` to `~/skqd-auto/backup/scrontab.<UTC time>`, writes the block, and checks that
   `scrontab -l` minus the block is byte-identical to the backup; on any difference it reinstalls the backup and fails.
   It aborts without writing if `scrontab -l` fails or holds a line that is not a comment, blank, `VAR=value` or cron
   entry, if it does not end with a newline, or if it ends with a `#SCRON` line that has no entry after it.
   crontab (plain cron) is never read or written.
4. Check that it runs: one cycle by hand, then the scheduled ones.

```bash
~/skqd-auto/g_autopilot.sh; tail -30 ~/skqd-auto/log/autopilot.log
python -m json.tool ~/skqd-auto/status.json | head -80
scrontab -l | sed -n '/>>> skqd-auto/,/<<< skqd-auto/p'
squeue -u $USER -n skqd-auto-poll          # the cron job itself (between runs: pending)
tail ~/skqd-auto/log/scron-skqd-auto.out    # the scrontab job's own output
```

5. Stop / resume / remove:

```bash
touch ~/skqd-auto/STOP                      # kill switch (observe + report only)
rm ~/skqd-auto/STOP                         # resume
bash install_autopilot.sh --uninstall --dry-run   # shows the removal diff
bash install_autopilot.sh --uninstall       # removes ONLY the skqd-auto block (same backup + verify)
```

6. Raise or lower a limit: edit `~/skqd-auto/config` (e.g. `MAX_NODE_HOURS_24H=40`); it is read every cycle.  Allow a
   new sbatch file: append its `sha256sum` to `ALLOWED_SBATCH_SHA256`.  Update the driver after a reviewed change: pull
   the install worktree (`git -C $SCRATCH/skqd-auto/install checkout --detach origin/master` after
   `git -C $SCRATCH/skqd-auto/repo fetch`) and run `bash install_autopilot.sh` again (it replaces only its own block
   and keeps the config).

What the installer touches, in full: `~/skqd-auto/` (driver copies and `.bak.<time>` copies of earlier ones,
config, state, status, `log/`, `backup/`), `$SCRATCH/skqd-auto/` (`repo/`, `install/`, `wt/`, `results/`, `joblogs/`,
`export/`), and one delimited block in scrontab.  Names never shared with the CI poller: job name `skqd-auto-poll`
(CI: `skqd-ci-poll`, `skqd-ci`), lock `~/skqd-auto/lock.d`, logs under `~/skqd-auto/log/` (CI: `~/skqd-ci/`,
`$SCRATCH/skqd-ci-runs`).  Submitted batch jobs keep their sbatch names (`noisy-cpu`, `dupflux-cpu`) so the run
sheets' by-hand `squeue -n noisy-cpu` chaining still sees them; their logs go to `$SCRATCH/skqd-auto/joblogs/<request>/`.

## One-time owner steps on the desktop

```bash
cd ~/Projects/su2qc-skqd
bash noisy_encodings_skqd_v1/scripts/g_install_fetch_timer.sh --dry-run    # prints the two unit files
bash noisy_encodings_skqd_v1/scripts/g_install_fetch_timer.sh              # installs + starts the timer
systemctl --user start skqd-auto-fetch.service; journalctl --user -u skqd-auto-fetch -n 50   # one run now
```

It writes only `~/.config/systemd/user/skqd-auto-fetch.{service,timer}` and runs on cores 15-17 at nice 10.  Logs:
`journalctl --user -u skqd-auto-fetch`, `noisy_encodings_skqd_v1/results/g/fetch_log.jsonl` (one JSON line per
export: dry-run counts, apply counts, hooks), `results/g/notify.log` (one line per notification; also sent with
`notify-send`), `results/g/perlmutter_status.json` (the latest Perlmutter status), `results/g/inbox/<request>/<seq>/`
(tarballs, manifest, telemetry).  On any rejection, conflict or sha256 mismatch it writes `results/g/HOLD` and merges
nothing more until the coordinator has looked, deleted `HOLD`, and run `python scripts/g_fetch.py --retry`.
Analysis hooks: `results/g/hooks.json`, `{"after_merge": [["python", "noisy_encodings_skqd_v1/scripts/...",
"{request}"]]}` (empty until the analysis exists).  Remove: `... g_install_fetch_timer.sh --uninstall`.

## Still manual

- Writing a new request (commit, parts, sbatch) and pushing it; flipping `enabled` on the optional parts.
- Installing / updating the driver on Perlmutter and the timer on the desktop (owner).
- Deciding what to do on a stop (`stopped_*`), a `HOLD` on the desktop, or a canary mismatch.
- Committing what `c_merge.py --apply` brought into the results trees (the fetcher never commits).
- Cleaning `$SCRATCH/skqd-auto/wt/*` worktrees after their jobs are long finished (never done automatically).

## Not confirmed (say so, do not assume)

- Whether Slurm cancels and resubmits *unchanged* scrontab entries when the whole file is reinstalled with
  `scrontab FILE`.  NERSC: "if you modify your scrontab job, Slurm will automatically cancel the old job and resubmit
  a new one"; the Slurm man page does not say what happens to unchanged lines.  To be safe, install when your other
  cron entries are not running (e.g. not at :07, the CI poll time).
- What `scrontab -l` prints when no scrontab exists (not documented); the installer then aborts, which is safe.
- `sacct` prints times in the login node's local zone; the driver calls it with `TZ=UTC`.  Not tested on Perlmutter.
- The driver was tested with a fake Slurm only, under Python 3.14 (`python3 -I -S`) and parsed with the 3.6 grammar;
  install with the `module load python` interpreter (the installer records its path in the config).

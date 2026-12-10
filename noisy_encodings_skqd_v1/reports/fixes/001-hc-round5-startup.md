# Fixer report 001: HC round 5 stopped on L1 (build worker start-up 150.1 s > 150 s)

- Date: 2026-12-10
- Git commit: 560ab490 (plus the working-tree change below, not committed)
- Prompt in force: `notes/PLAN-HC-vqe-compression.md`, Amendment A2 (from line 892; A2.3 limit L1)
- Related: `reports/tests/001-hc-a2-build-limits.md` (tester check of the A2 limits), `results/hc/logs/round05.log`,
  `results/hc/logs/run_round05.sh`, `notes/HC-ROUND-LOG.md` (round-5 entries around line 340)
- Scratch (all measurements, scripts and raw JSON): `scratch/fixer/hc-startup/`

## 1. What was asked

Round 5 (`scripts/hc_round.py --round 5 --jobs 5 --cores 0 1 2 3 4`, round process `taskset -c 0-5`, scope
`MemoryMax=10G`) stopped on its first program, `compress_h/programs/dupflux-bulk/diagfold/005-axis-run-fold.py`
(full mode, 61 cases, 1342 build jobs in 5 workers), with
`hc_evaluate.BuildFrameworkTimeout: build worker 1: startup took 150.1 s > 150 s`.  In round 4 the start-up was
53-57 s.  Questions: what does a worker do before its first progress line and what does that scale with; can the
parent's `prep` (run by `_wait_workers` before its first poll) inflate the measurement; what is the real start-up for
this program and for a round-4 program; is 150 s mis-sized (planner matter) or is this a bug.

Words used: *L1* = Amendment A2.3 limit "no progress line yet and $\mathrm{now}-s_k > T_{\mathrm{fw}} = 150$ s".
*Orphan* (standard Unix term) = a child process whose parent has died; Linux re-attaches it to a reaper process and it
keeps running.  *HT sibling* = the other logical CPU of the same physical core (hyper-threading; CPUs $2c$ and $2c+1$
share physical core $c$ on this i7-12700KF, `lscpu -e`).  *CFS group scheduling* = the Linux CPU scheduler shares CPU
time between cgroups (here: systemd scopes) first and between processes of one cgroup second.

## 2. Actions and measurements

### 2.1 What a build worker does before its first progress line (Q1)

`_worker` (src/hc_evaluate.py, `def _worker`, now line ~1575): interpreter start and module imports, `json.loads` of
`jobs.json` (737 KB for 1342 jobs), `HCX.warm_up(task, [Lx])` for every lattice of its chunk
(src/hc_context.py:55-72: builders, sectors 0 and 2, one term build each, the c2x4 and fenc handles), `HC._c2x4()`,
`_install_guard`, then the first line `{"phase": "job", "index": 0}`.  **No chain program and no program under test is
loaded before that line** (they are loaded by `JobModules` inside `_build_one`, after it), the archive is not read, X1
is not prepared.  So the start-up cannot depend on the parent-chain length; it depends only on the lattices in the
chunk (every chunk of a bulk task holds 2x3 and 2x4) and on the CPU the worker gets.

The worker's own `startup_s` (stored in every archived entry, `worker[*].startup_s`) was 49-53 s for all 5 dupflux-bulk
candidates of round 4 (14 workers on CPUs 0-13, every HT pair busy) and 45-57 s in rounds 0-3: flat across rounds
while the "best" chains grew.

### 2.2 Measurements (Q3)

Script `scratch/fixer/hc-startup/startup_probe.py`: calls `hc_archive.chains_for` and `hc_evaluate.evaluate_program`
exactly as `hc_round.py` does (full mode, `jobs=5`, `cores=[0..4]`, count gate on), with `run_builds` replaced by a
probe that starts the worker(s) with `E._start_worker`, polls `E.read_progress` every `BUILD_POLL_S`, records the time
from the parent's $s_k$ to the first progress line (taken from the worker's own timestamp), then kills the worker(s).
Every run: `OMP_NUM_THREADS=1`, `systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0`.

| # | run | first progress line after $s_k$ | worker CPU s to that point | file |
|---|---|---|---|---|
| m1 | 005-axis-run-fold, chunk 1 (268 jobs, chain lengths 1-11), worker alone on CPU 4 (HT sibling 5 idle), parent on CPU 2, no prep | **27.8 s** | 27.7 | `m1_005_k1_core4_noprep.json` |
| m2 | 004-commuting-role-schedule, chunk 1, same placement, prep run first (7.2 s) | **28.9 s** | 28.8 | `m2_004_k1_core4_prepbefore.json` |
| m3 | 005, round-5 replica: all 5 workers on CPUs 0-4, parent on 0-5 runs prep before the first poll (13.7 s), **with the orphan below still on CPU 1** | workers 0-4: 49.4, **363.0**, 54.2, 54.2, 37.3 s | 361.5, **58.6**, 361.5, 361.5, 361.8 (at the end of the probe) | `m3_005_round5_replica_with_orphan.json` |
| m4 | as m3 after the orphan had exited at 12:32 (control), prep 12.2 s | workers 0-4: 49.8, **49.8**, 49.2, 49.3, 31.9 s | 49.8 each (at the end of the probe) | `m4_005_round5_replica_no_orphan.json` |

Commands (from `noisy_encodings_skqd_v1/`):
`taskset -c 2 python scratch/fixer/hc-startup/startup_probe.py <program> dupflux-bulk 1 4 none|before <out.json>`
(m1, m2) and `taskset -c 0-5 python scratch/fixer/hc-startup/startup_probe.py <program> dupflux-bulk -1 -1 before
<out.json>` (m3, m4).  Parent-side times in m1/m2: `chains_for` 7.9-8.1 s, `prep` 7.2 s (13.7 s in m3 under load).

Reading: the framework start-up of this program is 28 s on a free P-core thread and 37-54 s with a busy HT sibling,
the same for the round-4 program (28.9 s vs 27.8 s).  The round-4 figure 50-57 s is the HT-shared case.

### 2.3 The cause: an orphaned build worker on CPU 1

During the investigation `ps` showed a process
`python src/hc_evaluate.py --worker /tmp/hc-build-yk8ol9y8/...` (pid 58741, started 11:05:48, affinity `{1}`, 97 % CPU,
parent = `systemd --user`, i.e. its own parent was gone).  Its `jobs.json` is task `spinnet-bulk`, kind `pass`, 1342
jobs: the spin-network frameshare proposer's `hc_run_candidate.py ... 005-diag-slide-merge.py --counts`, launched with
`taskset -c 1` in scope `run-p58542-i84083.scope`.  `scratch/proposer/r05-spinnet-bulk-frameshare/counts1.out` contains
`EXIT 143` (= $128+15$, ended by SIGTERM) written at 11:57:20; `notes/HC-ROUND-LOG.md` records this as "its `--counts`
run stopped by itself".  The parent died, the worker did not: `_kill_workers` (src/hc_evaluate.py, `run_builds`
`except BaseException`) runs only on a Python exception, and the default SIGTERM action ends Python without one.  The
orphan kept building until 12:32:53 (all 1342 of its jobs).

Round 5 started its worker 1 on CPU 1 at about 11:58:23 ($= 12{:}00{:}53 - 150.1$ s).  The orphan's own progress file
times the overlap: its jobs took 30-35 s each before 11:58:18 and after 12:00:58, and **56.0, 56.8, 47.3 s exactly in
the window 11:58:18-12:00:58** in which round-5 worker 1 shared its CPU (`/tmp/hc-build-yk8ol9y8/progress.jsonl`).

Why worker 1 got so little CPU: with CFS group scheduling the round's scope (6 busy processes on CPUs 0-5) spreads its
weight (100) over its CPUs, about 1/5 per CPU, while the orphan's scope puts its whole weight (100) on CPU 1.  In m3
the round-5 worker on CPU 1 ran at 16 % CPU (`ps`, 58.6 CPU s in 363 s = 0.16), the orphan at 97 %.  Start-up needs
about 28-58 CPU s (idle vs HT-shared), so at 16 % it takes 175-360 s: L1 at 150 s is hit every time.  m3 reproduces
the round-5 failure (worker 1 only, 363.0 s; the other four 37-54 s).

### 2.4 Hypotheses tested

| hypothesis | test | verdict |
|---|---|---|
| H1 start-up grows with the parent-chain length (round-5 "best" chains include round-4 entries) | code path (2.1): chains are loaded after the first line; m1 vs m2 27.8 vs 28.9 s; archived `startup_s` flat over rounds 0-4 | rejected |
| H2 start-up grows with the jobs per chunk (268 now vs 96 in round 4) | only a 737 KB `json.loads` depends on it; m1 = 27.8 s with 268 jobs | rejected |
| H3 `prep` in `_wait_workers` before the first poll inflates L1 | prep 7.2 s idle, 13.7 s loaded; a line written during prep is seen at the first poll, so prep can only delay the detection of a real hit, never create one; elapsed 150.1 s (just over the limit) shows polling was active at 150 s; m3 workers 0/2/3/4 37-54 s with prep running | rejected (not a cause; see note in section 5) |
| H4 memory pressure in the 10 GiB scope (swap) | worker VmHWM 0.43 GiB at start-up (m1), 5 workers + parent far under 10 GiB; the orphan's slowdown is confined to the CPU-1 overlap window | rejected |
| H5 external CPU contention on the pinned core (the orphan) | orphan found on CPU 1; its job times rise 30 -> 56 s exactly in the window; m3 reproduces 363 s for worker 1 only; m4 control without the orphan | **confirmed** |

### 2.5 Control m4 (no orphan)

The orphan ended by itself at 12:32:53 after 1342 jobs (`/tmp/hc-build-yk8ol9y8/meta.json`: `worker_wall_s` 5224 s,
no failure).  The same replica then gave worker 1 its first progress line after **49.8 s** (m4), against **363.0 s**
with the orphan (m3); the other workers are unchanged (49-50 s with a busy HT sibling, 31.9 s on CPU 4 whose sibling
5 only carries the parent).  The orphan is the whole difference.

## 3. Root cause and fix

**Root cause.**  Build workers outlive their parent when the parent is ended by a signal.  `_start_worker`
(src/hc_evaluate.py, `def _start_worker`) starts the worker pinned to one CPU and nothing ties its life to the parent;
`_kill_workers` covers only Python exceptions.  A proposer's `--counts` run ended by SIGTERM at 11:57:20 left its worker
running on CPU 1; the round-5 worker pinned to CPU 1 got about 16 % of that CPU and could not finish its 28-58 CPU s of
start-up within 150 s.  The 150 s limit is not mis-sized: the start-up of this program is 28 s on a free core thread and
37-54 s with a busy HT sibling, a factor 2.8-5.4 inside L1.

**Fix (minimal, no limit or test changed).**  `_start_worker`'s `preexec_fn` now calls `_die_with_parent(prctl,
parent_pid)`: `prctl(PR_SET_PDEATHSIG, SIGKILL)` (Linux; the kernel kills the worker when the parent dies, the setting
survives the `exec`), and `os._exit(70)` if the parent is already gone or the call fails.  `libc.prctl` is looked up in
the parent (`_libc_prctl`) so the forked child does not load a library.  Diff: `src/hc_evaluate.py` +30 / -1 lines,
nothing else.  Caveat: PR_SET_PDEATHSIG fires when the *thread* that started the worker ends; no caller of
`run_builds` / `run_assembly` uses threads (`grep` of `src/hc_*.py`, `scripts/hc_*.py`).

**Regression test.**  `tests_hc/test_hc_worker_orphan.py::test_build_worker_dies_with_its_parent[SIGKILL|SIGTERM]`:
a parent process calls `E._start_worker` with `sys.executable` replaced by a stand-in that only sleeps, the test sends
the signal to the parent and requires the worker to be gone within 10 s.  Before the fix (the same test with
`E._die_with_parent` replaced by a no-op, `scratch/fixer/hc-startup/test_orphan_prefix.py`): **2 failed** ("build
worker ... outlived its parent", both signals).  After: **2 passed** (0.5 s).

**Suite.**  `pytest -q tests_hc --ignore=tests_hc/test_hc_worker_death.py` on CPUs 0-5 (`AllowedCPUs=0-5`,
`MemoryMax=6G`): **60 passed** in 362 s (`scratch/fixer/hc-startup/pytest_tests_hc.log`).
`tests_hc/test_hc_worker_death.py` was **not run**: it pins its workers to CPUs 12 and 13, which belong to other
sessions today; it must be run by the tester on free cores.  `graphify update .` ran inside a 6 GiB cap (31695 nodes).

## 4. Verdict

**FIXED** (root cause in the framework, not the limit).  The 150 s L1 limit is correctly sized for this program.

## 5. Notes for the coordinator

1. Before relaunching round 5, check with `ps -eo pid,psr,pcpu,etime,args | grep "hc_evaluate.py --worker"` that no
   worker from an earlier run is alive on CPUs 0-5 (the orphan 58741 ended by itself; its temp dir
   `/tmp/hc-build-yk8ol9y8` stays behind and may be removed by the owner).
2. The same class of orphan exists for the X1 process pool (`make_pool`, `ProcessPoolExecutor`): its workers end when
   their current block finishes (EOF on the call queue), so they are bounded by one block ($\le$ 30 min), not by a
   whole build chunk.  Not changed here.
3. Even with the fix, any foreign process pinned to one of the round's CPUs gets about 5x the round worker's CPU share
   (CFS group scheduling across scopes).  A pre-flight check of the round's CPUs (no other process above a few % CPU)
   in `hc_round.py` would turn such a collision into a clear message instead of an L1 stop; that is a planner/
   coordinator choice, not made here.
4. `prep` runs in the main thread before the first poll (`_wait_workers`, `while_waiting()`), so for its 7-14 s no
   limit is checked; this cannot cause a false L1 hit (the decision uses the worker's own timestamp once a line exists)
   and is not a bug.
5. Nothing was archived and no file under `compress_h/` or `results/` was changed by this investigation.

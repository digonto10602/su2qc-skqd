#!/usr/bin/env python3
"""skqd-auto: the Perlmutter autopilot for the noisy SKQD CPU runs (workstream G of noisy_encodings_skqd_v1).

Runs every 30 min from the owner's scrontab (installed by install_autopilot.sh, which copies THIS file out of the repo
into ~/skqd-auto/, so a repo push cannot change what the driver does).  Python 3 standard library only.

  g_autopilot.py --home ~/skqd-auto cycle        one cycle (what scrontab runs, through g_autopilot.sh)
  g_autopilot.py --home ~/skqd-auto show         print the local state and the limits, change nothing

One cycle:
  1. fetch the repo into its own clone ($WORK/repo; never the owner's checkouts) and read the request file
     (REQUEST_PATH on REQUEST_BRANCH);
  2. look at every job it tracks (adopted or its own) with squeue / sacct and the runner's telemetry.json;
  3. per request: record finished jobs (exit 0 ok, 2 chunks left, 1 failure), stop on a failure or a canary mismatch,
     cancel a follow-up whose dependency can never be satisfied, count the chunk files present against the parts
     files, submit what is due (first job, follow-up) if every safety limit of ~/skqd-auto/config allows it;
  4. when a request is complete (every planned chunk file present, no job of it queued or running): tar the planned
     chunk files (canary and other tags excluded, as the run sheets do), copy the jobs' telemetry.json, and commit
     them as NEW files to the orphan branch RESULTS_BRANCH;
  5. write status.json to RESULTS_BRANCH and push it, every cycle.
Safety limits live only in ~/skqd-auto/config on Perlmutter (see the README); the request file can only ask.
"""
import argparse
import calendar
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time

VERSION = "skqd-auto 1"
TERMINAL = ("COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "NODE_FAIL", "PREEMPTED", "OUT_OF_MEMORY", "BOOT_FAIL",
            "DEADLINE", "REVOKED")
ACTIVE = ("PENDING", "RUNNING", "CONFIGURING", "COMPLETING", "SUSPENDED", "REQUEUED", "RESIZING", "SIGNALING",
          "STAGE_OUT", "REQUEUE_HOLD", "REQUEUE_FED", "SPECIAL_EXIT", "STOPPED")
ALLOWED_RUNNERS = ("noisy_encodings_skqd_v1/perlmutter/run_chunks.py",
                   "noisy_encodings_skqd_v1/perlmutter/e_run_chunks.py",
                   "noisy_encodings_skqd_v1/scripts/h_run_chunks.py")
STOP_PHASES = ("stopped_failure", "stopped_canary", "stopped_followups_exhausted", "stopped_cancelled")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,63}$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")

DEFAULTS = {
    "REPO_URL": "git@github-skqd:digonto10602/su2qc-skqd.git",
    "REQUEST_BRANCH": "master",
    "REQUEST_PATH": "noisy_encodings_skqd_v1/perlmutter/auto/requests.json",
    "RESULTS_BRANCH": "perlmutter-results",
    "ACCOUNT": "m4135",
    "QOS": "regular",
    "MAX_NODE_HOURS_24H": "30",
    "MAX_QUEUED_JOBS": "6",
    "MAX_WALLTIME": "06:00:00",
    "MAX_FOLLOWUPS": "4",
    "ALLOWED_SBATCH_SHA256": "",
    "SERIALIZE_JOB_NAMES": "noisy-cpu dupflux-cpu",
    "CANCEL_DEAD_FOLLOWUPS": "1",
    "CANCEL_ADOPTED_ON_STOP": "0",
    "MAX_TAR_BYTES": "90000000",
    "PUSH": "1",
    "GIT_NAME": "skqd-auto (perlmutter)",
    "GIT_EMAIL": "skqd-auto@users.noreply.github.com",
}


# --------------------------------------------------------------------------------------------- small helpers
def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() if t is None else t))


def parse_utc(s):
    """'2026-11-30T10:00:00' -> epoch, or None.  sacct prints local time; it is called with TZ=UTC (sacct())."""
    if not s or s in ("Unknown", "None", "N/A"):
        return None
    try:
        return calendar.timegm(time.strptime(s[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        return None


def walltime_s(s):
    """Slurm time: [D-]HH:MM:SS, HH:MM:SS, MM:SS, MM -> seconds; None for UNLIMITED / empty."""
    s = (s or "").strip()
    if not s or s.upper() in ("UNLIMITED", "INVALID", "PARTITION_LIMIT"):
        return None
    days = 0
    if "-" in s:
        d, s = s.split("-", 1)
        days = int(d)
        f = [int(x) for x in s.split(":")]
        while len(f) < 3:
            f.append(0)
    else:
        f = [int(x) for x in s.split(":")]
        if len(f) == 1:
            f = [0, f[0], 0]
        elif len(f) == 2:
            f = [0, f[0], f[1]]
    return days * 86400 + f[0] * 3600 + f[1] * 60 + f[2]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def dump_json(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = "%s.tmp%d" % (path, os.getpid())
    with open(tmp, "w") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, path)


def read_config(path):
    """KEY=VALUE lines (shell style, optional quotes, # comments).  $HOME, $SCRATCH, ~ are expanded."""
    cfg = dict(DEFAULTS)
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            cfg[k.strip()] = os.path.expanduser(os.path.expandvars(v))
    for k in ("WORK", "SCRATCH", "OUT_PREFIX", "RUNS_DIR"):
        if not cfg.get(k):
            raise SystemExit("config %s: %s is not set" % (path, k))
    return cfg


class Ctx(object):
    def __init__(self, home, cfg, now):
        self.home, self.cfg, self.now = home, cfg, now
        self.log_path = os.path.join(home, "log", "autopilot.log")
        self.errors = []
        self.actions = []

    def log(self, msg):
        line = "[%s] %s" % (utc(self.now), msg)
        print(line, flush=True)
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
        with open(self.log_path, "a") as fh:
            fh.write(line + "\n")

    def act(self, msg):
        self.actions.append(msg)
        self.log("ACTION " + msg)

    def err(self, msg):
        self.errors.append(msg)
        self.log("ERROR " + msg)


def run(cmd, cwd=None, env=None, check=True, inp=None, timeout=600):
    p = subprocess.run(cmd, cwd=cwd, env=env, input=inp, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, timeout=timeout)
    if check and p.returncode != 0:
        raise RuntimeError("%s -> rc %d: %s" % (" ".join(cmd), p.returncode, (p.stderr or p.stdout).strip()[-800:]))
    return p


def slurm_env():
    """The scrontab job's own SLURM_* variables (SLURM_MEM_PER_CPU above all, NERSC scrontab page) must not leak
    into sbatch: drop every SLURM_* variable."""
    return {k: v for k, v in os.environ.items() if not k.startswith("SLURM_")}


# --------------------------------------------------------------------------------------------- lock (mkdir: atomic
# also on network file systems; flock is not reliable across login nodes)
class Lock(object):
    def __init__(self, path, stale_s=7200):
        self.path, self.stale_s, self.held = path, stale_s, False

    def __enter__(self):
        try:
            os.mkdir(self.path)
        except FileExistsError:
            info = os.path.join(self.path, "owner")
            age = time.time() - os.path.getmtime(self.path)
            if age < self.stale_s:
                raise SystemExit("skqd-auto: lock %s held (age %.0f s): another cycle is running" % (self.path, age))
            shutil.rmtree(self.path, ignore_errors=True)
            os.mkdir(self.path)
            print("skqd-auto: broke a stale lock (age %.0f s, %s)" % (age, info), flush=True)
        with open(os.path.join(self.path, "owner"), "w") as fh:
            fh.write("%s %d %s\n" % (socket.gethostname(), os.getpid(), utc()))
        self.held = True
        return self

    def __exit__(self, *a):
        if self.held:
            shutil.rmtree(self.path, ignore_errors=True)


# --------------------------------------------------------------------------------------------- git
def git(args, repo, **kw):
    return run(["git", "-C", repo] + args, **kw)


def ensure_clone(ctx):
    repo = os.path.join(ctx.cfg["WORK"], "repo")
    if not os.path.isdir(os.path.join(repo, ".git")):
        os.makedirs(ctx.cfg["WORK"], exist_ok=True)
        run(["git", "clone", "--no-checkout", "--quiet", ctx.cfg["REPO_URL"], repo], timeout=3600)
        ctx.act("cloned %s into %s" % (ctx.cfg["REPO_URL"], repo))
    git(["fetch", "--quiet", "origin"], repo, timeout=1800)
    return repo


def ensure_worktree(ctx, repo, commit):
    """$WORK/wt/<sha12>: a detached worktree at the pinned commit.  Never moved, never cleaned while it exists."""
    wt = os.path.join(ctx.cfg["WORK"], "wt", commit[:12])
    if os.path.isdir(wt):
        head = git(["rev-parse", "HEAD"], wt).stdout.strip()
        if head != commit:
            raise RuntimeError("worktree %s is at %s, not %s; it is never changed by the autopilot" % (wt, head, commit))
        return wt
    if git(["cat-file", "-e", commit + "^{commit}"], repo, check=False).returncode != 0:
        raise RuntimeError("commit %s is not in the fetched repo" % commit)
    os.makedirs(os.path.dirname(wt), exist_ok=True)
    git(["worktree", "add", "--detach", "--quiet", wt, commit], repo, timeout=1800)
    ctx.act("worktree %s at %s" % (wt, commit))
    return wt


def file_at(repo, commit, path):
    p = git(["show", "%s:%s" % (commit, path)], repo, check=False)
    return p.stdout if p.returncode == 0 else None


# --------------------------------------------------------------------------------------------- Slurm
def squeue(ctx, jobids=None, user=None):
    """{jobid: {state, reason, name}} for queued/running jobs."""
    cmd = ["squeue", "-h", "-o", "%i|%T|%r|%j"]
    if jobids:
        cmd += ["-j", ",".join(sorted(jobids))]
    if user:
        cmd += ["-u", user]
    p = run(cmd, env=slurm_env(), check=False, timeout=120)
    out = {}
    if p.returncode != 0:
        if jobids and "Invalid job id" in (p.stderr or ""):
            return out
        raise RuntimeError("squeue failed: %s" % (p.stderr or "").strip())
    for line in p.stdout.splitlines():
        f = line.strip().split("|")
        if len(f) >= 4 and f[0]:
            out[f[0]] = {"state": f[1], "reason": f[2], "name": f[3]}
    return out


def sacct(ctx, jobids):
    if not jobids:
        return {}
    fields = "JobID,State,ExitCode,Elapsed,Start,End,NNodes,Timelimit,JobName"
    env = slurm_env()
    env["TZ"] = "UTC"                              # Start / End in UTC whatever the login node's zone
    p = run(["sacct", "-n", "-X", "-P", "-j", ",".join(sorted(jobids)), "-o", fields], env=env, check=False,
            timeout=120)
    if p.returncode != 0:
        raise RuntimeError("sacct failed: %s" % (p.stderr or "").strip())
    out = {}
    for line in p.stdout.splitlines():
        f = line.strip().split("|")
        if len(f) < 9 or "." in f[0]:
            continue
        st = f[1].split()[0] if f[1] else ""
        ec = f[2].split(":") if f[2] else ["", ""]
        start, end = parse_utc(f[4]), parse_utc(f[5])
        out[f[0]] = {"state": st, "state_raw": f[1], "exit_code": int(ec[0]) if ec[0].isdigit() else None,
                     "exit_signal": int(ec[1]) if len(ec) > 1 and ec[1].isdigit() else None,
                     "elapsed_s": walltime_s(f[3]) or 0,
                     "start": start, "end": end,
                     "nnodes": int(f[6]) if f[6].isdigit() else 1, "timelimit_s": walltime_s(f[7]), "name": f[8]}
    return out


def scancel(ctx, jid, why):
    p = run(["scancel", str(jid)], env=slurm_env(), check=False, timeout=120)
    if p.returncode != 0:
        ctx.err("scancel %s (%s) failed: %s" % (jid, why, (p.stderr or "").strip()))
        return False
    ctx.act("scancel %s: %s" % (jid, why))
    return True


# --------------------------------------------------------------------------------------------- requests
def expand_out(cfg, out):
    o = out.replace("${SCRATCH}", cfg["SCRATCH"]).replace("$SCRATCH", cfg["SCRATCH"])
    if "$" in o or "~" in o or not os.path.isabs(o):
        raise ValueError("out %r: only $SCRATCH may be used, and the path must be absolute" % out)
    o = os.path.normpath(o)
    pre = os.path.normpath(cfg["OUT_PREFIX"])
    if not o.startswith(pre + os.sep):
        raise ValueError("out %s is not under OUT_PREFIX %s" % (o, pre))
    return o


def validate_request(cfg, r):
    for k in ("id", "mode", "commit", "runner", "sbatch", "parts", "out", "walltime"):
        if k not in r:
            raise ValueError("missing field %r" % k)
    if not ID_RE.match(r["id"]):
        raise ValueError("id %r: lowercase letters, digits, _ . - only" % r["id"])
    if r["mode"] not in ("adopt", "submit"):
        raise ValueError("mode %r is not adopt / submit" % r["mode"])
    if not SHA_RE.match(r["commit"]):
        raise ValueError("commit must be a full 40-hex sha (pinned), got %r" % r["commit"])
    if r["runner"] not in ALLOWED_RUNNERS:
        raise ValueError("runner %r is not one of %s" % (r["runner"], ALLOWED_RUNNERS))
    if not r["parts"] or not all(isinstance(p, str) and p.endswith(".json") and ".." not in p for p in r["parts"]):
        raise ValueError("parts must be a non-empty list of repo paths to .json files")
    if ".." in r["sbatch"] or r["sbatch"].startswith("/"):
        raise ValueError("sbatch must be a repo-relative path")
    if r.get("followup_mode", "reactive") not in ("reactive", "presubmit"):
        raise ValueError("followup_mode must be reactive or presubmit")
    if r["mode"] == "adopt":
        aj = r.get("adopt_jobs") or []
        if not aj or not all(str(j.get("jobid", "")).isdigit() and j.get("kind") in ("main", "followup_afternotok")
                             for j in aj):
            raise ValueError("adopt needs adopt_jobs: [{jobid, kind: main|followup_afternotok, parent?}]")
    wt = walltime_s(r["walltime"])
    if wt is None or wt <= 0:
        raise ValueError("walltime %r" % r["walltime"])
    expand_out(cfg, r["out"])
    int(r.get("max_followups", 0))


def critical(r):
    return json.dumps({k: r.get(k) for k in ("commit", "runner", "sbatch", "parts", "out")}, sort_keys=True)


def planned_chunks(wt, r):
    """{(cell, device, cid, chunk)} over every part file of the request (a chunk listed twice counts once)."""
    keys = set()
    for p in r["parts"]:
        path = os.path.join(wt, p)
        with open(path) as fh:
            d = json.load(fh)
        if d.get("tag", ""):
            raise ValueError("%s has tag %r: only production parts are run" % (p, d.get("tag")))
        for c in d["chunks"]:
            keys.add((d["cell"], d["device"], str(c[0]), int(c[1])))
    return keys


def chunk_rel(k):
    cell, device, cid, ch = k
    return os.path.join(cell, device, cid, "c%03d" % ch)


def count_present(out, keys):
    n = 0
    for k in keys:
        b = os.path.join(out, chunk_rel(k))
        if os.path.exists(b + ".npz") and os.path.exists(b + ".json"):
            n += 1
    return n


def sbatch_nodes(text):
    m = re.search(r"^#SBATCH\s+(?:-N\s*|--nodes[= ])(\d+)", text, re.M)
    return int(m.group(1)) if m else 1


# --------------------------------------------------------------------------------------------- telemetry
def read_telemetry(ctx, jid):
    p = os.path.join(ctx.cfg["RUNS_DIR"], str(jid), "telemetry.json")
    if not os.path.exists(p):
        return None, p
    try:
        with open(p) as fh:
            t = json.load(fh)
    except ValueError as exc:                    # being rewritten: reported, read again next cycle
        return {"unreadable": repr(exc)}, p
    ch = t.get("chunks") or {}
    return {"final": t.get("final"), "stop_reason": t.get("stop_reason"), "status_complete": t.get("status_complete"),
            "chunks_failed": ch.get("failed"), "chunks_run_now": ch.get("run_now"),
            "chunks_not_started": ch.get("not_started_deadline"), "chunks_killed": ch.get("killed_at_stop"),
            "canaries_all_identical": [c.get("all_identical") for c in (t.get("canaries") or [])],
            "rate_perlmutter_over_desktop_prediction": t.get("rate_perlmutter_over_desktop_prediction"),
            "wall_s": t.get("wall_s"), "utc": t.get("utc")}, p


# --------------------------------------------------------------------------------------------- the cycle
class Autopilot(object):
    def __init__(self, ctx):
        self.ctx, self.cfg = ctx, ctx.cfg
        self.state_path = os.path.join(ctx.home, "state.json")
        if os.path.exists(self.state_path):
            with open(self.state_path) as fh:
                self.state = json.load(fh)
        else:
            self.state = {"requests": {}, "created_utc": utc(ctx.now)}
        self.kill = os.path.exists(os.path.join(ctx.home, "STOP"))
        self.queue = {}
        self.acct = {}

    # ---------------------------------------------------------------- job bookkeeping
    def all_jobs(self):
        for rid, R in self.state["requests"].items():
            for j in R["jobs"]:
                yield rid, R, j

    def active_jobs(self):
        return [j for _, _, j in self.all_jobs() if not j.get("terminal")]

    def observe(self):
        ids = [j["jobid"] for j in self.active_jobs()]
        self.queue = squeue(self.ctx, ids) if ids else {}
        self.acct = sacct(self.ctx, ids) if ids else {}
        for rid, R, j in self.all_jobs():
            if j.get("terminal"):
                continue
            q, a = self.queue.get(j["jobid"]), self.acct.get(j["jobid"])
            if q:
                j["slurm_state"], j["reason"] = q["state"], q["reason"]
                j["unseen_cycles"] = 0
                if a:
                    j.update({"start": a["start"], "elapsed_s": a["elapsed_s"], "nnodes": a["nnodes"],
                              "timelimit_s": a["timelimit_s"] or j.get("timelimit_s")})
            elif a and a["state"] in TERMINAL:
                j.update({"slurm_state": a["state"], "state_raw": a["state_raw"], "exit_code": a["exit_code"],
                          "exit_signal": a["exit_signal"], "start": a["start"], "end": a["end"],
                          "elapsed_s": a["elapsed_s"], "nnodes": a["nnodes"], "terminal": True, "reason": None,
                          "ended_seen_utc": utc(self.ctx.now)})
            elif a and a["state"] in ACTIVE:
                j.update({"slurm_state": a["state"], "start": a["start"], "elapsed_s": a["elapsed_s"]})
            else:
                j["unseen_cycles"] = j.get("unseen_cycles", 0) + 1
                j["slurm_state"] = "UNKNOWN"
                if j["unseen_cycles"] >= 6:
                    j.update({"terminal": True, "lost": True})
                    self.ctx.err("job %s (%s) not seen by squeue or sacct for 6 cycles: marked lost" % (j["jobid"], rid))
            if j.get("jobid"):
                tel, _ = read_telemetry(self.ctx, j["jobid"])
                if tel is not None:
                    j["telemetry"] = tel
            j["node_hours"] = (j.get("elapsed_s") or 0) * (j.get("nnodes") or 1) / 3600.0

    def node_hours_24h(self):
        now, lo = self.ctx.now, self.ctx.now - 86400
        used = committed = 0.0
        for _, _, j in self.all_jobs():
            n = j.get("nnodes") or 1
            st = j.get("start")
            if st is not None:
                en = j.get("end") if j.get("terminal") else now
                if en is None:
                    en = st + (j.get("elapsed_s") or 0)
                used += max(0.0, min(en, now) - max(st, lo)) * n / 3600.0
            if not j.get("terminal"):
                lim = j.get("timelimit_s") or walltime_s(self.cfg["MAX_WALLTIME"])
                left = lim - (j.get("elapsed_s") or 0) if st is not None else lim
                committed += max(0.0, left) * n / 3600.0
        return used, committed

    # ---------------------------------------------------------------- submission
    def limit_reason(self, r, wall_s, nodes):
        if self.kill:
            return "kill switch %s present" % os.path.join(self.ctx.home, "STOP")
        if wall_s > walltime_s(self.cfg["MAX_WALLTIME"]):
            return "walltime %s exceeds MAX_WALLTIME %s" % (r["walltime"], self.cfg["MAX_WALLTIME"])
        nq = len(self.active_jobs())
        if nq + 1 > int(self.cfg["MAX_QUEUED_JOBS"]):
            return "MAX_QUEUED_JOBS %s: %d jobs already queued or running" % (self.cfg["MAX_QUEUED_JOBS"], nq)
        used, committed = self.node_hours_24h()
        new = wall_s * nodes / 3600.0
        cap = float(self.cfg["MAX_NODE_HOURS_24H"])
        if used + committed + new > cap + 1e-9:
            return ("MAX_NODE_HOURS_24H %.1f: used in the last 24 h %.2f + still committed by queued/running jobs %.2f "
                    "+ this job %.2f node-hours" % (cap, used, committed, new))
        return None

    def serialize_after(self, user):
        ids = set(j["jobid"] for j in self.active_jobs())
        names = set(self.cfg["SERIALIZE_JOB_NAMES"].split())
        if names:
            for jid, q in squeue(self.ctx, user=user).items():
                if q["name"] in names:
                    ids.add(jid)
        return ids

    def submit(self, repo, rid, r, R, kind, parent=None):
        """kind: main | followup | followup_afternotok.  Returns (jobid, None) or (None, reason)."""
        try:
            wt = ensure_worktree(self.ctx, repo, r["commit"])
        except Exception as exc:
            return None, "worktree: %s" % exc
        sb = os.path.join(wt, r["sbatch"])
        if not os.path.isfile(sb):
            return None, "sbatch %s not in commit %s" % (r["sbatch"], r["commit"][:12])
        sha = sha256_file(sb)
        allowed = self.cfg["ALLOWED_SBATCH_SHA256"].split()
        if sha not in allowed:
            return None, "sbatch %s sha256 %s is not in ALLOWED_SBATCH_SHA256 of the config" % (r["sbatch"], sha)
        with open(sb) as fh:
            text = fh.read()
        if r["runner"] not in text:
            return None, "sbatch %s does not run the requested runner %s" % (r["sbatch"], r["runner"])
        for p in r["parts"]:
            if not os.path.isfile(os.path.join(wt, p)):
                return None, "part file %s not in commit %s" % (p, r["commit"][:12])
        wall = walltime_s(r["walltime"])
        why = self.limit_reason(r, wall, sbatch_nodes(text))
        if why:
            return None, why
        out = expand_out(self.cfg, r["out"])
        user = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
        after = self.serialize_after(user)
        deps = []
        if kind == "followup_afternotok":
            deps.append("afternotok:%s" % parent)
            after.discard(parent)
        if after:
            deps.append("afterany:" + ":".join(sorted(after, key=int)))
        logdir = os.path.join(self.cfg["WORK"], "joblogs", rid)
        os.makedirs(logdir, exist_ok=True)
        cmd = ["sbatch", "--parsable", "-A", self.cfg["ACCOUNT"], "-q", self.cfg["QOS"], "-t", r["walltime"],
               "-D", wt, "-o", os.path.join(logdir, "%x-%j.out"),
               "--export=ALL,PARTS=%s,OUT=%s" % (" ".join(r["parts"]), out)]
        if deps:
            cmd += ["-d", ",".join(deps)]
        cmd.append(sb)
        p = run(cmd, env=slurm_env(), check=False, timeout=300)
        jid = p.stdout.strip().split(";")[0]
        if p.returncode != 0 or not jid.isdigit():
            self.ctx.err("sbatch for %s failed (rc %d): %s" % (rid, p.returncode, (p.stderr or p.stdout).strip()))
            return None, "sbatch failed: %s" % (p.stderr or p.stdout).strip()[-300:]
        R["jobs"].append({"jobid": jid, "kind": kind, "parent": parent, "own": True, "dependency": ",".join(deps),
                          "submitted_utc": utc(self.ctx.now), "slurm_state": "PENDING", "timelimit_s": wall,
                          "nnodes": sbatch_nodes(text), "sbatch_sha256": sha, "command": cmd})
        if kind != "main":
            R["followups_used"] = R.get("followups_used", 0) + 1
        self.ctx.act("submitted job %s for %s (%s%s)" % (jid, rid, kind, ", -d " + ",".join(deps) if deps else ""))
        return jid, None

    # ---------------------------------------------------------------- one request
    def adopt(self, rid, r, R):
        """Register the jobs of an adopt request once, before anything is observed or submitted this cycle (so they
        count against the limits)."""
        if r["mode"] != "adopt" or R.get("adopted"):
            return
        for aj in r["adopt_jobs"]:
            R["jobs"].append({"jobid": str(aj["jobid"]), "kind": aj["kind"], "parent": aj.get("parent"),
                              "own": False, "adopted": True, "dependency": aj.get("dependency", ""),
                              "timelimit_s": walltime_s(r["walltime"]), "nnodes": 1})
        R["adopted"] = True
        R["critical"] = critical(r)
        self.ctx.act("adopted jobs %s for %s" % ([str(a["jobid"]) for a in r["adopt_jobs"]], rid))

    def handle_ended(self, rid, r, R):
        """Look at jobs that ended since the last cycle; returns a stop phase or None."""
        stop = None
        for j in R["jobs"]:
            if not j.get("terminal") or j.get("handled"):
                continue
            j["handled"] = True
            st, ec = j.get("slurm_state"), j.get("exit_code")
            tel = j.get("telemetry") or {}
            canaries = tel.get("canaries_all_identical") or []
            if j.get("lost"):
                j["outcome"] = "lost"
            elif st == "CANCELLED" and j.get("cancel_reason"):
                j["outcome"] = "cancelled_by_autopilot"
            elif st == "CANCELLED":
                j["outcome"] = "cancelled"
                stop = stop or ("stopped_cancelled", "job %s was cancelled outside the autopilot" % j["jobid"])
            elif st == "COMPLETED" and ec == 0:
                j["outcome"] = "ok"
            elif st == "FAILED" and ec == 2:
                j["outcome"] = "incomplete"
            elif st in ("TIMEOUT", "PREEMPTED", "NODE_FAIL", "BOOT_FAIL", "DEADLINE"):
                j["outcome"] = "incomplete_" + st.lower()
            else:
                j["outcome"] = "failure"
                stop = stop or ("stopped_failure", "job %s ended %s exit %s (1 = a chunk failed; send the log %s)"
                                % (j["jobid"], st, ec, os.path.join(self.cfg["RUNS_DIR"], j["jobid"])))
            if any(c is False for c in canaries) and not r.get("accept_canary_mismatch"):
                j["canary_mismatch"] = True
                stop = stop or ("stopped_canary", "job %s: canary arrays not identical to the desktop %s"
                                % (j["jobid"], canaries))
            self.ctx.log("job %s of %s ended: %s exit %s -> %s" % (j["jobid"], rid, st, ec, j["outcome"]))
        return stop

    def cancel_on_stop(self, rid, R):
        for j in R["jobs"]:
            if j.get("terminal") or j.get("slurm_state") != "PENDING":
                continue
            mine = j.get("own") or j.get("kind") == "followup_afternotok"
            if mine or self.cfg.get("CANCEL_ADOPTED_ON_STOP") == "1":
                if not self.kill and scancel(self.ctx, j["jobid"], "request %s stopped (%s)" % (rid, R["phase"])):
                    j["cancel_reason"] = "request stopped"

    def cancel_dead(self, rid, R):
        if self.cfg.get("CANCEL_DEAD_FOLLOWUPS") != "1" or self.kill:
            return
        for j in R["jobs"]:
            if not j.get("terminal") and "DependencyNeverSatisfied" in (j.get("reason") or ""):
                if scancel(self.ctx, j["jobid"], "dependency can never be satisfied (%s)" % j.get("dependency", "")):
                    j["cancel_reason"] = "DependencyNeverSatisfied"

    def step_request(self, repo, rid, r, R, phases):
        R["enabled"] = bool(r.get("enabled", False))
        R["mode"] = r["mode"]
        if r.get("resume_token") and r.get("resume_token") != R.get("resume_token_seen"):
            if R.get("phase") in STOP_PHASES:
                self.ctx.act("request %s resumed by resume_token %r (was %s)" % (rid, r["resume_token"], R["phase"]))
                R["phase"], R["reason"], R["followups_used"] = "resumed", None, 0
            R["resume_token_seen"] = r["resume_token"]
        if R.get("critical") and R["critical"] != critical(r) and R["jobs"]:
            R["phase"], R["reason"] = "error", ("commit / runner / sbatch / parts / out changed after the first job; "
                                                "use a new request id")
            return
        if R["jobs"]:
            R["critical"] = critical(r)
        stop = self.handle_ended(rid, r, R)
        if stop and R.get("phase") not in STOP_PHASES:
            R["phase"], R["reason"] = stop
            self.ctx.act("request %s -> %s: %s" % (rid, stop[0], stop[1]))
        self.cancel_dead(rid, R)
        try:
            wt = ensure_worktree(self.ctx, repo, r["commit"])
            keys = planned_chunks(wt, r)
        except Exception as exc:
            R["phase"], R["reason"] = "error", "parts: %s" % exc
            return
        out = expand_out(self.cfg, r["out"])
        R["chunks_planned"], R["chunks_done"] = len(keys), count_present(out, keys)
        active = [j for j in R["jobs"] if not j.get("terminal")]
        if R.get("phase") in STOP_PHASES:
            self.cancel_on_stop(rid, R)
            return
        if R.get("exports"):
            R["phase"], R["reason"] = "exported", None
            return
        if R["chunks_done"] == R["chunks_planned"] and R["chunks_planned"] > 0 and not active:
            if self.kill:
                R["phase"], R["reason"] = "complete", "export held: kill switch"
                return
            try:
                self.export(rid, r, R, wt, out, keys)
                R["phase"], R["reason"] = "exported", None
            except Exception as exc:
                R["phase"], R["reason"] = "complete", "export failed: %s" % exc
                self.ctx.err("export of %s failed: %s" % (rid, exc))
            return
        if active:
            running = [j for j in active if j.get("slurm_state") == "RUNNING"]
            R["phase"] = "running" if running else "queued"
            R["reason"] = None
            if r.get("followup_mode") == "presubmit" and r["mode"] == "submit" and R["enabled"]:
                for j in running:
                    if any(c.get("parent") == j["jobid"] for c in R["jobs"]):
                        continue
                    if R.get("followups_used", 0) >= self.max_followups(r):
                        break
                    jid, why = self.submit(repo, rid, r, R, "followup_afternotok", parent=j["jobid"])
                    if why:
                        R["reason"] = "follow-up not pre-submitted: " + why
            return
        # nothing queued or running, not complete
        if not R["enabled"]:
            R["phase"], R["reason"] = ("disabled", "enabled is false") if not R["jobs"] else \
                ("paused", "enabled is false; %d of %d chunks present" % (R["chunks_done"], R["chunks_planned"]))
            return
        dep = r.get("depends_on")
        if not R["jobs"]:
            if r["mode"] == "adopt":
                R["phase"], R["reason"] = "error", "adopt request without jobs"
                return
            if dep and phases.get(dep) not in ("exported", "complete"):
                R["phase"], R["reason"] = "waiting_dependency", "waits for request %s (now %s)" % (dep, phases.get(dep))
                return
            jid, why = self.submit(repo, rid, r, R, "main")
            R["phase"], R["reason"] = ("queued", None) if jid else ("deferred", why)
            return
        if R.get("followups_used", 0) >= self.max_followups(r):
            R["phase"] = "stopped_followups_exhausted"
            R["reason"] = "%d of %d chunks present after %d follow-ups (max)" % (
                R["chunks_done"], R["chunks_planned"], R.get("followups_used", 0))
            self.ctx.act("request %s -> %s: %s" % (rid, R["phase"], R["reason"]))
            return
        last = R["jobs"][-1]["jobid"]
        jid, why = self.submit(repo, rid, r, R, "followup", parent=last)
        R["phase"], R["reason"] = ("queued", "follow-up %d" % R["followups_used"]) if jid else ("deferred", why)

    def max_followups(self, r):
        return min(int(r.get("max_followups", 0)), int(self.cfg["MAX_FOLLOWUPS"]))

    # ---------------------------------------------------------------- export
    def export(self, rid, r, R, wt, out, keys):
        seq = len(R.get("exports") or []) + 1
        res = self.results_repo()
        rel = os.path.join("requests", rid, "%04d" % seq)
        dst = os.path.join(res, rel)
        if os.path.exists(dst):
            raise RuntimeError("%s already exists on the results branch" % rel)
        stage = os.path.join(self.cfg["WORK"], "export", rid, "%04d" % seq)
        shutil.rmtree(stage, ignore_errors=True)
        os.makedirs(os.path.join(stage, "telemetry"))
        name = r.get("export_name") or rid
        cap = int(self.cfg["MAX_TAR_BYTES"])
        groups, cur, size = [], [], 0
        for k in sorted(keys):
            b = os.path.join(out, chunk_rel(k))
            n = os.path.getsize(b + ".npz") + os.path.getsize(b + ".json")
            if cur and size + n > cap:
                groups.append(cur)
                cur, size = [], 0
            cur.append(k)
            size += n
        if cur:
            groups.append(cur)
        files = []
        for i, g in enumerate(groups, 1):
            fn = "%s.part%03d.tar.gz" % (name, i)
            path = os.path.join(stage, fn)
            with tarfile.open(path, "w:gz") as tf:
                for k in g:
                    for ext in (".npz", ".json"):
                        tf.add(os.path.join(out, chunk_rel(k)) + ext, arcname=chunk_rel(k) + ext, recursive=False)
            if os.path.getsize(path) > cap * 1.05 + 1e6:
                raise RuntimeError("%s is %d bytes, above MAX_TAR_BYTES" % (fn, os.path.getsize(path)))
            files.append({"name": fn, "sha256": sha256_file(path), "bytes": os.path.getsize(path), "chunks": len(g)})
        tels = []
        for j in R["jobs"]:
            tp = os.path.join(self.cfg["RUNS_DIR"], j["jobid"], "telemetry.json")
            if os.path.exists(tp):
                shutil.copy2(tp, os.path.join(stage, "telemetry", "%s.json" % j["jobid"]))
                tels.append("telemetry/%s.json" % j["jobid"])
        man = {"what": "skqd-auto export: the planned production chunk files of one request (tag '' only; canary "
                       "and other tags never included), for scripts/c_merge.py on the desktop",
               "version": VERSION, "request": rid, "seq": seq, "utc": utc(self.ctx.now), "commit": r["commit"],
               "out": out, "parts": r["parts"], "chunks": len(keys), "files": files, "telemetry": tels,
               "jobs": [{k: j.get(k) for k in ("jobid", "kind", "slurm_state", "exit_code", "outcome", "node_hours")}
                        for j in R["jobs"]],
               "request_spec": r, "host": socket.gethostname()}
        dump_json(man, os.path.join(stage, "manifest.json"))
        shutil.copytree(stage, dst)
        self.git_commit(res, "skqd-auto: export %s #%d (%d chunks, %d file(s))" % (rid, seq, len(keys), len(files)))
        R.setdefault("exports", []).append({"seq": seq, "path": rel, "utc": utc(self.ctx.now), "files": files,
                                            "chunks": len(keys)})
        self.ctx.act("exported %s #%d: %d chunks in %d tarball(s) -> %s on %s" % (
            rid, seq, len(keys), len(files), rel, self.cfg["RESULTS_BRANCH"]))
        shutil.rmtree(stage, ignore_errors=True)

    # ---------------------------------------------------------------- results branch
    def results_repo(self):
        res = os.path.join(self.cfg["WORK"], "results")
        br = self.cfg["RESULTS_BRANCH"]
        if getattr(self, "_res_ready", False):
            return res
        if not os.path.isdir(os.path.join(res, ".git")):
            os.makedirs(res, exist_ok=True)
            git(["init", "--quiet"], res)
            git(["remote", "add", "origin", self.cfg["REPO_URL"]], res)
        have_remote = git(["fetch", "--quiet", "origin", br], res, check=False).returncode == 0
        head = git(["rev-parse", "--verify", "--quiet", "HEAD"], res, check=False).returncode == 0
        if not head:
            if have_remote:
                git(["checkout", "--quiet", "-B", br, "origin/" + br], res)
            else:
                git(["checkout", "--quiet", "--orphan", br], res)
        elif have_remote:
            ahead = git(["rev-list", "--count", "origin/%s..HEAD" % br], res).stdout.strip()
            behind = git(["rev-list", "--count", "HEAD..origin/%s" % br], res).stdout.strip()
            if behind != "0" and ahead == "0":
                git(["reset", "--quiet", "--hard", "origin/" + br], res)
            elif behind != "0":
                self.ctx.err("results branch diverged (local %s ahead, remote %s ahead): only skqd-auto may write %s"
                             % (ahead, behind, br))
        self._res_ready = True
        return res

    def git_commit(self, res, msg):
        git(["add", "-A"], res)
        if git(["diff", "--cached", "--quiet"], res, check=False).returncode == 0:
            return False
        git(["-c", "user.name=" + self.cfg["GIT_NAME"], "-c", "user.email=" + self.cfg["GIT_EMAIL"],
             "commit", "--quiet", "-m", msg], res)
        return True

    def push(self, res):
        if self.cfg.get("PUSH") != "1":
            return "disabled"
        p = git(["push", "--quiet", "origin", "HEAD:refs/heads/" + self.cfg["RESULTS_BRANCH"]], res, check=False,
                timeout=1800)
        if p.returncode != 0:
            self.ctx.err("push of %s failed: %s" % (self.cfg["RESULTS_BRANCH"], (p.stderr or "").strip()[-400:]))
            return "failed"
        return "ok"

    # ---------------------------------------------------------------- status
    def status(self, req_commit, requests_error):
        used, committed = self.node_hours_24h()
        reqs = {}
        for rid, R in sorted(self.state["requests"].items()):
            jobs = []
            for j in R["jobs"]:
                tel = j.get("telemetry") or {}
                jobs.append({"jobid": j["jobid"], "kind": j.get("kind"), "adopted": bool(j.get("adopted")),
                             "dependency": j.get("dependency"), "slurm_state": j.get("slurm_state"),
                             "reason": j.get("reason"), "exit_code": j.get("exit_code"), "outcome": j.get("outcome"),
                             "start_utc": utc(j["start"]) if j.get("start") else None,
                             "end_utc": utc(j["end"]) if j.get("end") else None,
                             "node_hours": round(j.get("node_hours") or 0.0, 3),
                             "canaries_all_identical": tel.get("canaries_all_identical"),
                             "rate_perlmutter_over_desktop_prediction":
                                 tel.get("rate_perlmutter_over_desktop_prediction"),
                             "telemetry": tel or None})
            rates = [x["rate_perlmutter_over_desktop_prediction"] for x in jobs
                     if x["rate_perlmutter_over_desktop_prediction"] is not None]
            reqs[rid] = {"state": R.get("phase"), "reason": R.get("reason"), "enabled": R.get("enabled"),
                         "mode": R.get("mode"), "job_ids": [j["jobid"] for j in R["jobs"]],
                         "exit_codes": [j.get("exit_code") for j in R["jobs"]],
                         "chunks_done": R.get("chunks_done"), "chunks_planned": R.get("chunks_planned"),
                         "node_hours_used": round(sum(j.get("node_hours") or 0.0 for j in R["jobs"]), 3),
                         "canary_identical": [c for x in jobs for c in (x["canaries_all_identical"] or [])],
                         "rate_ratio_latest": rates[-1] if rates else None,
                         "followups_used": R.get("followups_used", 0), "exports": R.get("exports", []),
                         "jobs": jobs}
        return {"what": "skqd-auto status (written by the Perlmutter autopilot every cycle; read-only for everyone "
                        "else)", "version": VERSION, "utc": utc(self.ctx.now), "host": socket.gethostname(),
                "request_file_commit": req_commit, "request_file_error": requests_error,
                "kill_switch": self.kill,
                "limits": {k: self.cfg[k] for k in ("ACCOUNT", "QOS", "MAX_NODE_HOURS_24H", "MAX_QUEUED_JOBS",
                                                    "MAX_WALLTIME", "MAX_FOLLOWUPS", "ALLOWED_SBATCH_SHA256")},
                "node_hours_last_24h": round(used, 3), "node_hours_committed_by_queued": round(committed, 3),
                "jobs_queued_or_running": len(self.active_jobs()),
                "driver_sha256": sha256_file(os.path.abspath(__file__)),
                "errors": self.ctx.errors, "actions": self.ctx.actions, "requests": reqs}

    # ---------------------------------------------------------------- main
    def cycle(self):
        ctx = self.ctx
        if self.kill:
            ctx.log("kill switch present: observe and report only (no sbatch, no scancel, no export)")
        req_commit, requests, req_err = None, [], None
        repo = None
        try:
            repo = ensure_clone(ctx)
            ref = "origin/" + self.cfg["REQUEST_BRANCH"]
            req_commit = git(["rev-parse", ref], repo).stdout.strip()
            txt = file_at(repo, ref, self.cfg["REQUEST_PATH"])
            if txt is None:
                req_err = "%s not on %s" % (self.cfg["REQUEST_PATH"], ref)
            else:
                requests = json.loads(txt).get("requests", [])
        except Exception as exc:
            req_err = "request file: %s" % exc
            ctx.err(req_err)
        valid = {}
        for r in requests:
            rid = r.get("id", "?")
            try:
                validate_request(self.cfg, r)
                if rid in valid:
                    raise ValueError("duplicate id")
                valid[rid] = r
            except Exception as exc:
                ctx.err("request %s invalid: %s" % (rid, exc))
                R = self.state["requests"].setdefault(rid if ID_RE.match(str(rid)) else "invalid", {"jobs": []})
                R["phase"], R["reason"] = "invalid", str(exc)
        for rid in valid:
            self.adopt(rid, valid[rid], self.state["requests"].setdefault(rid, {"jobs": [], "followups_used": 0}))
        try:
            self.observe()
        except Exception as exc:
            ctx.err("observe: %s" % exc)
            repo = None                              # no decisions on a blind cycle
        if repo is not None:
            order = self.order(valid)
            for rid in order:
                phases = {k: v.get("phase") for k, v in self.state["requests"].items()}
                R = self.state["requests"][rid]
                try:
                    self.step_request(repo, rid, valid[rid], R, phases)
                except Exception as exc:
                    R["phase"], R["reason"] = "error", str(exc)
                    ctx.err("request %s: %s" % (rid, exc))
            for rid, R in self.state["requests"].items():
                if rid not in valid and R.get("phase") != "invalid":
                    R["reason"] = "not in the request file any more; still observed, nothing submitted"
        st = self.status(req_commit, req_err)
        self.state["last_cycle_utc"] = utc(ctx.now)
        dump_json(self.state, self.state_path)
        try:
            res = self.results_repo()
            dump_json(st, os.path.join(res, "status.json"))
            self.git_commit(res, "skqd-auto: status %s" % st["utc"])
            st_push = self.push(res)
        except Exception as exc:
            ctx.err("results branch: %s" % exc)
            st_push = "failed"
        dump_json(st, os.path.join(ctx.home, "status.json"))
        ctx.log("cycle done: %d requests, %d jobs queued/running, %.2f node-hours in 24 h, push %s, %d errors" % (
            len(valid), st["jobs_queued_or_running"], st["node_hours_last_24h"], st_push, len(ctx.errors)))
        return 1 if ctx.errors else 0

    @staticmethod
    def order(valid):
        """Dependencies first (a request is stepped after the one it depends on, so 'exported' is seen the same
        cycle)."""
        done, out = set(), []

        def visit(rid, path=()):
            if rid in done or rid not in valid:
                return
            if rid in path:
                raise SystemExit("dependency cycle %s" % (path + (rid,),))
            d = valid[rid].get("depends_on")
            if d:
                visit(d, path + (rid,))
            done.add(rid)
            out.append(rid)
        for rid in sorted(valid):
            visit(rid)
        return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--home", default=os.path.expanduser("~/skqd-auto"))
    ap.add_argument("--now", type=float, default=None, help=argparse.SUPPRESS)      # tests only
    ap.add_argument("what", choices=["cycle", "show"])
    a = ap.parse_args(argv)
    cfg = read_config(os.path.join(a.home, "config"))
    ctx = Ctx(a.home, cfg, a.now if a.now is not None else time.time())
    if a.what == "show":
        p = os.path.join(a.home, "state.json")
        print(open(p).read() if os.path.exists(p) else "no state yet")
        print(json.dumps({k: cfg[k] for k in sorted(cfg)}, indent=1))
        return 0
    with Lock(os.path.join(a.home, "lock.d")):
        return Autopilot(ctx).cycle()


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""A fake Slurm for the skqd-auto tests: sbatch, squeue, sacct, scancel, scontrol, scrontab (by argv[0]).

State: $FAKESLURM_DIR/state.json {"next_id", "jobs": {id: {...}}, "calls": [...], "scrontab_writes"}; the scrontab
itself is $FAKESLURM_DIR/scrontab (absent = none).  Tests change job states with set_job() (imported) to play the
scheduler.  Switches: FAKESCRON_FAIL_LIST=1 (scrontab -l fails), FAKESCRON_MANGLE=1 / once (installing rewrites the
first line, always / only on the first write, as an unexpected rewrite would), FAKESBATCH_FAIL=1 (sbatch fails).
"""
import fcntl
import json
import os
import sys
import time

D = os.environ.get("FAKESLURM_DIR", "")


def _path():
    return os.path.join(D, "state.json")


def load():
    if not os.path.exists(_path()):
        return {"next_id": 70000001, "jobs": {}, "calls": [], "scrontab_writes": 0}
    with open(_path()) as fh:
        return json.load(fh)


def save(s):
    with open(_path() + ".tmp", "w") as fh:
        json.dump(s, fh, indent=1)
    os.replace(_path() + ".tmp", _path())


class locked(object):
    def __enter__(self):
        os.makedirs(D, exist_ok=True)
        self.fh = open(os.path.join(D, ".lock"), "w")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        self.s = load()
        return self.s

    def __exit__(self, *a):
        save(self.s)
        fcntl.flock(self.fh, fcntl.LOCK_UN)


def set_job(jid, **kw):
    with locked() as s:
        s["jobs"].setdefault(str(jid), {"state": "PENDING", "reason": "Priority", "exit": "0:0", "start": None,
                                        "end": None, "elapsed_s": 0, "nnodes": 1, "timelimit": "06:00:00",
                                        "name": "noisy-cpu", "dependency": "", "user": "tester"})
        s["jobs"][str(jid)].update(kw)


def hms(s):
    s = int(s)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return ("%d-" % d if d else "") + "%02d:%02d:%02d" % (h, m, s)


def iso(t):
    return "Unknown" if t is None else time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t))


def opt(argv, *names):
    for i, a in enumerate(argv):
        for n in names:
            if a == n and i + 1 < len(argv):
                return argv[i + 1]
            if n.startswith("--") and a.startswith(n + "="):
                return a.split("=", 1)[1]
    return None


def sbatch(argv):
    if os.environ.get("FAKESBATCH_FAIL") == "1":
        sys.stderr.write("sbatch: error: fake failure\n")
        return 1
    with locked() as s:
        jid = str(s["next_id"])
        s["next_id"] += 1
        script = argv[-1]
        name = "noisy-cpu"
        if os.path.exists(script):
            for line in open(script):
                if line.startswith("#SBATCH -J "):
                    name = line.split()[2]
        s["jobs"][jid] = {"state": "PENDING", "reason": "Dependency" if opt(argv, "-d", "--dependency") else "Priority",
                          "exit": "0:0", "start": None, "end": None, "elapsed_s": 0, "nnodes": 1,
                          "timelimit": opt(argv, "-t", "--time") or "06:00:00", "name": name,
                          "dependency": opt(argv, "-d", "--dependency") or "", "user": os.environ.get("USER", "tester"),
                          "argv": argv, "workdir": opt(argv, "-D", "--chdir"),
                          "export": opt(argv, "--export"), "account": opt(argv, "-A", "--account"),
                          "qos": opt(argv, "-q", "--qos"),
                          "env_has_slurm": sorted(k for k in os.environ if k.startswith("SLURM_"))}
        s["calls"].append(["sbatch", argv])
    print(jid if "--parsable" not in argv else jid)
    return 0


def squeue(argv):
    s = load()
    fmt = opt(argv, "-o", "--format") or "%i %T"
    ids = opt(argv, "-j", "--jobs")
    user = opt(argv, "-u", "--user")
    names = opt(argv, "-n", "--name")
    want = set(ids.split(",")) if ids else None
    if want and not all(j in s["jobs"] for j in want):
        bad = [j for j in want if j not in s["jobs"]]
        if len(bad) == len(want):
            sys.stderr.write("slurm_load_jobs error: Invalid job id specified\n")
            return 1
    for jid in sorted(s["jobs"], key=int):
        j = s["jobs"][jid]
        if j["state"] not in ("PENDING", "RUNNING"):
            continue
        if want is not None and jid not in want:
            continue
        if user and j["user"] != user:
            continue
        if names and j["name"] not in names.split(","):
            continue
        line = fmt
        for k, v in (("%i", jid), ("%T", j["state"]), ("%r", j["reason"] if j["state"] == "PENDING" else "None"),
                     ("%j", j["name"]), ("%L", j["timelimit"])):
            line = line.replace(k, str(v))
        print(line)
    return 0


def sacct(argv):
    s = load()
    ids = (opt(argv, "-j", "--jobs") or "").split(",")
    fields = (opt(argv, "-o", "--format") or "JobID,State,ExitCode").split(",")
    for jid in ids:
        j = s["jobs"].get(jid)
        if not j:
            continue
        vals = {"JobID": jid, "State": j["state"] + (" by 1" if j["state"] == "CANCELLED" else ""), "ExitCode": j["exit"],
                "Elapsed": hms(j["elapsed_s"]), "Start": iso(j["start"]), "End": iso(j["end"]),
                "NNodes": str(j["nnodes"]), "Timelimit": j["timelimit"], "JobName": j["name"]}
        print("|".join(vals.get(f, "") for f in fields))
        if j["state"] not in ("PENDING",):
            print("|".join(dict(vals, JobID=jid + ".batch").get(f, "") for f in fields))
    return 0


def scancel(argv):
    with locked() as s:
        for jid in argv:
            if jid in s["jobs"]:
                j = s["jobs"][jid]
                if j["state"] in ("PENDING", "RUNNING"):
                    j.update(state="CANCELLED", end=time.time(), exit="0:15")
        s["calls"].append(["scancel", argv])
    return 0


def scontrol(argv):
    s = load()
    if argv[:2] == ["show", "job"] and len(argv) > 2:
        j = s["jobs"].get(argv[2])
        if not j:
            return 1
        print("JobId=%s JobName=%s JobState=%s Reason=%s Dependency=%s" % (argv[2], j["name"], j["state"],
                                                                             j["reason"], j["dependency"]))
        return 0
    return 1


def scrontab(argv):
    f = os.path.join(D, "scrontab")
    if argv == ["-l"]:
        if os.environ.get("FAKESCRON_FAIL_LIST") == "1":
            sys.stderr.write("scrontab: error: fake failure\n")
            return 1
        if not os.path.exists(f):
            sys.stderr.write("no crontab for %s\n" % os.environ.get("USER", "u"))
            return 1
        sys.stdout.buffer.write(open(f, "rb").read())
        return 0
    if argv == ["-r"]:
        if os.path.exists(f):
            os.remove(f)
        with locked() as s:
            s["scrontab_writes"] += 1
        return 0
    if argv == ["-e"]:
        return 1
    src = argv[-1]
    data = sys.stdin.buffer.read() if src == "-" else open(src, "rb").read()
    mangle = os.environ.get("FAKESCRON_MANGLE")
    if data and (mangle == "1" or (mangle == "once" and load()["scrontab_writes"] == 0)):
        lines = data.split(b"\n")
        lines[0] = b"#MANGLED " + lines[0]
        data = b"\n".join(lines)
    with open(f, "wb") as fh:
        fh.write(data)
    with locked() as s:
        s["scrontab_writes"] += 1
        s["calls"].append(["scrontab", argv])
    return 0


if __name__ == "__main__":
    cmd = os.path.basename(sys.argv[0])
    fn = {"sbatch": sbatch, "squeue": squeue, "sacct": sacct, "scancel": scancel, "scontrol": scontrol,
          "scrontab": scrontab}.get(cmd)
    if fn is None:
        sys.stderr.write("fakeslurm: unknown command %s\n" % cmd)
        sys.exit(2)
    sys.exit(fn(sys.argv[1:]))

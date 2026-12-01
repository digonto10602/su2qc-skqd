"""Workstream G (desktop side of skqd-auto): fetch the Perlmutter results branch and merge finished exports.

  python scripts/g_fetch.py [--repo ROOT] [--study DIR] [--python PY] [--no-fetch] [--no-notify] [--retry]

Runs every 30 min from a systemd user timer (scripts/g_install_fetch_timer.sh, installed by the owner).  Per run:
  1. `git fetch origin perlmutter-results` in the repo: updates only refs/remotes/origin/perlmutter-results; the
     working tree, the index and master are never touched, nothing is committed or pushed;
  2. copies the branch's status.json to results/g/perlmutter_status.json and writes a notify line when a request's
     state changes to a stopped / error state;
  3. for each export requests/<id>/<seq>/manifest.json not yet in results/g/fetch_log.jsonl: copies its tarballs out
     with `git cat-file` into results/g/inbox/<id>/<seq>/, checks their sha256 against the manifest, runs
     scripts/c_merge.py on them as a DRY RUN; only if that exits 0 with 0 rejected and 0 conflicts, runs it again
     with --apply (copies into A's / D's sample trees, writes perlmutter/merge_log/); then the hooks of
     results/g/hooks.json ("after_merge": list of argv lists; {request} {seq} {inbox} are substituted) and a
     notification (notify-send + a line in results/g/notify.log);
  4. on ANY rejection, conflict, sha mismatch or merge error: writes results/g/HOLD and stops; while HOLD exists
     nothing is merged (the coordinator inspects, deletes HOLD, and re-runs, with --retry to retry the held export).
Every outcome is one JSON line in results/g/fetch_log.jsonl.
"""
import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
STOP_STATES = ("stopped_failure", "stopped_canary", "stopped_followups_exhausted", "stopped_cancelled", "error",
               "invalid", "deferred")


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class G(object):
    def __init__(self, a):
        self.a = a
        self.repo = a.repo
        self.study = a.study
        self.gdir = os.path.join(self.study, "results", "g")
        os.makedirs(self.gdir, exist_ok=True)
        self.ref = "refs/remotes/%s/%s" % (a.remote, a.branch)

    # ------------------------------------------------------------------ io
    def log(self, rec):
        rec = dict(rec, utc=utc())
        with open(os.path.join(self.gdir, "fetch_log.jsonl"), "a") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
        print(json.dumps(rec, sort_keys=True), flush=True)

    def notify(self, msg, urgent=False):
        with open(os.path.join(self.gdir, "notify.log"), "a") as fh:
            fh.write("%s %s\n" % (utc(), msg))
        if self.a.no_notify:
            return
        try:
            subprocess.run(["notify-send", "-a", "skqd-auto", "-u", "critical" if urgent else "normal", "skqd-auto",
                            msg], timeout=20, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:   # no desktop session: the notify.log line stands
            with open(os.path.join(self.gdir, "notify.log"), "a") as fh:
                fh.write("%s notify-send failed: %r\n" % (utc(), exc))

    def git(self, *args, **kw):
        return subprocess.run(["git", "-C", self.repo] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              check=kw.get("check", True), timeout=kw.get("timeout", 1800))

    def done_exports(self):
        p = os.path.join(self.gdir, "fetch_log.jsonl")
        done = {}
        if os.path.exists(p):
            for line in open(p):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("event") == "export":
                    done[r["export"]] = r["outcome"]
        return done

    # ------------------------------------------------------------------ steps
    def fetch(self):
        if self.a.no_fetch:
            return
        p = self.git("fetch", "--quiet", self.a.remote,
                     "+refs/heads/%s:%s" % (self.a.branch, self.ref), check=False)
        if p.returncode != 0:
            self.log({"event": "fetch", "outcome": "failed", "stderr": p.stderr.decode()[-500:]})
            raise SystemExit(1)

    def status(self):
        p = self.git("show", "%s:status.json" % self.ref, check=False)
        if p.returncode != 0:
            return
        new = json.loads(p.stdout.decode())
        path = os.path.join(self.gdir, "perlmutter_status.json")
        old = json.load(open(path)) if os.path.exists(path) else {"requests": {}}
        with open(path + ".tmp", "w") as fh:
            json.dump(new, fh, indent=1, sort_keys=True)
        os.replace(path + ".tmp", path)
        for rid, r in sorted(new.get("requests", {}).items()):
            was = (old.get("requests", {}).get(rid) or {}).get("state")
            if r.get("state") != was and r.get("state") in STOP_STATES:
                self.notify("Perlmutter request %s is now %s: %s" % (rid, r.get("state"), r.get("reason")), urgent=True)
        if new.get("errors") and new.get("errors") != old.get("errors"):
            self.notify("Perlmutter autopilot errors at %s: %s" % (new.get("utc"), "; ".join(new["errors"])[:400]),
                        urgent=True)

    def exports(self):
        p = self.git("ls-tree", "-r", "--name-only", self.ref, "--", "requests", check=False)
        if p.returncode != 0:
            return []
        out = []
        for path in p.stdout.decode().splitlines():
            parts = path.split("/")
            if len(parts) == 4 and parts[3] == "manifest.json":
                out.append((parts[1], parts[2], path))
        return sorted(out)

    def c_merge(self, files, apply):
        cmd = [self.a.python, os.path.join(self.study, "scripts", "c_merge.py")] + files + (["--apply"] if apply else [])
        p = subprocess.run(cmd, cwd=os.path.dirname(self.study), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=6 * 3600)
        out = p.stdout.decode()
        counts = None
        for line in out.splitlines():
            if line.startswith("{"):
                try:
                    counts = json.loads(line)
                    break
                except ValueError:
                    pass
        bad = [l for l in out.splitlines() if l.startswith(("REJECTED", "CONFLICT"))]
        return p.returncode, counts, bad, p.stderr.decode()[-2000:]

    def hold(self, key, why):
        with open(os.path.join(self.gdir, "HOLD"), "w") as fh:
            fh.write("%s %s: %s\n(delete this file after inspection; then python scripts/g_fetch.py --retry)\n"
                     % (utc(), key, why))
        self.notify("HOLD %s: %s -- left for the coordinator (results/g/HOLD)" % (key, why), urgent=True)

    def process(self, rid, seq, mpath):
        key = "%s/%s" % (rid, seq)
        man = json.loads(self.git("show", "%s:%s" % (self.ref, mpath)).stdout.decode())
        inbox = os.path.join(self.gdir, "inbox", rid, seq)
        os.makedirs(inbox, exist_ok=True)
        base = os.path.dirname(mpath)
        with open(os.path.join(inbox, "manifest.json"), "w") as fh:
            json.dump(man, fh, indent=1, sort_keys=True)
        files = []
        for f in man["files"]:
            if "/" in f["name"] or f["name"].startswith("."):
                self.log({"event": "export", "export": key, "outcome": "held", "reason": "bad name %r" % f["name"]})
                self.hold(key, "bad file name in the manifest")
                return False
            dst = os.path.join(inbox, f["name"])
            blob = self.git("cat-file", "blob", "%s:%s/%s" % (self.ref, base, f["name"])).stdout
            with open(dst, "wb") as fh:
                fh.write(blob)
            sha = hashlib.sha256(blob).hexdigest()
            if sha != f["sha256"]:
                self.log({"event": "export", "export": key, "outcome": "held",
                          "reason": "sha256 of %s is %s, manifest says %s" % (f["name"], sha, f["sha256"])})
                self.hold(key, "tarball sha256 differs from the manifest")
                return False
            files.append(dst)
        for t in man.get("telemetry", []):
            dst = os.path.join(inbox, t)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as fh:
                fh.write(self.git("cat-file", "blob", "%s:%s/%s" % (self.ref, base, t)).stdout)
        rc, counts, bad, err = self.c_merge(files, apply=False)
        rec = {"event": "export", "export": key, "request": rid, "seq": seq, "files": files,
               "chunks_in_manifest": man.get("chunks"), "dry_run": {"rc": rc, "counts": counts, "bad": bad[:50]}}
        ok_dry = (rc == 0 and counts is not None and counts.get("rejected") == 0 and counts.get("conflict") == 0
                  and counts.get("would_copy", 0) + counts.get("already_present", 0) == man.get("chunks"))
        if not ok_dry:
            rec.update(outcome="held", reason="c_merge dry run not clean (rc %s, counts %s)" % (rc, counts),
                       stderr=err)
            self.log(rec)
            self.hold(key, "c_merge dry run: %s %s" % (counts, bad[:3]))
            return False
        rc, counts, bad, err = self.c_merge(files, apply=True)
        rec["apply"] = {"rc": rc, "counts": counts, "bad": bad[:50]}
        if rc != 0 or counts is None or counts.get("rejected") or counts.get("conflict"):
            rec.update(outcome="held", reason="c_merge --apply not clean", stderr=err)
            self.log(rec)
            self.hold(key, "c_merge --apply: %s" % counts)
            return False
        rec["outcome"] = "applied"
        rec["hooks"] = self.hooks(rid, seq, inbox)
        self.log(rec)
        self.notify("merged %s: %s chunks copied, %s already present (c_merge --apply)" % (
            key, counts.get("copied"), counts.get("already_present")))
        return True

    def hooks(self, rid, seq, inbox):
        p = os.path.join(self.gdir, "hooks.json")
        if not os.path.exists(p):
            return []
        res = []
        for argv in json.load(open(p)).get("after_merge", []):
            argv = [str(x).format(request=rid, seq=seq, inbox=inbox) for x in argv]
            try:
                q = subprocess.run(argv, cwd=os.path.dirname(self.study), stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, timeout=4 * 3600)
                res.append({"argv": argv, "rc": q.returncode, "tail": q.stdout.decode()[-500:]})
                if q.returncode != 0:
                    self.notify("hook %s failed (rc %d) after %s/%s" % (argv[0], q.returncode, rid, seq), urgent=True)
            except (OSError, subprocess.SubprocessError) as exc:
                res.append({"argv": argv, "error": repr(exc)})
                self.notify("hook %s could not run: %r" % (argv[0], exc), urgent=True)
        return res

    def run(self):
        lockf = open(os.path.join(self.gdir, ".lock"), "w")
        try:
            fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            print("another g_fetch is running")
            return 0
        held = os.path.join(self.gdir, "HOLD")
        self.fetch()
        if self.git("rev-parse", "--verify", "--quiet", self.ref, check=False).returncode != 0:
            print("no %s yet" % self.ref)
            return 0
        self.status()
        if os.path.exists(held):
            self.log({"event": "skip", "outcome": "held", "reason": "results/g/HOLD exists: %s"
                      % open(held).read().strip()[:300]})
            return 2
        done = self.done_exports()
        for rid, seq, mpath in self.exports():
            key = "%s/%s" % (rid, seq)
            if done.get(key) == "applied" or (done.get(key) == "held" and not self.a.retry):
                continue
            if not self.process(rid, seq, mpath):
                return 2
        return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=os.path.dirname(STUDY))
    ap.add_argument("--study", default=STUDY)
    ap.add_argument("--remote", default="origin")
    ap.add_argument("--branch", default="perlmutter-results")
    ap.add_argument("--python", default=sys.executable, help="interpreter for c_merge.py (numpy + A's modules)")
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--no-notify", action="store_true")
    ap.add_argument("--retry", action="store_true", help="retry exports that were held (after HOLD was deleted)")
    a = ap.parse_args(argv)
    return G(a).run()


if __name__ == "__main__":
    sys.exit(main())

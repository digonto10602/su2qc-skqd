"""Tests of skqd-auto (workstream G): the Perlmutter autopilot against a fake Slurm and a local bare git repo standing
in for GitHub, the scrontab installer against a fake scrontab, and the desktop fetcher against a sandbox copy of the
study (symlinks to the real code, real directories for every results tree it writes).  Nothing here touches Slurm,
GitHub, the owner's scrontab or the real results trees.

  bash noisy_encodings_skqd_v1/tests_g/run_tests.sh
"""
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest

TESTS = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(TESTS)
ROOT = os.path.dirname(STUDY)
AUTO = os.path.join(STUDY, "perlmutter", "auto")
FIX = os.path.join(TESTS, "fixtures")
sys.path.insert(0, os.path.join(TESTS, "fakeslurm"))
import fakeslurm  # noqa: E402

PY_AUTOPILOT = [shutil.which("python3") or sys.executable, "-I", "-S"]   # stdlib only, as on Perlmutter
PY_DESKTOP = os.environ.get("G_TEST_DESKTOP_PYTHON", "/home/digimonk/miniforge3/envs/coding/bin/python")
SB_NOISY = "noisy_encodings_skqd_v1/perlmutter/sbatch/noisy_cpu.sbatch"
SB_DUP = "noisy_encodings_skqd_v1/perlmutter/sbatch/dupflux_cpu.sbatch"
RUN_A = "noisy_encodings_skqd_v1/perlmutter/run_chunks.py"
RUN_E = "noisy_encodings_skqd_v1/perlmutter/e_run_chunks.py"
PARTS = "noisy_encodings_skqd_v1/perlmutter/parts/"
TW = ("twelve_m7_2x4", "quantinuum_helios_1", "B1_ref103_k5", 119)
DF = ("dupflux_classB_v2_2x4", "quantinuum_h2_2", "B1_ref230_k1", 5)
BAD = ("dupflux_classB_v2_2x4", "quantinuum_h2_2", "B1_ref103_k1", 1)       # 5-shot bit-check chunk: c_merge M6
GENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
EXISTING_SCRONTAB = (b"# owner's scrontab (made by hand)\n"
                     b"SHELL=/bin/bash\n"
                     b"\n"
                     b"#SCRON -q cron\n#SCRON -C cron\n#SCRON -A m4135\n#SCRON -t 00:10:00\n#SCRON -J skqd-ci-poll\n"
                     b"#SCRON -o /global/homes/d/digonto/skqd-ci/poll.log\n#SCRON --open-mode=append\n"
                     b"7 * * * * /global/homes/d/digonto/skqd-ci/poll.sh\n"
                     b"\n"
                     b"   # an indented comment, trailing spaces   \n"
                     b"#SCRON -q cron\n#SCRON -A m4135\n#SCRON -t 00:05:00\n"
                     b"0 3 * * 1 $HOME/bin/weekly_cleanup.sh --dry\t--tab\n"
                     b"#DISABLED: 30 2 * * * $HOME/bin/old.sh\n"
                     b"@daily $HOME/bin/daily.sh\n")


def sh(cmd, **kw):
    kw.setdefault("check", True)
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, **kw)


def chunk_rel(k):
    return os.path.join(k[0], k[1], k[2], "c%03d" % k[3])


def fixture_dir(k):
    return os.path.join(FIX, "rejected" if k == BAD else "chunks")


def put_chunk(out, k):
    d = os.path.join(out, k[0], k[1], k[2])
    os.makedirs(d, exist_ok=True)
    for ext in (".npz", ".json"):
        shutil.copy2(os.path.join(fixture_dir(k), chunk_rel(k) + ext), os.path.join(out, chunk_rel(k) + ext))


def part(cell, device, chunks, pid):
    return {"part_id": pid, "cell": cell, "device": device, "tag": "", "engine": "x", "budget_s": 20700,
            "chunks": [[c[2], c[3], 0, 3, 10.0] for c in chunks]}


class Env(object):
    """One test world: fake Slurm, bare 'GitHub' repo, a seed checkout, Perlmutter-like dirs and ~/skqd-auto."""

    def __init__(self):
        self.t = tempfile.mkdtemp(prefix="g_test_")
        self.bin = os.path.join(self.t, "bin")
        os.makedirs(self.bin)
        for n in ("sbatch", "squeue", "sacct", "scancel", "scontrol", "scrontab"):
            os.symlink(os.path.join(TESTS, "fakeslurm", "fakeslurm.py"), os.path.join(self.bin, n))
        self.slurm = os.path.join(self.t, "slurm")
        os.makedirs(self.slurm)
        fakeslurm.D = self.slurm
        self.scratch = os.path.join(self.t, "scratch")
        self.runs = os.path.join(self.scratch, "noisy_cpu_runs")
        self.home = os.path.join(self.t, "home", "skqd-auto")
        os.makedirs(self.runs)
        os.makedirs(self.home)
        self.remote = os.path.join(self.t, "remote.git")
        sh(["git", "init", "--quiet", "--bare", "-b", "master", self.remote])
        self.seed = os.path.join(self.t, "seed")
        sh(["git", "init", "--quiet", "-b", "master", self.seed])
        os.makedirs(os.path.join(self.seed, "noisy_encodings_skqd_v1", "perlmutter", "sbatch"))
        os.makedirs(os.path.join(self.seed, "noisy_encodings_skqd_v1", "perlmutter", "parts"))
        os.makedirs(os.path.join(self.seed, "noisy_encodings_skqd_v1", "perlmutter", "auto"))
        for sb in (SB_NOISY, SB_DUP):
            shutil.copy2(os.path.join(ROOT, sb), os.path.join(self.seed, sb))
        parts = {"tw1.json": part(TW[0], TW[1], [TW], "tw1"),
                 "tw2.json": part(TW[0], TW[1], [TW, (TW[0], TW[1], TW[2], 118)], "tw2"),
                 "df1.json": part(DF[0], DF[1], [DF], "df1"),
                 "bad1.json": part(BAD[0], BAD[1], [BAD], "bad1")}
        for n, d in parts.items():
            with open(os.path.join(self.seed, PARTS, n), "w") as fh:
                json.dump(d, fh)
        self.commit_seed("seed")
        self.sha = sh(["git", "-C", self.seed, "rev-parse", "HEAD"]).stdout.strip()
        self.cfg = {"REPO_URL": self.remote, "WORK": os.path.join(self.scratch, "skqd-auto"), "SCRATCH": self.scratch,
                    "OUT_PREFIX": self.scratch, "RUNS_DIR": self.runs, "ACCOUNT": "m4135", "QOS": "regular",
                    "MAX_NODE_HOURS_24H": "30", "MAX_QUEUED_JOBS": "6", "MAX_WALLTIME": "06:00:00",
                    "MAX_FOLLOWUPS": "4", "ALLOWED_SBATCH_SHA256": " ".join(
                        sh(["sha256sum", os.path.join(ROOT, s)]).stdout.split()[0] for s in (SB_NOISY, SB_DUP))}
        self.write_config()
        self.now = 1796000000.0
        self.env = dict(os.environ, PATH=self.bin + os.pathsep + os.environ["PATH"], FAKESLURM_DIR=self.slurm,
                        USER="tester", SLURM_MEM_PER_CPU="2048", SLURM_JOB_ID="999", **GENV)

    def commit_seed(self, msg):
        sh(["git", "-C", self.seed, "add", "-A"])
        sh(["git", "-C", self.seed, "commit", "--quiet", "--allow-empty", "-m", msg], env=dict(os.environ, **GENV))
        sh(["git", "-C", self.seed, "push", "--quiet", self.remote, "master"])

    def write_config(self, **over):
        self.cfg.update(over)
        with open(os.path.join(self.home, "config"), "w") as fh:
            for k, v in self.cfg.items():
                fh.write('%s="%s"\n' % (k, v))

    def requests(self, reqs):
        with open(os.path.join(self.seed, "noisy_encodings_skqd_v1/perlmutter/auto/requests.json"), "w") as fh:
            json.dump({"schema": "skqd-auto requests v1", "requests": reqs}, fh)
        self.commit_seed("requests")

    def req(self, rid, parts, mode="submit", sbatch=SB_NOISY, runner=RUN_A, out="$SCRATCH/out", **kw):
        r = {"id": rid, "enabled": True, "mode": mode, "commit": self.sha, "runner": runner, "sbatch": sbatch,
             "parts": [PARTS + p for p in parts], "out": out, "walltime": "06:00:00", "max_followups": 2}
        r.update(kw)
        return r

    def cycle(self, dt=1800.0, expect_rc=None):
        self.now += dt
        p = sh(PY_AUTOPILOT + [os.path.join(AUTO, "g_autopilot.py"), "--home", self.home, "--now", str(self.now),
                               "cycle"], env=self.env, check=False)
        if expect_rc is not None and p.returncode != expect_rc:
            raise AssertionError("cycle rc %d\n%s\n%s" % (p.returncode, p.stdout, p.stderr))
        self.last = p
        return p

    def state(self):
        return json.load(open(os.path.join(self.home, "state.json")))

    def status(self):
        return json.loads(sh(["git", "-C", self.remote, "show", "perlmutter-results:status.json"]).stdout)

    def slurm_state(self):
        return fakeslurm.load()

    def sbatches(self):
        return [c[1] for c in self.slurm_state()["calls"] if c[0] == "sbatch"]

    def scancels(self):
        return [c[1] for c in self.slurm_state()["calls"] if c[0] == "scancel"]

    def end_job(self, jid, state="COMPLETED", exit="0:0", hours=1.0, canaries=None):
        fakeslurm.set_job(jid, state=state, exit=exit, start=self.now - hours * 3600, end=self.now,
                          elapsed_s=hours * 3600)
        tel = json.load(open(os.path.join(FIX, "telemetry_twelve.json")))
        if canaries is not None:
            tel["canaries"] = [{"all_identical": c} for c in canaries]
        d = os.path.join(self.runs, str(jid))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "telemetry.json"), "w") as fh:
            json.dump(tel, fh)

    def close(self):
        shutil.rmtree(self.t, ignore_errors=True)


class AutopilotTests(unittest.TestCase):
    def setUp(self):
        self.E = Env()

    def tearDown(self):
        self.E.close()

    def test_submit_pinned_worktree_and_flags(self):
        E = self.E
        E.requests([E.req("tw", ["tw1.json"])])
        E.cycle(expect_rc=0)
        sb = E.sbatches()
        self.assertEqual(len(sb), 1)
        a = sb[0]
        self.assertIn("-A", a)
        self.assertEqual(a[a.index("-A") + 1], "m4135")
        self.assertEqual(a[a.index("-q") + 1], "regular")
        self.assertEqual(a[a.index("-t") + 1], "06:00:00")
        wt = a[a.index("-D") + 1]
        self.assertEqual(sh(["git", "-C", wt, "rev-parse", "HEAD"]).stdout.strip(), E.sha)
        self.assertTrue(wt.startswith(os.path.join(E.scratch, "skqd-auto", "wt")))
        exp = [x for x in a if x.startswith("--export=")][0]
        self.assertEqual(exp, "--export=ALL,PARTS=%s,OUT=%s" % (PARTS + "tw1.json", os.path.join(E.scratch, "out")))
        self.assertEqual(a[-1], os.path.join(wt, SB_NOISY))
        self.assertNotIn("-d", a)
        job = list(E.slurm_state()["jobs"].values())[0]
        self.assertEqual(job["env_has_slurm"], [], "SLURM_* of the scrontab job leaked into sbatch")
        st = E.status()
        self.assertEqual(st["requests"]["tw"]["state"], "queued")
        self.assertEqual(st["requests"]["tw"]["chunks_planned"], 1)
        self.assertEqual(st["requests"]["tw"]["chunks_done"], 0)

    def test_adopt_existing_jobs_no_submission(self):
        E = self.E
        fakeslurm.set_job(62324665, state="RUNNING", reason="None", start=E.now - 600, elapsed_s=600)
        fakeslurm.set_job(62324666, state="PENDING", reason="Dependency", dependency="afterany:62324665")
        fakeslurm.set_job(62335011, state="PENDING", reason="Dependency", name="dupflux-cpu",
                          dependency="afternotok:62335010")
        fakeslurm.set_job(62335010, state="PENDING", reason="Dependency", name="dupflux-cpu")
        E.requests([E.req("tw", ["tw1.json"], mode="adopt", adopt_jobs=[{"jobid": "62324665", "kind": "main"},
                                                                         {"jobid": "62324666", "kind": "main"}]),
                    E.req("df", ["df1.json"], mode="adopt", sbatch=SB_DUP, runner=RUN_E, out="$SCRATCH/outdf",
                          adopt_jobs=[{"jobid": "62335010", "kind": "main"},
                                      {"jobid": "62335011", "kind": "followup_afternotok", "parent": "62335010"}])])
        E.cycle(expect_rc=0)
        self.assertEqual(E.sbatches(), [])
        st = E.status()
        self.assertEqual(st["requests"]["tw"]["job_ids"], ["62324665", "62324666"])
        self.assertEqual(st["requests"]["tw"]["state"], "running")
        self.assertEqual(st["requests"]["df"]["state"], "queued")
        self.assertEqual(st["jobs_queued_or_running"], 4)
        # the chain ends: tw complete -> exported; df's first job ok -> follow-up can never start -> cancelled
        E.end_job(62324665, exit="2:0", state="FAILED")
        fakeslurm.set_job(62324666, state="RUNNING", reason="None", start=E.now)
        E.cycle(expect_rc=0)
        self.assertEqual(E.sbatches(), [], "no follow-up while the adopted chain still has a job")
        put_chunk(os.path.join(E.scratch, "out"), TW)
        put_chunk(os.path.join(E.scratch, "outdf"), DF)
        E.end_job(62324666)
        E.end_job(62335010)
        fakeslurm.set_job(62335011, reason="DependencyNeverSatisfied")
        E.cycle(expect_rc=0)
        self.assertEqual(E.scancels(), [["62335011"]])
        E.cycle(expect_rc=0)
        st = E.status()
        self.assertEqual(st["requests"]["tw"]["state"], "exported")
        self.assertEqual(st["requests"]["tw"]["exit_codes"], [2, 0])
        self.assertEqual(st["requests"]["df"]["state"], "exported")
        self.assertEqual(E.sbatches(), [])

    def test_afterany_chain_and_dependency(self):
        E = self.E
        fakeslurm.set_job(5001, state="RUNNING", reason="None", name="noisy-cpu", start=E.now - 60, elapsed_s=60)
        E.requests([E.req("a", ["tw1.json"]), E.req("b", ["df1.json"], sbatch=SB_DUP, runner=RUN_E,
                                                      out="$SCRATCH/outdf", depends_on="a")])
        E.cycle(expect_rc=0)
        sb = E.sbatches()
        self.assertEqual(len(sb), 1, "b waits for a")
        self.assertEqual(sb[0][sb[0].index("-d") + 1], "afterany:5001", "serialized behind the owner's noisy-cpu job")
        self.assertEqual(E.status()["requests"]["b"]["state"], "waiting_dependency")
        ja = E.state()["requests"]["a"]["jobs"][0]["jobid"]
        fakeslurm.set_job(ja, state="RUNNING", reason="None", start=E.now)
        put_chunk(os.path.join(E.scratch, "out"), TW)
        E.end_job(ja)
        E.cycle(expect_rc=0)
        sb = E.sbatches()
        self.assertEqual(len(sb), 2)
        self.assertEqual(sb[1][sb[1].index("-d") + 1], "afterany:5001")
        st = E.status()
        self.assertEqual(st["requests"]["a"]["state"], "exported")
        self.assertEqual(st["requests"]["b"]["state"], "queued")
        # a third request submitted while b is queued is chained afterany on b (and 5001)
        jb = E.state()["requests"]["b"]["jobs"][0]["jobid"]
        E.requests([E.req("a", ["tw1.json"]), E.req("b", ["df1.json"], sbatch=SB_DUP, runner=RUN_E,
                                                      out="$SCRATCH/outdf", depends_on="a"),
                    E.req("c", ["tw2.json"], out="$SCRATCH/out2")])
        E.cycle(expect_rc=0)
        sb = E.sbatches()
        self.assertEqual(sb[2][sb[2].index("-d") + 1], "afterany:5001:%s" % jb)

    def test_exit2_followups_then_exhausted(self):
        E = self.E
        E.requests([E.req("tw", ["tw2.json"], max_followups=2)])
        E.cycle(expect_rc=0)
        for i in range(3):
            jid = E.state()["requests"]["tw"]["jobs"][-1]["jobid"]
            E.end_job(jid, state="FAILED", exit="2:0")
            E.cycle(expect_rc=0)
        sb = E.sbatches()
        self.assertEqual(len(sb), 3, "main + 2 follow-ups, no third")
        R = E.state()["requests"]["tw"]
        self.assertEqual([j["kind"] for j in R["jobs"]], ["main", "followup", "followup"])
        self.assertEqual(R["phase"], "stopped_followups_exhausted")
        self.assertEqual(E.status()["requests"]["tw"]["exit_codes"], [2, 2, 2])

    def test_exit1_stops_and_cancels_presubmitted_followup(self):
        E = self.E
        E.requests([E.req("tw", ["tw2.json"], followup_mode="presubmit")])
        E.cycle(expect_rc=0)
        j1 = E.state()["requests"]["tw"]["jobs"][0]["jobid"]
        fakeslurm.set_job(j1, state="RUNNING", reason="None", start=E.now)
        E.cycle(expect_rc=0)
        sb = E.sbatches()
        self.assertEqual(len(sb), 2)
        self.assertEqual(sb[1][sb[1].index("-d") + 1], "afternotok:%s" % j1)
        j2 = E.state()["requests"]["tw"]["jobs"][1]["jobid"]
        E.end_job(j1, state="FAILED", exit="1:0")
        fakeslurm.set_job(j2, reason="Dependency")
        E.cycle(expect_rc=0)
        self.assertEqual(E.state()["requests"]["tw"]["phase"], "stopped_failure")
        self.assertEqual(E.scancels(), [[j2]])
        E.cycle(expect_rc=0)
        self.assertEqual(len(E.sbatches()), 2, "nothing submitted after a failure")
        self.assertEqual(E.status()["requests"]["tw"]["state"], "stopped_failure")

    def test_canary_mismatch_stops(self):
        E = self.E
        E.requests([E.req("df", ["df1.json"], sbatch=SB_DUP, runner=RUN_E)])
        E.cycle(expect_rc=0)
        j1 = E.state()["requests"]["df"]["jobs"][0]["jobid"]
        E.end_job(j1, state="FAILED", exit="2:0", canaries=[True, False, True])
        E.cycle(expect_rc=0)
        st = E.status()["requests"]["df"]
        self.assertEqual(st["state"], "stopped_canary")
        self.assertEqual(st["canary_identical"], [True, False, True])
        self.assertEqual(len(E.sbatches()), 1)

    def test_node_hour_cap_refusal(self):
        E = self.E
        E.write_config(MAX_NODE_HOURS_24H="10")
        fakeslurm.set_job(4001, state="COMPLETED", exit="0:0", start=E.now - 6 * 3600, end=E.now, elapsed_s=5 * 3600)
        E.requests([E.req("old", ["tw1.json"], mode="adopt", enabled=False,
                          adopt_jobs=[{"jobid": "4001", "kind": "main"}]),
                    E.req("new", ["df1.json"], sbatch=SB_DUP, runner=RUN_E, out="$SCRATCH/outdf")])
        E.cycle(expect_rc=0)
        self.assertEqual(E.sbatches(), [])
        st = E.status()["requests"]["new"]
        self.assertEqual(st["state"], "deferred")
        self.assertIn("MAX_NODE_HOURS_24H", st["reason"])
        E.write_config(MAX_NODE_HOURS_24H="12")
        E.cycle(expect_rc=0)
        self.assertEqual(len(E.sbatches()), 1, "allowed once the owner raises the limit")

    def test_sbatch_sha_mismatch_refusal(self):
        E = self.E
        E.write_config(ALLOWED_SBATCH_SHA256="0" * 64)
        E.requests([E.req("tw", ["tw1.json"])])
        E.cycle(expect_rc=0)
        self.assertEqual(E.sbatches(), [])
        st = E.status()["requests"]["tw"]
        self.assertEqual(st["state"], "deferred")
        self.assertIn("ALLOWED_SBATCH_SHA256", st["reason"])

    def test_modified_sbatch_in_repo_refused(self):
        E = self.E
        with open(os.path.join(E.seed, SB_NOISY), "a") as fh:
            fh.write("echo extra\n")
        E.commit_seed("edit sbatch")
        E.sha = sh(["git", "-C", E.seed, "rev-parse", "HEAD"]).stdout.strip()
        E.requests([E.req("tw", ["tw1.json"])])
        E.cycle(expect_rc=0)
        self.assertEqual(E.sbatches(), [])
        self.assertIn("is not in ALLOWED_SBATCH_SHA256", E.status()["requests"]["tw"]["reason"])

    def test_max_queued_and_kill_switch(self):
        E = self.E
        E.write_config(MAX_QUEUED_JOBS="1")
        fakeslurm.set_job(4100, state="PENDING")
        E.requests([E.req("old", ["tw1.json"], mode="adopt", enabled=False,
                          adopt_jobs=[{"jobid": "4100", "kind": "main"}]),
                    E.req("new", ["df1.json"], sbatch=SB_DUP, runner=RUN_E, out="$SCRATCH/outdf")])
        E.cycle(expect_rc=0)
        self.assertIn("MAX_QUEUED_JOBS", E.status()["requests"]["new"]["reason"])
        E.write_config(MAX_QUEUED_JOBS="6")
        open(os.path.join(E.home, "STOP"), "w").close()
        E.cycle(expect_rc=0)
        self.assertEqual(E.sbatches(), [])
        st = E.status()
        self.assertTrue(st["kill_switch"])
        self.assertIn("kill switch", st["requests"]["new"]["reason"])
        os.remove(os.path.join(E.home, "STOP"))
        E.cycle(expect_rc=0)
        self.assertEqual(len(E.sbatches()), 1)

    def test_completion_tar_push_to_results_branch_only(self):
        E = self.E
        E.requests([E.req("tw", ["tw2.json"], export_name="tw_out")])
        master0 = sh(["git", "-C", E.remote, "rev-parse", "master"]).stdout.strip()
        E.cycle(expect_rc=0)
        j1 = E.state()["requests"]["tw"]["jobs"][0]["jobid"]
        out = os.path.join(E.scratch, "out")
        put_chunk(out, TW)
        tw118 = (TW[0], TW[1], TW[2], 118)
        d = os.path.join(out, TW[0], TW[1], TW[2])
        shutil.copy2(os.path.join(d, "c119.npz"), os.path.join(d, "c118.npz"))
        shutil.copy2(os.path.join(d, "c119.json"), os.path.join(d, "c118.json"))
        can = os.path.join(out, TW[0], TW[1], "canary", TW[2])                 # must never be exported
        os.makedirs(can)
        shutil.copy2(os.path.join(d, "c119.npz"), os.path.join(can, "c000.npz"))
        E.end_job(j1)
        E.cycle(expect_rc=0)
        self.assertEqual(sh(["git", "-C", E.remote, "rev-parse", "master"]).stdout.strip(), master0)
        files = sh(["git", "-C", E.remote, "ls-tree", "-r", "--name-only", "perlmutter-results"]).stdout.split()
        self.assertIn("requests/tw/0001/manifest.json", files)
        self.assertIn("requests/tw/0001/tw_out.part001.tar.gz", files)
        self.assertIn("requests/tw/0001/telemetry/%s.json" % j1, files)
        self.assertIn("status.json", files)
        blob = subprocess.run(["git", "-C", E.remote, "cat-file", "blob",
                               "perlmutter-results:requests/tw/0001/tw_out.part001.tar.gz"], stdout=subprocess.PIPE,
                              check=True).stdout
        p = os.path.join(E.t, "x.tar.gz")
        open(p, "wb").write(blob)
        names = sorted(tarfile.open(p).getnames())
        self.assertEqual(names, sorted(chunk_rel(k) + e for k in (TW, tw118) for e in (".npz", ".json")))
        man = json.loads(sh(["git", "-C", E.remote, "show", "perlmutter-results:requests/tw/0001/manifest.json"]).stdout)
        self.assertEqual(man["chunks"], 2)
        st = E.status()["requests"]["tw"]
        self.assertEqual((st["state"], st["chunks_done"], st["chunks_planned"]), ("exported", 2, 2))
        n1 = int(sh(["git", "-C", E.remote, "rev-list", "--count", "perlmutter-results"]).stdout)
        E.cycle(expect_rc=0)
        E.cycle(expect_rc=0)
        n3 = int(sh(["git", "-C", E.remote, "rev-list", "--count", "perlmutter-results"]).stdout)
        self.assertEqual(n3, n1 + 2, "status.json pushed every cycle")
        self.assertEqual(sh(["git", "-C", E.remote, "rev-parse", "master"]).stdout.strip(), master0)
        self.assertEqual(len(E.sbatches()), 1)

    def test_split_tarballs(self):
        E = self.E
        E.write_config(MAX_TAR_BYTES="3000")
        E.requests([E.req("tw", ["tw2.json"], export_name="tw_out")])
        E.cycle(expect_rc=0)
        out = os.path.join(E.scratch, "out")
        put_chunk(out, TW)
        d = os.path.join(out, TW[0], TW[1], TW[2])
        shutil.copy2(os.path.join(d, "c119.npz"), os.path.join(d, "c118.npz"))
        shutil.copy2(os.path.join(d, "c119.json"), os.path.join(d, "c118.json"))
        E.end_job(E.state()["requests"]["tw"]["jobs"][0]["jobid"])
        E.cycle(expect_rc=0)
        man = json.loads(sh(["git", "-C", E.remote, "show", "perlmutter-results:requests/tw/0001/manifest.json"]).stdout)
        self.assertEqual([f["chunks"] for f in man["files"]], [1, 1])

    def test_invalid_request_and_lock(self):
        E = self.E
        r = E.req("tw", ["tw1.json"])
        r["commit"] = E.sha[:8]
        E.requests([r])
        E.cycle(expect_rc=1)
        self.assertEqual(E.status()["requests"]["tw"]["state"], "invalid")
        self.assertEqual(E.sbatches(), [])
        os.mkdir(os.path.join(E.home, "lock.d"))
        p = E.cycle()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("another cycle is running", p.stderr + p.stdout)


class RealRequestFileTests(unittest.TestCase):
    def test_real_requests_validate_and_count(self):
        """perlmutter/auto/requests.json: valid, pinned to a commit that holds every part and sbatch file, sbatch
        files equal to today's (so the installer's allowlist covers them), planned chunk counts as in the run
        sheets."""
        sys.path.insert(0, AUTO)
        import g_autopilot as G
        cfg = dict(G.DEFAULTS, SCRATCH="/pscratch/sd/d/digonto", OUT_PREFIX="/pscratch/sd/d/digonto")
        reqs = json.load(open(os.path.join(AUTO, "requests.json")))["requests"]
        want = {"twelve_m7_2x4_helios_1": 3777, "dupflux_2x4": 2380, "twelve_m7_2x4_helios_1_optional": 1542}
        got = {}
        for r in reqs:
            G.validate_request(cfg, r)
            keys = set()
            for p in r["parts"]:
                d = json.loads(sh(["git", "-C", ROOT, "show", "%s:%s" % (r["commit"], p)]).stdout)
                self.assertEqual(d.get("tag", ""), "")
                keys |= {(d["cell"], d["device"], c[0], int(c[1])) for c in d["chunks"]}
            got[r["id"]] = len(keys)
            sb = sh(["git", "-C", ROOT, "show", "%s:%s" % (r["commit"], r["sbatch"])]).stdout
            self.assertEqual(sb, open(os.path.join(ROOT, r["sbatch"])).read())
            self.assertIn(r["runner"], sb)
        self.assertEqual(got, want)
        by = {r["id"]: r for r in reqs}
        self.assertFalse(by["twelve_m7_2x4_helios_1_optional"]["enabled"])
        self.assertEqual(by["twelve_m7_2x4_helios_1_optional"]["depends_on"], "twelve_m7_2x4_helios_1")
        self.assertEqual([j["jobid"] for j in by["twelve_m7_2x4_helios_1"]["adopt_jobs"]],
                         ["62324665", "62324666", "62324668", "62324669"])
        self.assertEqual([j["jobid"] for j in by["dupflux_2x4"]["adopt_jobs"]], ["62335010", "62335011"])


class ScrontabTests(unittest.TestCase):
    def setUp(self):
        self.E = Env()
        self.f = os.path.join(self.E.slurm, "scrontab")
        with open(self.f, "wb") as fh:
            fh.write(EXISTING_SCRONTAB)
        self.ienv = dict(self.E.env, SCRATCH=self.E.scratch, SKQD_AUTO_HOME=self.E.home, PYTHON=PY_AUTOPILOT[0])
        os.remove(os.path.join(self.E.home, "config"))

    def tearDown(self):
        self.E.close()

    def install(self, *args, **env):
        return sh(["bash", os.path.join(AUTO, "install_autopilot.sh")] + list(args),
                  env=dict(self.ienv, **env), check=False)

    def cur(self):
        return open(self.f, "rb").read()

    @staticmethod
    def strip(b):
        out, inside = [], False
        for line in b.splitlines(True):
            if line.rstrip(b"\n") == b"# >>> skqd-auto >>>":
                inside = True
            if not inside:
                out.append(line)
            if line.rstrip(b"\n") == b"# <<< skqd-auto <<<":
                inside = False
        return b"".join(out)

    def test_install_reinstall_uninstall_byte_identical(self):
        p = self.install()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        one = self.cur()
        self.assertTrue(one.startswith(EXISTING_SCRONTAB))
        self.assertEqual(self.strip(one), EXISTING_SCRONTAB)
        self.assertIn(b"#SCRON -J skqd-auto-poll", one)
        self.assertIn(b"13,43 * * * * " + self.E.home.encode() + b"/g_autopilot.sh", one)
        self.assertIn("verified", p.stdout)
        with open(os.path.join(self.E.home, "config"), "a") as fh:
            fh.write("MAX_NODE_HOURS_24H=99\n")
        p = self.install()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.cur(), one, "re-install is idempotent")
        self.assertIn("MAX_NODE_HOURS_24H=99", open(os.path.join(self.E.home, "config")).read(), "config kept")
        p = self.install("--uninstall")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.cur(), EXISTING_SCRONTAB)
        backups = sorted(os.listdir(os.path.join(self.E.home, "backup")))
        self.assertGreaterEqual(len(backups), 2)
        self.assertEqual(open(os.path.join(self.E.home, "backup", backups[0]), "rb").read(), EXISTING_SCRONTAB)
        for f in ("g_autopilot.py", "g_autopilot.sh", "g_scron.py"):
            self.assertTrue(os.path.exists(os.path.join(self.E.home, f)))

    def test_block_in_the_middle_is_replaced_in_place(self):
        self.install()
        one = self.cur()
        moved = one[len(EXISTING_SCRONTAB):] + EXISTING_SCRONTAB          # owner moved our block to the top
        open(self.f, "wb").write(moved)
        p = self.install()
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.cur(), moved)
        self.install("--uninstall")
        self.assertEqual(self.cur(), EXISTING_SCRONTAB)

    def test_failing_list_writes_nothing(self):
        p = self.install(FAKESCRON_FAIL_LIST="1")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("nothing was written", p.stderr)
        self.assertEqual(self.cur(), EXISTING_SCRONTAB)
        self.assertEqual(self.E.slurm_state()["scrontab_writes"], 0)

    def test_dry_run_writes_nothing(self):
        p = self.install("--dry-run")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("dry run: nothing written", p.stdout)
        self.assertIn("+# >>> skqd-auto >>>", p.stdout)
        self.assertEqual(self.cur(), EXISTING_SCRONTAB)
        self.assertEqual(self.E.slurm_state()["scrontab_writes"], 0)
        self.assertFalse(os.path.exists(os.path.join(self.E.home, "config")))
        self.assertFalse(os.path.exists(os.path.join(self.E.home, "backup")))
        self.install()
        p = self.install("--uninstall", "--dry-run")
        self.assertIn("-# >>> skqd-auto >>>", p.stdout)
        self.assertNotEqual(self.cur(), EXISTING_SCRONTAB)

    def test_unexpected_rewrite_is_restored(self):
        p = self.install(FAKESCRON_MANGLE="once")
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("verification failed", p.stderr)
        self.assertIn("byte-identical to the backup again", p.stderr)
        self.assertEqual(self.cur(), EXISTING_SCRONTAB)
        self.E.slurm_state()
        p = self.install(FAKESCRON_MANGLE="1")                         # the restore is rewritten too: say so
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("restore it by hand", p.stderr)

    def test_dangling_scron_or_unparseable_aborts(self):
        open(self.f, "wb").write(EXISTING_SCRONTAB + b"#SCRON -q cron\n")
        p = self.install()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("ends with #SCRON", p.stderr)
        open(self.f, "wb").write(EXISTING_SCRONTAB + b"this is not cron\n")
        p = self.install()
        self.assertNotEqual(p.returncode, 0)
        open(self.f, "wb").write(EXISTING_SCRONTAB[:-1])                    # no final newline
        p = self.install()
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(self.E.slurm_state()["scrontab_writes"], 0)


def make_sandbox_study(t):
    """t/sandbox: the repo with every entry symlinked, except the trees c_merge / g_fetch write to, which are real
    (empty) directories: noisy_encodings_skqd_v1/{results/campaign/samples, results/d/samples, results/g,
    perlmutter/merge_log}."""
    root = os.path.join(t, "sandbox")
    os.makedirs(root)

    def mirror(src, dst, keep_real):
        os.makedirs(dst, exist_ok=True)
        for n in os.listdir(src):
            if n in keep_real:
                sub = keep_real[n]
                if sub is None:
                    os.makedirs(os.path.join(dst, n), exist_ok=True)
                else:
                    mirror(os.path.join(src, n), os.path.join(dst, n), sub)
            else:
                os.symlink(os.path.join(src, n), os.path.join(dst, n))
    mirror(ROOT, root, {"noisy_encodings_skqd_v1": {
        "results": {"campaign": {"samples": None}, "d": {"samples": None}, "g": None},
        "perlmutter": {"merge_log": None}, "tests_g": None}})
    for d in ("results/campaign/samples", "results/d/samples", "results/g"):
        os.makedirs(os.path.join(root, "noisy_encodings_skqd_v1", d), exist_ok=True)
    return os.path.join(root, "noisy_encodings_skqd_v1")


@unittest.skipUnless(os.path.exists(PY_DESKTOP), "desktop python with numpy not found: %s" % PY_DESKTOP)
class DesktopFetchTests(unittest.TestCase):
    def setUp(self):
        self.E = Env()
        self.study = make_sandbox_study(self.E.t)
        self.desk = os.path.join(self.E.t, "desktop")
        sh(["git", "clone", "--quiet", self.E.remote, self.desk])
        self.real = [os.path.join(STUDY, "results", "d", "samples", chunk_rel(TW) + ".npz"),
                     os.path.join(STUDY, "results", "campaign", "samples", chunk_rel(DF) + ".npz"),
                     os.path.join(STUDY, "results", "campaign", "samples", chunk_rel(BAD) + ".npz")]
        self.real_before = [(os.path.exists(p), os.path.getmtime(p) if os.path.exists(p) else None) for p in self.real]

    def tearDown(self):
        after = [(os.path.exists(p), os.path.getmtime(p) if os.path.exists(p) else None) for p in self.real]
        self.assertEqual(after, self.real_before, "the real results tree was touched")
        self.E.close()

    def run_export(self, rid, parts, keys, out):
        E = self.E
        E.requests([E.req(rid, parts, out=out, export_name=rid + "_out")])
        E.cycle(expect_rc=0)
        for k in keys:
            put_chunk(os.path.join(E.scratch, out.replace("$SCRATCH/", "")), k)
        E.end_job(E.state()["requests"][rid]["jobs"][0]["jobid"])
        E.cycle(expect_rc=0)
        self.assertEqual(E.status()["requests"][rid]["state"], "exported")

    def fetch(self, *extra):
        return sh([PY_DESKTOP, os.path.join(STUDY, "scripts", "g_fetch.py"), "--repo", self.desk, "--study",
                   self.study, "--python", PY_DESKTOP, "--no-notify"] + list(extra), check=False)

    def log(self):
        return [json.loads(l) for l in open(os.path.join(self.study, "results", "g", "fetch_log.jsonl"))]

    def test_fetch_dry_run_then_apply_and_hook(self):
        g = os.path.join(self.study, "results", "g")
        os.makedirs(g, exist_ok=True)
        marker = os.path.join(self.E.t, "hook_ran")
        json.dump({"after_merge": [["touch", marker + "_{request}_{seq}"]]}, open(os.path.join(g, "hooks.json"), "w"))
        head0 = sh(["git", "-C", self.desk, "rev-parse", "HEAD"]).stdout
        self.run_export("both", ["tw1.json", "df1.json"], [TW, DF], "$SCRATCH/out")
        p = self.fetch()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        rec = [r for r in self.log() if r.get("event") == "export"][-1]
        self.assertEqual(rec["outcome"], "applied")
        self.assertEqual(rec["dry_run"]["counts"]["would_copy"], 2)
        self.assertEqual(rec["apply"]["counts"]["copied"], 2)
        self.assertTrue(os.path.exists(os.path.join(self.study, "results", "d", "samples", chunk_rel(TW) + ".npz")))
        self.assertTrue(os.path.exists(os.path.join(self.study, "results", "campaign", "samples",
                                                    chunk_rel(DF) + ".npz")))
        self.assertTrue(os.path.exists(marker + "_both_0001"))
        self.assertIn("merged both/0001", open(os.path.join(g, "notify.log")).read())
        self.assertTrue(os.path.exists(os.path.join(g, "perlmutter_status.json")))
        # the desktop repo: working tree clean, HEAD and master unchanged, nothing committed
        self.assertEqual(sh(["git", "-C", self.desk, "rev-parse", "HEAD"]).stdout, head0)
        self.assertEqual(sh(["git", "-C", self.desk, "status", "--porcelain"]).stdout, "")
        self.assertEqual(sh(["git", "-C", self.desk, "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip(), "master")
        # second run: nothing new
        n = len(self.log())
        self.assertEqual(self.fetch().returncode, 0)
        self.assertEqual(len([r for r in self.log()[n:] if r.get("event") == "export"]), 0)

    def test_rejected_tarball_is_not_applied(self):
        self.run_export("bad", ["bad1.json"], [BAD], "$SCRATCH/outbad")
        p = self.fetch()
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        rec = [r for r in self.log() if r.get("event") == "export"][-1]
        self.assertEqual(rec["outcome"], "held")
        self.assertEqual(rec["dry_run"]["counts"]["rejected"], 1)
        self.assertNotIn("apply", rec)
        self.assertFalse(os.path.exists(os.path.join(self.study, "results", "campaign", "samples",
                                                     chunk_rel(BAD) + ".npz")))
        self.assertTrue(os.path.exists(os.path.join(self.study, "results", "g", "HOLD")))
        self.assertFalse(os.path.isdir(os.path.join(self.study, "perlmutter", "merge_log")) and
                         os.listdir(os.path.join(self.study, "perlmutter", "merge_log")))
        p = self.fetch()
        self.assertEqual(p.returncode, 2)
        self.assertEqual(self.log()[-1]["event"], "skip")


if __name__ == "__main__":
    unittest.main(verbosity=2)

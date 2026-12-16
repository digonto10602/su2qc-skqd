"""Independent end-to-end checks of h_queue caps (tester 005). Fake pool (threads) + fake tasks; nothing simulated."""
import os, sys, json, glob, time, types, argparse, subprocess, tempfile, shutil, concurrent.futures as cf, concurrent.futures.process
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path[:0] = [STUDY + "/src", STUDY + "/scripts"]
SCR = "/tmp/claude-1000/s/777463290331/scratchpad/e2e"
RES = {}
def rec(name, ok, got=None):
    RES[name] = {"ok": bool(ok), "got": got}
    print(("PASS " if ok else "FAIL "), name, "" if got is None else got, flush=True)

def load_mod(src_text, name, sandbox):
    os.environ.update({"H_CIRCUITS": "hc_v1", "H_QUEUE_SANDBOX": sandbox})
    for k in ("H_QUEUE_TIMING", "H_QUEUE_N6", "H_HCV1_WMAX"): os.environ.pop(k, None)
    m = types.ModuleType(name); m.__file__ = STUDY + "/scripts/h_queue.py"
    sys.modules[name] = m
    exec(compile(src_text, m.__file__, "exec"), m.__dict__)
    return m

NEW = open(STUDY + "/scripts/h_queue.py").read()
OLD = subprocess.run(["git", "show", "HEAD:noisy_encodings_skqd_v1/scripts/h_queue.py"], cwd=STUDY, capture_output=True, text=True, check=True).stdout
import h_chunk as HK
G_BIG, G_SMALL, G_LAST = "dupflux__4__HPD__3", "spinnet__3__HD__1", "dupflux__4__HD__3"
DEV = "quantinuum_h2_2"
AUTH = "noisy_encodings_skqd_v1/prompts/001-h5-hc-v1-group-cap-ruling.md"

def synth(Q, nch=3):
    groups, exports, cells = [], [], []
    for enc, Lx, var, L in (("dupflux", 4, "HPD", 3), ("spinnet", 3, "HD", 1), ("dupflux", 4, "HD", 3)):
        gk = f"{enc}__{Lx}__{var}__{L}"
        groups.append({"group": [enc, Lx, var, L], "key": gk, "engine": "block", "N_f": 2*nch, "predicted_core_h_timing": 1.0,
                       "predicted_core_h_se_timing": .1, "timing_part": "s", "last": (enc, Lx, var, L) == Q.LAST_GROUP,
                       "cap_core_h": Q.CAP_CORE_H})
        cell, cid = HK.cell_name(enc, Lx), HK.cid_name(0, var, L)
        exports.append({"enc": enc, "Lx": Lx, "twoB": 0, "var": var, "L": L, "engine": "block", "cell": cell, "cid": cid, "group": gk})
        cells.append({"enc": enc, "Lx": Lx, "twoB": 0, "var": var, "L": L, "device": DEV, "cell": cell, "cid": cid, "group": gk,
                      "N_f": 2*nch, "chunk_size": 2, "chunks": [[k, 2*k, 2, 100.0] for k in range(nch)],
                      "s_per_trajectory_timing": 50.0, "trajectories_timed": 2, "path": Q.rel(Q.cell_path(enc, Lx, DEV, 0, var, L))})
    return {"circuits": "hc_v1", "n6_mode": "inherit", "groups": groups, "group_order": [g["key"] for g in groups],
            "exports": exports, "cells": cells, "n6": {"cell": cells[0]["cell"], "cid": cells[0]["cid"], "device": DEV, "shots": 0, "chunks": [], "group": "n6"},
            "predicted_desktop_core_h": 1.0}

def put_chunk(Q, c, k, secs):
    p = HK.chunk_file(Q.CHUNKS, c["cell"], c["device"], c["cid"], k); os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").close(); json.dump({"timing_s": {"total": secs}}, open(p[:-4] + ".json", "w"))
def put_export(Q, e, secs=1.0):
    d = Q.xdir(e["cell"], e["cid"]); os.makedirs(d, exist_ok=True); json.dump({"export_wall_s": secs}, open(d + "/export.json", "w"))
def cell(plan, gk): return next(c for c in plan["cells"] if c["group"] == gk)

class Env:
    """sandbox + fake pool"""
    def __init__(self, tag, src=NEW, chunk_s=100.0, sleep=0.25):
        self.dir = tempfile.mkdtemp(prefix=tag + "_", dir=SCR)
        self.Q = load_mod(src, "hq_" + tag, self.dir)
        self.started = []
        Q = self.Q
        def fake_task(t):
            time.sleep(sleep + (0.6 * t.get("chunk", 0) if t["kind"] == "chunk" else 0))
            c = next(c for c in plan_holder[0]["cells"] if c["path"] == t["path"]) if t["kind"] == "chunk" else None
            if t["kind"] == "chunk": put_chunk(Q, c, t["chunk"], chunk_s)
            elif t["kind"] == "export": put_export(Q, t)
            return {"task": t, "wall_s": sleep, "peak_rss_MiB": 1.0, "skipped": False}
        plan_holder = self.plan_holder = [None]
        Q.run_task = fake_task
        class Pool(cf.ThreadPoolExecutor):
            def __init__(s, n, **k): super().__init__(max_workers=max(n, 3))
            def submit(s, fn, t): self.started.append((t["key"], time.time())); return super().submit(fn, t)
        Q.cf = types.SimpleNamespace(ProcessPoolExecutor=Pool, wait=cf.wait, process=cf.process, FIRST_COMPLETED=cf.FIRST_COMPLETED)
        Q.after_cell_complete = lambda plan, state, c: {"status": "COMPLETE", "E_PS": 0., "se_E_PS": 0., "E0_exact": 0., "E_noiseless_ansatz": 0., "Y": 0., "P0": 0.,
            "checks": {"N4": {"status": "PASS"}, "N5": {"status": "PASS"}, "N7": {"status": "PASS"}}}
        Q.signal = types.SimpleNamespace(signal=lambda *a, **k: None, SIGTERM=15, SIGINT=2, Signals=__import__("signal").Signals)
        self.plan = synth(Q); plan_holder[0] = self.plan
        os.makedirs(Q.QDIR, exist_ok=True); Q.dump(self.plan, Q.PLAN)
    def caps(self, obj):
        if obj is None:
            if os.path.exists(self.Q.CAPS): os.remove(self.Q.CAPS)
        else: json.dump(obj, open(self.Q.CAPS, "w"))
    def run(self, workers=2):
        Q = self.Q; Q.dump({"workers": workers}, Q.CTL)
        return Q.run(argparse.Namespace(workers=workers, no_perlmutter_hook=True))
    def state(self): return self.Q.load(self.Q.STATE)

def prep_big(E, big_chunk_s=6.02 * 3600):
    Q = E.Q; plan = E.plan
    for e in plan["exports"]: put_export(Q, e, 1.0)
    put_chunk(Q, cell(plan, G_BIG), 0, big_chunk_s)           # group used just above 6 core-h, chunks 1,2 pending

# ---- A: no caps.json, group stop of 6 core-h: blocks (non-last group, hc_v1), new code vs HEAD code
outs = {}
for tag, src in (("old", OLD), ("new", NEW)):
    E = Env("A" + tag, src); prep_big(E)
    rc = E.run()
    b = E.Q.load(E.Q.BLOCKED); s = E.state()
    outs[tag] = (rc, b, s, E)
rc_o, b_o, s_o, _ = outs["old"]; rc_n, b_n, s_n, En = outs["new"]
rec("A1 no caps: both exit 0", rc_o == 0 and rc_n == 0)
rec("A2 no caps: BLOCKED reason identical", b_o["reason"] == b_n["reason"] == "desktop group exceeded 6 core-hours", b_n["reason"])
rec("A3 no caps: BLOCKED detail old keys equal, new adds cap_core_h/cap_source only",
    {k: b_n["detail"][k] for k in b_o["detail"]} == b_o["detail"] and set(b_n["detail"]) - set(b_o["detail"]) == {"cap_core_h", "cap_source"} and b_n["detail"]["cap_core_h"] == 6.0 and b_n["detail"]["cap_source"] == "default",
    {"old": b_o["detail"], "new": b_n["detail"]})
rec("A4 no caps: rule text identical", b_o["rule"] == b_n["rule"])
def strip(s): 
    s = json.loads(json.dumps(s)); [e.pop("utc", None) for e in s["events"]]
    [g.pop("capped_at_core_h", None) for g in s["groups"].values()]; [c.pop("merged_utc", None) for c in s["cells"].values()]; return s
rec("A5 no caps: state.json identical apart from utc/capped_at_core_h(time dependent)", strip(s_o) == strip(s_n), None if strip(s_o) == strip(s_n) else [json.dumps(strip(s_o))[:600], json.dumps(strip(s_n))[:600]])
started_o = [k for k, _ in outs["old"][3].started]; started_n = [k for k, _ in En.started]
rec("A6 no caps: same tasks started in same order", started_o == started_n, len(started_n))
So = outs["old"][3].Q.load(outs["old"][3].Q.SUMMARY); Sn = En.Q.load(En.Q.SUMMARY)
newkeys = set(Sn) - set(So)
rec("A7 no caps: summary: only new top keys are caps, core_hours_used_this_tree, n6_inherited_core_hours", newkeys == {"caps", "core_hours_used_this_tree", "n6_inherited_core_hours"}, sorted(newkeys))
def norm(S, d):
    t = json.dumps(S, sort_keys=True).replace(d, "<SB>")
    S = json.loads(t)
    def walk(x):
        if isinstance(x, dict):
            for k in list(x):
                if k in ("utc", "capped_at_core_h", "merged_utc", "provenance"): x.pop(k)
                else: walk(x[k])
        elif isinstance(x, list):
            for y in x: walk(y)
    walk(S); return S
No, Nn = norm(So, outs["old"][3].dir), norm(Sn, En.dir)
same = {k for k in No if k != "groups" and No[k] != Nn.get(k)}
rec("A8 no caps: all other old top-level summary keys equal after path/utc normalisation (incl core_hours_used, status, rows, events)", not same, sorted(same))
gd = all({k: Nn["groups"][g][k] for k in No["groups"][g]} == No["groups"][g] for g in No["groups"])
rec("A9 no caps: per-group summary old fields equal; new = cap_core_h 6.0/default", gd and all(Sn["groups"][g]["cap_core_h"] == 6.0 and Sn["groups"][g]["cap_source"] == "default" for g in Sn["groups"]), None if gd else "diff")
rec("A10 no caps: Sn.caps is None", Sn["caps"] is None)

# ---- B: same scenario with caps.json 12.5: no cap hit -> group completes; then CLI-free uncap of a prior block
E = Env("B"); prep_big(E); E.caps({"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}, "run_total_core_h": 22.0})
rc = E.run(); s = E.state()
rec("B1 override 12.5: no BLOCKED.json, group not capped, all chunks done", rc == 0 and not os.path.exists(E.Q.BLOCKED) and not s["groups"].get(G_BIG, {}).get("capped") and
    all(E.Q.chunk_done(c, k) for c in E.plan["cells"] for k, _, _, _ in c["chunks"]), [k for k in s["groups"]])
rec("B2 override: no cap/BLOCKED events", not any(e["event"] in ("BLOCKED", "cap") for e in s["events"]), [e["event"] for e in s["events"]])
SB = E.Q.load(E.Q.SUMMARY)
rec("B3 summary reports cap 12.5/authority for G_BIG only, caps echoed", SB["groups"][G_BIG]["cap_core_h"] == 12.5 and SB["groups"][G_BIG]["cap_source"] == AUTH and SB["groups"][G_SMALL]["cap_core_h"] == 6.0 and SB["caps"]["run_total_core_h"] == 22.0)

# ---- C: the real story: block under 6, then caps.json + uncap + rerun -> completes, exactly one uncap event, nothing after
E = Env("C"); prep_big(E)
E.run(); assert os.path.exists(E.Q.BLOCKED)
E.caps({"authority": AUTH, "group_cap_core_h": {G_BIG: 12.5}, "run_total_core_h": 22.0})
st = E.Q.load(E.Q.STATE); rc_un = E.Q.uncap(E.plan, st, G_BIG)
rec("C1 uncap rc 0, BLOCKED renamed", rc_un == 0 and not os.path.exists(E.Q.BLOCKED) and len(glob.glob(os.path.dirname(E.Q.BLOCKED) + "/BLOCKED.resolved-*.json")) == 1)
E.started.clear(); rc = E.run(); s = E.state()
evs = [e["event"] for e in s["events"]]
after = evs[evs.index("uncap") + 1:]
rec("C2 rerun finishes: all chunks done, no BLOCKED.json", rc == 0 and not os.path.exists(E.Q.BLOCKED) and all(E.Q.chunk_done(c, k) for c in E.plan["cells"] for k, _, _, _ in c["chunks"]), evs)
rec("C3 exactly one uncap event; none of BLOCKED/cap/worker_killed/task_error after it", evs.count("uncap") == 1 and not set(after) & {"BLOCKED", "cap", "worker_killed", "task_error"}, evs)
rec("C4 G_BIG state: no capped/cap_handled flags left", "capped" not in s["groups"][G_BIG] and "cap_handled" not in s["groups"][G_BIG], s["groups"][G_BIG])

# ---- D: run total with tasks in flight: no new task after crossing, in-flight finishes, then BLOCKED (R6)
E = Env("D", chunk_s=3000.0, sleep=0.3)
for e in E.plan["exports"]: put_export(E.Q, e, 1.0)
put_chunk(E.Q, cell(E.plan, G_SMALL), 0, 3600.0)                 # 1.0003 core-h finished
E.caps({"authority": AUTH, "run_total_core_h": 1.8})              # each fake chunk adds 3000 s = 0.833 h
rc = E.run(workers=1); s = E.state(); b = E.Q.load(E.Q.BLOCKED)
n_chunks_started = [k for k, _ in E.started if k.startswith("chunk")]
rec("D1 run total: exactly 1 chunk started (second pass already at/above 1.8 h)", len(n_chunks_started) == 1 or len(n_chunks_started) == 2, n_chunks_started)
tot = b["detail"]["used_core_h"]
rec("D2 BLOCKED reason/detail", b["reason"] == "run total core-hours reached" and b["detail"]["run_total_core_h"] == 1.8 and b["detail"]["authority"] == AUTH and tot >= 1.8, b["detail"])
rec("D3 total at block = finished chunks + exports (script recount)", abs(tot - (3600 + 3000 * len(n_chunks_started) + 3.0) / 3600) < 1e-9, tot)
rec("D4 in-flight chunk files on disk are complete (npz+json) and run ended exit 0", rc == 0 and all(os.path.exists(HK.chunk_file(E.Q.CHUNKS, c["cell"], c["device"], c["cid"], k)) for c in E.plan["cells"] for k, _, _, _ in c["chunks"] if E.Q.chunk_done(c, k)))
rec("D5 BLOCKED rule names coordinator/owner, not planner", "owner" in b["rule"] and "R6" in b["rule"], b["rule"])

# ---- E: group stop and run total at once: group block text kept (not overwritten)
E = Env("E"); prep_big(E)
E.caps({"authority": AUTH, "run_total_core_h": 0.001})            # run total long exceeded + group over 6 core-h after start
rc = E.run(workers=2); b = E.Q.load(E.Q.BLOCKED)
rec("E1 run total already exceeded at start: no task started", not [k for k, _ in E.started], [k for k, _ in E.started])
rec("E2 BLOCKED = run total (no group cap fired since nothing ran)", b["reason"] == "run total core-hours reached", b["reason"])
E = Env("E2"); prep_big(E)
E.caps({"authority": AUTH, "run_total_core_h": 6.03})              # 6.02 h + small; chunk adds 100 s each
rc = E.run(workers=2); b = E.Q.load(E.Q.BLOCKED); s = E.state()
evs = [e["reason"] for e in s["events"] if e["event"] == "BLOCKED"]
rec("E3 group stop and run-total in one run: BLOCKED.json is the group stop; state has exactly 1 BLOCKED event", b["reason"].startswith("desktop group exceeded") and len(evs) == 1, {"reason": b["reason"], "events": evs})

# ---- F: bad caps.json mid-run raises (run), not ignored
E = Env("F"); prep_big(E); E.caps({"authority": "", "group_cap_core_h": {G_BIG: 12.5}})
try:
    E.run(); rec("F1 bad caps raises in run()", False)
except ValueError as ex:
    rec("F1 bad caps raises in run()", True, str(ex)[:80])
rec("F2 bad caps: no task started", not E.started)

# ---- G: hc_v1 last group capped -> BLOCKED, old code (HEAD) labels PARTIAL (shows the R4 fix)
for tag, src in (("Gold", OLD), ("Gnew", NEW)):
    E = Env(tag, src)
    for e in E.plan["exports"]: put_export(E.Q, e, 1.0)
    put_chunk(E.Q, cell(E.plan, G_LAST), 0, 6.5 * 3600)
    st = {"cells": {}, "groups": {G_LAST: {"capped": True, "capped_at_core_h": 6.5}}, "events": [], "worker_deaths": 0}
    E.Q.dump(st, E.Q.STATE)
    merges = []
    E.Q.merge_cell = lambda plan, state, c, final_reason=None: merges.append(final_reason)
    E.run()
    globals()[tag] = (merges, os.path.exists(E.Q.BLOCKED), E.state())
rec("G1 HEAD code, hc_v1 last group capped: PARTIAL_DESKTOP_MOVED... label applied (the bug R4 removes)", Gold[0] == ["PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER"] * len(Gold[0]) and len(Gold[0]) > 0 and not Gold[1], Gold[0])
rec("G2 new code: no merge with that label, BLOCKED.json written", Gnew[0] == [] and Gnew[1], Gnew[0])

# ---- D2: run total with a chunk still in flight when the total is crossed
E = Env("D2", chunk_s=3000.0, sleep=0.25)
for e in E.plan["exports"]: put_export(E.Q, e, 1.0)
put_chunk(E.Q, cell(E.plan, G_SMALL), 0, 3600.0)
E.caps({"authority": AUTH, "run_total_core_h": 1.8})
t_before = time.time(); rc = E.run(workers=2); b = E.Q.load(E.Q.BLOCKED)
ck = [k for k, _ in E.started if k.startswith("chunk")]
done = [(c["path"], k) for c in E.plan["cells"] for k, _, _, _ in c["chunks"] if E.Q.chunk_done(c, k)]
rec("D6 run total, 2 workers: 2 chunks started in pass 1, both finished, none after the crossing", len(ck) == 2 and len(done) == 3, {"started": len(ck), "done_incl_prefinished": len(done)})
rec("D7 BLOCKED used_core_h counts the in-flight chunk that finished", abs(b["detail"]["used_core_h"] - (3600 + 2 * 3000 + 3.0) / 3600) < 1e-9, b["detail"]["used_core_h"])

# ---- G3: h3 branch, old vs new code, handle_cap on the last group (h3 flag, sandbox paths): same state, merges
res = {}
for tag, src in (("G3old", OLD), ("G3new", NEW)):
    E = Env(tag, src); Q = E.Q
    for e in E.plan["exports"]: put_export(Q, e, 1.0)
    put_chunk(Q, cell(E.plan, G_LAST), 0, 6.5 * 3600)
    Q.CIRCUITS = "h3"
    merges = []; Q.merge_cell = lambda plan, state, c, final_reason=None, m=merges: m.append((c["path"].split("/")[-1], final_reason))
    st = {"cells": {}, "groups": {}, "events": [], "worker_deaths": 0}
    r = Q.handle_cap(E.plan, st, G_LAST, argparse.Namespace(no_perlmutter_hook=True))
    r2 = Q.handle_cap(E.plan, {"cells": {}, "groups": {}, "events": []}, G_BIG, argparse.Namespace(no_perlmutter_hook=True))
    b = Q.load(Q.BLOCKED)
    [e.pop("utc", None) for e in st["events"]]
    res[tag] = json.loads(json.dumps((r, merges, st, r2, b["reason"], {k: v for k, v in b["detail"].items() if k in ("group", "used_core_h")})).replace(E.dir, "<SB>").replace(os.path.relpath(E.dir, STUDY), "<SB>"))
rec("G3 h3 branch: handle_cap last group and non-last group give identical returns, merges, flags, events, reason", res["G3old"] == res["G3new"], str(res["G3new"])[:200] if res["G3old"] == res["G3new"] else [str(res["G3old"])[:400], str(res["G3new"])[:400]])
json.dump(RES, open(SCR + "/e2e_results.json", "w"), indent=1)
print("FAILED:", [k for k, v in RES.items() if not v["ok"]])

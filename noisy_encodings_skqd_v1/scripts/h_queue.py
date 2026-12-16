"""Workstream H, step H5: desktop noisy runs of the VQE circuits, chunked and resumable.

Plan in force: notes/PLAN-H-vqe.md, section 4 (estimator, N4-N7), section 5 (desktop rules), H5 row of section 6.
Owner decision D4: ideal measurement of the hop / plaquette sets -> every noisy number is OPTIMISTIC FOR VQE.
Coordinator placement (2026-12-02): every cell of results/h/noisy/timing.json with where = desktop runs here; the group
dupflux 2x4 HD L=3 runs LAST and is stopped at 6 core-hours (then flagged and its remaining chunks are added to the
Perlmutter package by scripts/h_perlmutter.py remaining); dupflux 2x4 HPD L=2, L=3 are H6 (Perlmutter).

Words.  group = (encoding, lattice, variant, L), one row of timing.json; cell = group x sector x device, one output file
results/h/noisy/cells/<encoding>/<lattice>/<device>/<sector>_<variant>_L<L>.json; chunk = a block of faulty
trajectories of one cell, src/h_chunk.run_chunk (seed rule there), file
results/h/noisy/chunks/h_vqe_<enc>_2x<Lx>/<device>/B<B>_<variant>_L<L>/cNNN.npz (+ .json).

Phases (one queue, resumable: a finished export / chunk is never redone):
  export  src/h_chunk.export_circuit per (encoding, lattice, sector, variant, L) at the H2 noiseless optimum;
  chunks  N_f faulty trajectories per cell (h_noisy.N_F = plan section 4), split into chunks of about TARGET_CHUNK_S
          predicted desktop seconds (prediction = timing.json's s per trajectory of that sector and device);
  N4      after a cell's chunks: bootstrap standard error of E_PS; above N4_TOL -> N_f more trajectories once
          (same chunk size, chunk indices continue), then FLAGGED if still above;
  N6      28800 shots (results/f/physics_E.json plan_total_shots, H2-2 B=0) of dupflux 2x3 H2-2 B=0 HPD L=2, shot-based
          (src/h_chunk.run_shot_chunk), compared with that cell's E_PS within 3 sigma_shot(28800);
  merge   per cell (stratified estimator h_noisy.stratified, bootstrap seed recorded; sigma_shot; N4, N5, N7) and
          results/h/noisy/h5_summary.json (status PASS when every desktop cell is present with N4, N5, N7 PASS or
          flagged and N6 PASS).
Escalation (plan section 6): N6 fails, a desktop group other than the coordinator's last one exceeds 6 core-hours, or a
worker is killed twice (memory cap) -> results/h/BLOCKED.json, the queue stops.

Control (no pkill): results/h/noisy/queue/STOP (touch it: no new task is started, running tasks finish, then exit);
results/h/noisy/queue/ctl.json {"workers": N} (read every loop: at most N tasks in flight, N <= --workers).

Launch (desktop rule: cores 13-17, one thread per process, capped user scope):
  systemd-run --user --scope --unit=skqd-h5 -p MemoryMax=8G -p MemorySwapMax=0 -p OOMPolicy=continue \\
     taskset -c 13-17 python -u scripts/h_queue.py run --workers 5 >> results/h/logs/h5_queue.log 2>&1
  python scripts/h_queue.py status | merge | stop

Circuit source (`--circuits h3|hc_v1`, default h3; plan notes/PLAN-HC-vqe-compression.md section 6, owner decision
2026-12-14).  h3: everything above, unchanged (same paths, same calls).  hc_v1: the frozen compressed circuits
(src/h_hcv1.py), a separate tree that never touches the h3 files:
  exports  results/h/export_hc_v1/   (h_hcv1.export_circuit; the h_chunk export format, so h_chunk.run_chunk runs it)
  queue, chunks, cells, h5_summary.json, BLOCKED.json   under results/h/noisy_hc_v1/
  timing   --timing PATH (default results/h/noisy_hc_v1/timing.json = scripts/h_noisy_eval.py --circuits hc_v1; HC9
           may write results/hc/frozen/timing.json with H_NOISY_OUTD=results/hc/frozen and pass that path here)
  N6       `--n6 inherit` (default for hc_v1): plan section 6 keeps the estimator checks (N1-N3, N6) on H3; the summary
           reads results/h/noisy/n6.json (read-only) and records its path; `--n6 run` runs N6 on the hc_v1 circuit.
  the Perlmutter hook of the last group is off (scripts/h_perlmutter.py packages h3 exports only).
The choice reaches the spawned workers through the environment (H_CIRCUITS, H_QUEUE_TIMING, H_QUEUE_N6, H_HCV1_WMAX);
a plan.json written for one source refuses to run under another.  H_QUEUE_SANDBOX=<dir> (hc_v1 only; tests and smoke
runs) puts the hc_v1 queue and export trees under <dir>.

Group stops and run total (prompts/001-h5-hc-v1-group-cap-ruling.md, rulings R2-R4, R6): the control file
<queue>/caps.json, read and validated in every loop pass like ctl.json (absent = the 6 core-hour default for every group,
no run-total stop; a bad file raises):
  {"authority": "<who/which prompt>", "group_cap_core_h": {"<group key>": 12.5}, "run_total_core_h": 22.0}
  group_cap_core_h  per-group stop replacing CAP_CORE_H (keys must be group keys of plan.json);
  run_total_core_h  sum over groups of the finished chunk + export seconds plus the running seconds of the tasks in
                    flight; at or above it no new task is started, the running ones finish, then BLOCKED.json.
  python scripts/h_queue.py uncap --group <key>   clears the stop of a capped group when caps.json gives it a stop
                    above its used core-hours (event "uncap" in state.json; BLOCKED.json of that group is renamed
                    BLOCKED.resolved-<UTC stamp>.json).
Under any circuit source other than h3 a capped last group blocks like every other group (ruling R4): its cells are
never labelled as moved to Perlmutter, because the Perlmutter hook is off there.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
CIRCUITS_CHOICES = ("h3", "hc_v1")
H3_NOISY = os.path.join(STUDY, "results", "h", "noisy")


def _configure():
    """Module paths from the environment (H_CIRCUITS default h3, H_QUEUE_TIMING, H_QUEUE_N6, H_HCV1_WMAX); h3 gives
    exactly the paths of before."""
    global CIRCUITS, WMAX, N6_MODE, NOISY, TMP, QDIR, PLAN, STATE, CTL, STOPF, CHUNKS, CELLS, SUMMARY, N6_JSON
    global BLOCKED, TIMING, EXPORT, CAPS, _CAPS
    CIRCUITS = os.environ.get("H_CIRCUITS", "h3")
    if CIRCUITS not in CIRCUITS_CHOICES:
        raise ValueError(f"H_CIRCUITS={CIRCUITS!r} not in {CIRCUITS_CHOICES}")
    WMAX = int(os.environ["H_HCV1_WMAX"]) if os.environ.get("H_HCV1_WMAX") else None
    NOISY = H3_NOISY if CIRCUITS == "h3" else os.path.join(STUDY, "results", "h", "noisy_" + CIRCUITS)
    N6_MODE = os.environ.get("H_QUEUE_N6") or ("run" if CIRCUITS == "h3" else "inherit")
    if N6_MODE not in ("run", "inherit") or (CIRCUITS == "h3" and N6_MODE != "run"):
        raise ValueError(f"N6 mode {N6_MODE!r} with circuits {CIRCUITS}")
    TMP = os.path.join(NOISY, "tmp")
    os.makedirs(TMP, exist_ok=True)
    os.environ["TMPDIR"] = TMP                      # c2x4's private cache dir (h_circuits) and mp files go here
    import tempfile
    tempfile.tempdir = None
    QDIR = os.path.join(NOISY, "queue")
    PLAN = os.path.join(QDIR, "plan.json")
    STATE = os.path.join(QDIR, "state.json")
    CTL = os.path.join(QDIR, "ctl.json")
    STOPF = os.path.join(QDIR, "STOP")
    CAPS = os.path.join(QDIR, "caps.json")
    _CAPS = None                                     # content of CAPS at its last read (load_caps), None = absent
    CHUNKS = os.path.join(NOISY, "chunks")
    CELLS = os.path.join(NOISY, "cells")
    SUMMARY = os.path.join(NOISY, "h5_summary.json")
    N6_JSON = os.path.join(NOISY, "n6.json")
    BLOCKED = (os.path.join(STUDY, "results", "h", "BLOCKED.json") if CIRCUITS == "h3"
               else os.path.join(NOISY, "BLOCKED.json"))
    TIMING = os.environ.get("H_QUEUE_TIMING") or os.path.join(NOISY, "timing.json")
    if CIRCUITS == "h3" and os.path.abspath(TIMING) != os.path.join(H3_NOISY, "timing.json"):
        raise ValueError("--timing applies to --circuits hc_v1 only")
    EXPORT = os.path.join(STUDY, "results", "h", "export") if CIRCUITS == "h3" else \
        os.path.join(STUDY, "results", "h", "export_" + CIRCUITS)
    sandbox = os.environ.get("H_QUEUE_SANDBOX")      # tests / smoke runs only: relocate the hc_v1 trees
    if sandbox:
        if CIRCUITS == "h3":
            raise ValueError("H_QUEUE_SANDBOX applies to --circuits hc_v1 only")
        NOISY, EXPORT = os.path.join(sandbox, "noisy_" + CIRCUITS), os.path.join(sandbox, "export_" + CIRCUITS)
        os.makedirs(os.path.join(NOISY, "tmp"), exist_ok=True)
        TMP = os.path.join(NOISY, "tmp")
        os.environ["TMPDIR"] = TMP
        QDIR, CHUNKS, CELLS = (os.path.join(NOISY, x) for x in ("queue", "chunks", "cells"))
        PLAN, STATE, CTL, STOPF = (os.path.join(QDIR, x) for x in ("plan.json", "state.json", "ctl.json", "STOP"))
        CAPS = os.path.join(QDIR, "caps.json")
        SUMMARY, N6_JSON, BLOCKED = (os.path.join(NOISY, x) for x in ("h5_summary.json", "n6.json", "BLOCKED.json"))
        TIMING = os.environ.get("H_QUEUE_TIMING") or os.path.join(NOISY, "timing.json")


_configure()

import argparse  # noqa: E402
import concurrent.futures as cf  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import multiprocessing as mp  # noqa: E402
import signal  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402

sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import h_chunk as HK  # noqa: E402

if os.path.abspath(os.path.join(STUDY, "results", "h", "export")) != os.path.abspath(HK.EXPORT_ROOT):
    raise AssertionError("h3 export root differs from h_chunk.EXPORT_ROOT")

DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
TARGET_CHUNK_S = 300.0                               # predicted desktop seconds per chunk (resumability granularity)
INIT_S = 5.0                                         # per-chunk allowance: export load + engine init (timing.json <= 4 s)
CAP_CORE_H = 6.0                                     # plan section 6 escalation / coordinator rule for the last group
N4_TOL = {3: 0.05, 4: 0.2}                           # plan section 4, N4: se(E_PS) <= 0.05 (2x3), <= 0.2 (2x4)
N5_SIGMA = 3.0                                       # N5: E_PS >= E0 - 3 se
N6_SIGMA = 3.0                                       # N6: within 3 sigma_shot
N6_CELL = ("dupflux", 3, 0, "HPD", 2, "quantinuum_h2_2")   # plan section 4: the shot-based cross-check cell
N6_CHUNK_SHOTS = 1200
LAST_GROUP = ("dupflux", 4, "HD", 3)                 # coordinator: runs last, stopped at 6 core-hours
SKQD_CELL = {("dupflux", 3): "dupflux_classA_2x3", ("dupflux", 4): "dupflux_classA_v2_2x4",
             ("spinnet", 3): "spinnet_m7_2x3", ("spinnet", 4): "spinnet_m7_2x4"}   # N7: SKQD sample metadata


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def rel(p):
    return os.path.relpath(p, STUDY)


def dump(obj, path):
    import h_ansatz as HA
    HA.dump(obj, path)


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path) as fh:
        return json.load(fh)


def gkey(g):
    return f"{g[0]}__{g[1]}__{g[2]}__{g[3]}"


def cell_path(enc, Lx, dev, twoB, var, L):
    return os.path.join(CELLS, enc, f"2x{Lx}", dev, f"B{twoB // 2}_{var}_L{L}.json")


# ------------------------------------------------------------------------------------------------ caps (control file)
CAPS_KEYS = ("authority", "group_cap_core_h", "run_total_core_h")


def _positive_finite(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        raise ValueError(f"{CAPS}: {what} must be a finite positive number, got {v!r}")
    return float(v)


def load_caps(plan):
    """Read and validate CAPS (every call; a bad file raises, nothing is ignored).  Returns its content, or None when
    the file is absent (then every group has the default CAP_CORE_H and there is no run-total stop).  The result is
    also kept for cap_of / cap_source."""
    global _CAPS
    if not os.path.exists(CAPS):
        _CAPS = None
        return None
    with open(CAPS) as fh:
        raw = json.load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"{CAPS}: a JSON object is required")
    extra = sorted(set(raw) - set(CAPS_KEYS))
    if extra:
        raise ValueError(f"{CAPS}: unknown keys {extra} (allowed {list(CAPS_KEYS)})")
    if not isinstance(raw.get("authority"), str) or not raw["authority"].strip():
        raise ValueError(f"{CAPS}: 'authority' must be a non-empty string")
    gc = raw.get("group_cap_core_h", {})
    if not isinstance(gc, dict):
        raise ValueError(f"{CAPS}: 'group_cap_core_h' must be an object")
    keys = {g["key"] for g in plan["groups"]}
    for k, v in gc.items():
        if k not in keys:
            raise ValueError(f"{CAPS}: group_cap_core_h key {k!r} is not a group of {PLAN}")
        _positive_finite(v, f"group_cap_core_h[{k!r}]")
    if "run_total_core_h" in raw:
        _positive_finite(raw["run_total_core_h"], "run_total_core_h")
    _CAPS = raw
    return raw


def cap_of(plan_group_key):
    """Core-hour stop of a group: the caps.json override if present (as of the last load_caps), else CAP_CORE_H."""
    if _CAPS is not None and plan_group_key in _CAPS.get("group_cap_core_h", {}):
        return float(_CAPS["group_cap_core_h"][plan_group_key])
    return CAP_CORE_H


def cap_source(plan_group_key):
    """"default" or the authority string of caps.json (as of the last load_caps)."""
    if _CAPS is not None and plan_group_key in _CAPS.get("group_cap_core_h", {}):
        return _CAPS["authority"]
    return "default"


# ------------------------------------------------------------------------------------------------ plan
def make_plan():
    """Frozen once (queue/plan.json): groups, cells, chunk partition, predictions, task order."""
    import h_noisy as HN
    T = load(TIMING)
    groups, exports, cells = [], [], []
    for c in T["cells"]:
        if c["where"] != "desktop":
            continue
        enc, Lx, var, L = c["encoding"], int(c["lattice"][2:]), c["variant"], int(c["L"])
        g = (enc, Lx, var, L)
        part = load(os.path.join(STUDY, c["part"].replace(f"__{c['engine']}.json", f"__{c['engine_chosen']}.json")))
        subs = {(s["twoB"], s["device"]): s for s in part["subs"]}
        nf = HN.N_F[(enc, Lx)][L]
        groups.append({"group": list(g), "key": gkey(g), "engine": c["engine_chosen"], "N_f": nf,
                       "predicted_core_h_timing": c["predicted_core_h"],
                       "predicted_core_h_se_timing": c["predicted_core_h_se"], "timing_part": c["part"],
                       "last": g == LAST_GROUP, "cap_core_h": CAP_CORE_H})
        for twoB in (0, 2):
            exports.append({"enc": enc, "Lx": Lx, "twoB": twoB, "var": var, "L": L, "engine": c["engine_chosen"],
                            "cell": HK.cell_name(enc, Lx), "cid": HK.cid_name(twoB, var, L), "group": gkey(g)})
            for dev in DEVICES:
                s = subs[(twoB, dev)]
                spt = float(s["s_per_trajectory"])
                nch = max(1, math.ceil(nf * spt / TARGET_CHUNK_S))
                size = math.ceil(nf / nch)
                ch = []
                start = 0
                k = 0
                while start < nf:
                    n = min(size, nf - start)
                    ch.append([k, start, n, n * spt + INIT_S])
                    start += n
                    k += 1
                cells.append({"enc": enc, "Lx": Lx, "twoB": twoB, "var": var, "L": L, "device": dev,
                              "cell": HK.cell_name(enc, Lx), "cid": HK.cid_name(twoB, var, L), "group": gkey(g),
                              "N_f": nf, "chunk_size": size, "chunks": ch, "s_per_trajectory_timing": spt,
                              "trajectories_timed": s["trajectories_timed"],
                              "path": rel(cell_path(enc, Lx, dev, twoB, var, L))})
    # N6
    enc, Lx, twoB, var, L, dev = N6_CELL
    N, key = HN.skqd_plan_shots(dev, twoB)
    if N6_MODE == "inherit":                         # hc_v1: N6 stays on H3 (no N6 chunk is planned here)
        N = 0
        n6sub = {"group": "n6"}
    else:
        n6sub = next(c for c in cells if (c["enc"], c["Lx"], c["twoB"], c["var"], c["L"], c["device"]) == N6_CELL)
        p0 = load(os.path.join(os.path.dirname(TIMING), "parts", f"timing__{enc}__{Lx}__{var}__{L}__fast.json"))
        P0 = next(s["P0"] for s in p0["subs"] if s["twoB"] == twoB and s["device"] == dev)
    n6 = {"cell": HK.cell_name(enc, Lx), "cid": HK.cid_name(twoB, var, L), "device": dev, "shots": N,
          "shots_source": f"results/f/physics_E.json datasets[{key}].plan_total_shots", "chunk_shots": N6_CHUNK_SHOTS,
          "chunks": [], "group": n6sub["group"]}
    if N6_MODE == "inherit":
        n6.update({"mode": "inherit", "shots_source": "none: N6 inherited from results/h/noisy/n6.json"})
    start = 0
    k = 0
    while start < N:
        n = min(N6_CHUNK_SHOTS, N - start)
        n6["chunks"].append([k, start, n, n * (1 - P0) * n6sub["s_per_trajectory_timing"] + INIT_S])
        start += n
        k += 1

    # order: 2x3 groups (L ascending), then N6, then 2x4 groups (largest predicted first), the last group at the end
    def gorder(gr):
        enc, Lx, var, L = gr["group"]
        if gr["last"]:
            return (3, 0, 0)
        if Lx == 3:
            return (0, L, 0 if var == "HPD" else 1)
        return (2, -gr["predicted_core_h_timing"], 0)
    groups.sort(key=gorder)
    extra = {} if CIRCUITS == "h3" else {"circuits": CIRCUITS, "n6_mode": N6_MODE, "hc_v1_wmax": WMAX,
                                          "export_root": rel(EXPORT)}
    return {**extra, "what": "H5 queue plan (frozen at first run; a rerun reads it)", "label": HK.LABEL,
            "target_chunk_s": TARGET_CHUNK_S, "init_s_allowance": INIT_S, "cap_core_h_per_group": CAP_CORE_H,
            "N4_tol": {f"2x{k}": v for k, v in N4_TOL.items()}, "N6_cell": list(N6_CELL), "last_group": list(LAST_GROUP),
            "groups": groups, "group_order": [g["key"] for g in groups], "exports": exports, "cells": cells, "n6": n6,
            "predicted_desktop_core_h": (sum(ch[3] for c in cells for ch in c["chunks"])
                                         + sum(ch[3] for ch in n6["chunks"])) / 3600,
            "timing_source": rel(TIMING), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


# ------------------------------------------------------------------------------------------------ worker
def run_task(task):
    """Worker entry (spawned process, one task)."""
    t0 = time.time()
    kind = task["kind"]
    if kind == "export":
        if CIRCUITS == "h3":
            r = HK.export_circuit(task["enc"], task["Lx"], task["twoB"], task["var"], task["L"], engine=task["engine"])
        else:
            import h_hcv1 as HV
            r = HV.export_circuit(task["enc"], task["Lx"], task["twoB"], task["var"], task["L"], circuits=CIRCUITS,
                                  root=EXPORT, engine=task["engine"], wmax=WMAX)
        return {"task": task, "wall_s": time.time() - t0, "peak_rss_MiB": HK.peak_rss_mib(),
                "export_wall_s": r.get("export_wall_s")}
    if kind == "chunk":
        m = HK.run_chunk(task["cell"], task["device"], task["cid"], task["chunk"], task["start"], task["n"], CHUNKS,
                         **_xroot())
    elif kind == "n6":
        m = HK.run_shot_chunk(task["cell"], task["device"], task["cid"], task["chunk"], task["start"], task["n"],
                              CHUNKS, tag="n6", **_xroot())
    else:
        raise ValueError(kind)
    return {"task": task, "wall_s": time.time() - t0, "peak_rss_MiB": HK.peak_rss_mib(),
            "skipped": m is None}


def _xroot():
    """Export root keyword for h_chunk (none for h3: the calls of before)."""
    return {} if CIRCUITS == "h3" else {"export_root": EXPORT}


def xdir(cell, cid):
    return HK.export_dir(cell, cid, EXPORT)


# ------------------------------------------------------------------------------------------------ bookkeeping
def chunk_done(c, k, tag=""):
    return os.path.exists(HK.chunk_file(CHUNKS, c["cell"], c["device"], c["cid"], k, tag))


def chunk_meta(c, k, tag=""):
    return load(HK.chunk_file(CHUNKS, c["cell"], c["device"], c["cid"], k, tag)[:-4] + ".json")


_TOTAL = {}


def chunk_total_s(c, k):
    """Wall seconds of a finished chunk (memoised: the chunk JSON never changes once its .npz exists)."""
    key = (c["cell"], c["device"], c["cid"], k)
    if key not in _TOTAL:
        _TOTAL[key] = float(chunk_meta(c, k)["timing_s"]["total"])
    return _TOTAL[key]


def export_done(e):
    return os.path.exists(os.path.join(xdir(e["cell"], e["cid"]), "export.json"))


def cell_chunks(c, state):
    """Chunk list of a cell including the N4 extension (if granted)."""
    out = list(c["chunks"])
    if state["cells"].get(c["path"], {}).get("extended"):
        size = c["chunk_size"]
        k0 = len(c["chunks"])
        start = c["N_f"]
        spt = c["s_per_trajectory_timing"]
        for j in range(len(c["chunks"])):
            n = c["chunks"][j][2]
            out.append([k0 + j, start, n, n * spt + INIT_S])
            start += n
        if start != 2 * c["N_f"] or size <= 0:
            raise AssertionError("N4 extension partition")
    return out


def group_used_s(plan, state, gk):
    s = 0.0
    for c in plan["cells"]:
        if c["group"] != gk:
            continue
        for k, _, _, _ in cell_chunks(c, state):
            if chunk_done(c, k):
                s += chunk_total_s(c, k)
    for e in plan["exports"]:
        if e["group"] == gk and export_done(e):
            s += load(os.path.join(xdir(e["cell"], e["cid"]), "export.json"))["export_wall_s"]
    return s


# ------------------------------------------------------------------------------------------------ merge
def merge_cell(plan, state, c, final_reason=None):
    import h_ansatz as HA
    import h_noisy as HN
    chs = cell_chunks(c, state)
    done = [k for k, _, _, _ in chs if chunk_done(c, k)]
    if not done:
        return None
    metas = [chunk_meta(c, k) for k in done]
    zs = [np.load(HK.chunk_file(CHUNKS, c["cell"], c["device"], c["cid"], k)) for k in done]
    cat = lambda key: np.concatenate([z[key] for z in zs])
    P0s = {m["P0"] for m in metas}
    cleans = {json.dumps(m["clean"]) for m in metas}
    if len(P0s) != 1 or len(cleans) != 1:
        raise AssertionError(f"{c['path']}: chunks disagree on P0 {P0s} or on the clean state")
    P0 = P0s.pop()
    clean = metas[0]["clean"]
    bseed = HN.seed_of("H5_bootstrap", c["cell"], c["device"], c["cid"], len(done))
    S = HN.stratified(P0, clean, cat("w"), cat("e"), cat("a"), cat("b"), seed=bseed)
    exp = load(os.path.join(xdir(c["cell"], c["cid"]), "export.json"))
    E0 = exp["E0"]
    nfl = S["N_f"]
    complete = len(done) == len(chs)
    se = S.get("se_E_PS")
    tol = N4_TOL[c["Lx"]]
    st = state["cells"].setdefault(c["path"], {})
    n4 = {"rule": f"bootstrap se(E_PS) <= {tol} (2x{c['Lx']}); if not, "
                  "double N_f once and flag the cell", "tolerance": tol, "se_E_PS": se,
          "N_f_planned": c["N_f"], "N_f_used": nfl, "doubled": bool(st.get("extended"))}
    if se is None:
        n4["status"] = "INCOMPLETE"
    elif se <= tol:
        n4["status"] = "PASS"
    else:
        n4["status"] = "FLAGGED" if st.get("extended") else ("FAIL_PENDING_DOUBLING" if complete else "INCOMPLETE")
    n5 = {"rule": "E_PS >= E0 - 3 se(E_PS)", "E0": E0, "E_PS": S["E_PS"], "se_E_PS": se,
          "margin_in_se": (None if not se else (S["E_PS"] - E0) / se),
          "status": ("PASS" if se is not None and S["E_PS"] >= E0 - N5_SIGMA * se else
                     ("INCOMPLETE" if se is None else "FAIL"))}
    sha_skqd, src = HN.skqd_noise_sha(c["device"], SKQD_CELL[(c["enc"], c["Lx"])])
    sha_here = {m["noise_spec_sha256"] for m in metas}
    n7 = {"rule": "noise spec sha256 of every chunk == the one in the SKQD sample metadata of the same device "
                  "(campaign cell %s)" % SKQD_CELL[(c["enc"], c["Lx"])],
          "chunks_sha256": sorted(sha_here), "skqd_sample_sha256": sha_skqd, "skqd_sample_file": src,
          "status": "PASS" if sha_skqd is not None and sha_here == {sha_skqd} else "FAIL"}
    N_plan, key = (HN.skqd_plan_shots(c["device"], c["twoB"]) if c["Lx"] == 3 else (None, None))
    sig_coef = HN.sigma_shot(S["set_var"], S["Y"], 1)            # sigma_shot(N) = coef / sqrt(N)
    used = sum(m["timing_s"]["total"] for m in metas)
    nfaults = cat("nf")
    out = {
        "what": "H5 noisy VQE cell: stratified post-selected exact expectation per trajectory (PLAN-H-vqe.md section 4)",
        "label": HK.LABEL, "optimistic_for_vqe": True,
        "encoding": c["enc"], "lattice": f"2x{c['Lx']}", "device": c["device"], "sector": f"B={c['twoB'] // 2}",
        "variant": c["var"], "mode": "tied", "L": c["L"], "engine": exp["engine"],
        "cell": c["cell"], "cid": c["cid"], "status": ("COMPLETE" if complete else
                                                        (final_reason or "PARTIAL")),
        "chunks_done": len(done), "chunks_planned": len(chs),
        "E0_exact": E0, "E_noiseless_ansatz": exp["E_ansatz"], "E_noiseless_minus_E0": exp["E_ansatz"] - E0,
        "angles_source": exp["angles"]["source"], "n_2q": exp["circuit"]["n_2q"], "n_gates": exp["n_gates"],
        "n_wires": exp["n_wires"], "P0": P0, "N_f": nfl,
        "Y": S["Y"], "se_Y": S.get("se_Y"), "E_PS": S["E_PS"], "se_E_PS": se,
        "E_PS_minus_E0": S["E_PS"] - E0, "E_clean": S["E_clean"], "mean_w_faulty": S["mean_w_faulty"],
        "clean_share_of_kept": P0 * S["w_clean"] / S["Y"],
        "estimator": {k: v for k, v in S.items() if k not in ("set_mean", "set_var")},
        "sets": exp["sets"], "set_mean": S["set_mean"], "set_var": S["set_var"],
        "sigma_shot": {"rule": "sqrt(sum_s sigma_s^2 / ((N / n_sets) Y)) (PLAN section 4): shot noise of ONE energy "
                               "evaluation with N shots", "coef_sqrtN": sig_coef,
                       "N_skqd_plan": N_plan, "N_source": (None if key is None else
                                                           f"results/f/physics_E.json datasets[{key}].plan_total_shots"),
                       "at_skqd_plan_shots": None if N_plan is None else HN.sigma_shot(S["set_var"], S["Y"], N_plan),
                       "note": None if N_plan is not None else "no 2x4 SKQD plan in results/f (owner decision D7)"},
        "checks": {"N4": n4, "N5": n5, "N7": n7},
        "faults_per_trajectory_mean": float(nfaults.mean()) if len(nfaults) else None,
        "support_mean": float(cat("support").mean()) if nfl else None,
        "prune_bound_max": float(max(m["prune_bound_max"] for m in metas)),
        "chunks": [{"chunk": m["chunk"], "start": m["start"], "trajectories": m["shots"], "seed": m["seed_simulator"],
                    "wall_s": m["timing_s"]["total"], "s_per_trajectory": m["timing_s"]["per_shot"],
                    "peak_rss_MiB": m["peak_rss_MiB"], "host": m["host"]} for m in metas],
        "seed_rule": metas[0]["seed_rule"], "bootstrap_seed": bseed, "nboot": S["nboot"],
        "noise_spec": {"file": metas[0]["noise_spec_file"], "sha256": metas[0]["noise_spec_sha256"]},
        "export": {"dir": rel(xdir(c["cell"], c["cid"])), "files_sha256": exp["files"]},
        "core_hours_chunks": used / 3600, "s_per_trajectory_measured": (sum(m["timing_s"]["simulate"] for m in metas)
                                                                       / max(nfl, 1)),
        "s_per_trajectory_timing": c["s_per_trajectory_timing"],
        "peak_rss_MiB_max": max(m["peak_rss_MiB"] for m in metas),
        "flags": st.get("flags", []),
        "provenance": HA.provenance(cores_note="chunks ran in the skqd-h5 scope, taskset 13-17, one thread each")}
    if CIRCUITS != "h3":
        out.update({"circuits": CIRCUITS, "frozen": exp["frozen"], "block_rule": exp["block_rule"],
                    "n_blocks": exp["n_blocks"]})
        out["provenance"] = HA.provenance(cores_note="chunk workers' cores: see each chunk's host; queue cores here")
    dump(out, cell_path(c["enc"], c["Lx"], c["device"], c["twoB"], c["var"], c["L"]))
    return out


def merge_n6(plan, state):
    import h_ansatz as HA
    import h_noisy as HN
    if N6_MODE == "inherit":
        return None
    n6 = plan["n6"]
    c6 = {"cell": n6["cell"], "device": n6["device"], "cid": n6["cid"]}
    done = [k for k, _, _, _ in n6["chunks"] if chunk_done(c6, k, "n6")]
    enc, Lx, twoB, var, L, dev = N6_CELL
    strat_path = cell_path(enc, Lx, dev, twoB, var, L)      # fixed here: `var` (variant) is not reused below
    strat = load(strat_path)
    if len(done) < len(n6["chunks"]) or strat is None or strat["status"] != "COMPLETE":
        return None
    metas = [chunk_meta(c6, k, "n6") for k in done]
    zs = [np.load(HK.chunk_file(CHUNKS, n6["cell"], n6["device"], n6["cid"], k, "n6")) for k in done]
    cat = lambda key: np.concatenate([z[key] for z in zs])
    setk, kept, val, faulty = cat("set"), cat("kept"), cat("value"), cat("faulty")
    nS = metas[0]["n_sets"]
    per = []
    E = 0.0
    var_sum = 0.0
    for s in range(nS):
        m = (setk == s)
        mk = m & kept
        v = val[mk]
        mean = float(v.mean())
        var_s = float(v.var(ddof=1))                         # was `var`, which shadowed the variant name
        per.append({"set": metas[0]["sets"][s], "shots": int(m.sum()), "kept": int(mk.sum()),
                    "kept_fraction": float(mk.sum() / m.sum()), "mean": mean, "var": var_s,
                    "stratified_set_mean": strat["set_mean"][s], "stratified_set_var": strat["set_var"][s]})
        E += mean
        var_sum += var_s / mk.sum()
    N = int(len(setk))
    sig = HN.sigma_shot(strat["set_var"], strat["Y"], N)
    d = E - strat["E_PS"]
    out = {"what": "H5 check N6: shot-based cross-check of the stratified estimator (PLAN-H-vqe.md section 4)",
           "label": HK.LABEL, "cell": dict(zip(("encoding", "Lx", "twoB", "variant", "L", "device"), N6_CELL)),
           "shots": N, "shots_source": n6["shots_source"], "fault_free_shots": int((~faulty).sum()),
           "P0": metas[0]["P0"], "fault_free_fraction": float((~faulty).mean()),
           "per_set": per, "E_shot": E, "se_E_shot_empirical": math.sqrt(var_sum),
           "kept_fraction_all_sets": float(kept.mean()),
           "E_PS_stratified": strat["E_PS"], "se_E_PS_stratified": strat["se_E_PS"],
           "sigma_shot_at_N": sig, "difference": d, "z_sigma_shot": d / sig,
           "z_combined_info": d / math.sqrt(sig ** 2 + strat["se_E_PS"] ** 2),
           "tolerance": f"|E_shot - E_PS| <= {N6_SIGMA} sigma_shot(N) (sigma_shot from the stratified cell's set "
                        "variances and Y)",
           "status": "PASS" if abs(d) <= N6_SIGMA * sig else "FAIL",
           "diag_set_rule": metas[0]["diag_rule"], "other_sets_rule": metas[0]["other_sets_rule"],
           "readout_p10_p01": metas[0]["readout_p10_p01"],
           "chunks": [{"chunk": m["chunk"], "start": m["start"], "shots": m["shots"], "seed": m["seed_simulator"],
                       "seed_readout": m["seed_readout"], "wall_s": m["timing_s"]["total"]} for m in metas],
           "core_hours": sum(m["timing_s"]["total"] for m in metas) / 3600,
           "stratified_cell": rel(strat_path),
           "provenance": HA.provenance()}
    dump(out, N6_JSON)
    return out


def write_summary(plan, state, t_run=None):
    import h_ansatz as HA
    rows = []
    for c in plan["cells"]:
        r = load(os.path.join(STUDY, c["path"]))
        rows.append({"cell": c["path"], "group": c["group"], "status": None if r is None else r["status"],
                     "E_PS": None if r is None else r["E_PS"], "se_E_PS": None if r is None else r["se_E_PS"],
                     "E0": None if r is None else r["E0_exact"],
                     "E_PS_minus_E0": None if r is None else r["E_PS_minus_E0"],
                     "E_noiseless_minus_E0": None if r is None else r["E_noiseless_minus_E0"],
                     "Y": None if r is None else r["Y"], "P0": None if r is None else r["P0"],
                     "N_f": None if r is None else r["N_f"], "n_2q": None if r is None else r["n_2q"],
                     "sigma_shot_at_skqd_plan_shots": None if r is None else r["sigma_shot"]["at_skqd_plan_shots"],
                     "N4": None if r is None else r["checks"]["N4"]["status"],
                     "N5": None if r is None else r["checks"]["N5"]["status"],
                     "N7": None if r is None else r["checks"]["N7"]["status"],
                     "flags": state["cells"].get(c["path"], {}).get("flags", []),
                     "core_hours": None if r is None else r["core_hours_chunks"]})

    def ok(r):
        """Done-check of one cell: complete with N4 PASS or FLAGGED (after doubling), N5 PASS, N7 PASS; or stopped
        on the desktop by the coordinator's cap and flagged (moved to Perlmutter) with N5, N7 not FAIL."""
        if r["status"] == "COMPLETE":
            return r["N4"] in ("PASS", "FLAGGED") and r["N5"] == "PASS" and r["N7"] == "PASS"
        if r["status"] == "PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER" and r["flags"]:
            return r["N5"] != "FAIL" and r["N7"] != "FAIL"
        return False
    n6 = load(N6_JSON) if N6_MODE == "run" else load(os.path.join(H3_NOISY, "n6.json"))
    caps = load_caps(plan)
    groups = {}
    for g in plan["groups"]:
        groups[g["key"]] = {"used_core_h": group_used_s(plan, state, g["key"]) / 3600,
                            "predicted_core_h_timing": g["predicted_core_h_timing"],
                            "cap_core_h": cap_of(g["key"]), "cap_source": cap_source(g["key"]),
                            "state": state["groups"].get(g["key"], {})}
    all_ok = all(ok(r) for r in rows)
    status = "PASS" if all_ok and n6 is not None and n6["status"] == "PASS" else (
        "FAIL" if (n6 is not None and n6["status"] == "FAIL") or any(r["N5"] == "FAIL" or r["N7"] == "FAIL"
                                                                     for r in rows) else "INCOMPLETE")
    S = {"what": "H5 summary: desktop noisy VQE cells (PLAN-H-vqe.md section 4; H5 row of section 6)",
         "label": HK.LABEL, "done_check": "every desktop cell present with N4, N5, N7 PASS or flagged, and N6 PASS",
         "status": status, "cells_total": len(rows), "cells_ok": sum(ok(r) for r in rows),
         "cells_present": sum(r["status"] is not None for r in rows), "rows": rows, "groups": groups,
         "N6": None if n6 is None else {k: n6[k] for k in ("status", "E_shot", "E_PS_stratified", "sigma_shot_at_N",
                                                            "difference", "z_sigma_shot", "shots")},
         **({} if CIRCUITS == "h3" else {
             "circuits": CIRCUITS, "export_root": rel(EXPORT), "timing_source": rel(TIMING),
             "N6_mode": N6_MODE, "N6_source": rel(N6_JSON if N6_MODE == "run" else os.path.join(H3_NOISY, "n6.json")),
             "N6_note": ("plan notes/PLAN-HC-vqe-compression.md section 6: the estimator checks N1-N3 and N6 stay on "
                         "the H3 circuits; N6 here is the H3 result" if N6_MODE == "inherit" else
                         "N6 run on the hc_v1 circuit")}),
         "events": state.get("events", []), "predicted_desktop_core_h_plan": plan["predicted_desktop_core_h"],
         "core_hours_used": sum(g["used_core_h"] for g in groups.values()) + (0 if n6 is None else n6["core_hours"]),
         **({} if N6_MODE != "inherit" else {
             "core_hours_used_this_tree": sum(g["used_core_h"] for g in groups.values()),
             "n6_inherited_core_hours": None if n6 is None else n6["core_hours"]}),
         "caps": caps,
         "provenance": HA.provenance(merge_wall_s=t_run)}
    dump(S, SUMMARY)
    return S


# ------------------------------------------------------------------------------------------------ main loop
def blocked(reason, detail, state, rule="PLAN-H-vqe.md section 6 escalation: stop, return to the planner"):
    import h_ansatz as HA
    dump({"step": "H5", "reason": reason, "detail": detail,
          "rule": rule,
          "provenance": HA.provenance()}, BLOCKED)
    state.setdefault("events", []).append({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                           "event": "BLOCKED", "reason": reason})
    log(f"BLOCKED: {reason}: {detail}; wrote {BLOCKED}")


def pending_tasks(plan, state, inflight_keys):
    out = []
    for e in plan["exports"]:
        if not export_done(e):
            t = dict(e, kind="export", key=f"export|{e['cell']}|{e['cid']}", group=e["group"],
                     pred=60.0)
            if t["key"] not in inflight_keys:
                out.append(t)
    ready = {(e["cell"], e["cid"]) for e in plan["exports"] if export_done(e)}
    by_group = {}
    for c in plan["cells"]:
        if state["groups"].get(c["group"], {}).get("capped"):
            continue
        if (c["cell"], c["cid"]) not in ready:
            continue
        for k, start, n, pred in cell_chunks(c, state):
            key = f"chunk|{c['cell']}|{c['device']}|{c['cid']}|{k}"
            if key in inflight_keys or chunk_done(c, k):
                continue
            by_group.setdefault(c["group"], []).append(
                {"kind": "chunk", "key": key, "cell": c["cell"], "device": c["device"], "cid": c["cid"], "chunk": k,
                 "start": start, "n": n, "pred": pred, "group": c["group"], "path": c["path"]})
    n6 = plan["n6"]
    n6_tasks = []
    if N6_MODE == "run" and (n6["cell"], n6["cid"]) in ready:
        c6 = {"cell": n6["cell"], "device": n6["device"], "cid": n6["cid"]}
        for k, start, n, pred in n6["chunks"]:
            key = f"n6|{k}"
            if key not in inflight_keys and not chunk_done(c6, k, "n6"):
                n6_tasks.append({"kind": "n6", "key": key, "cell": n6["cell"], "device": n6["device"],
                                 "cid": n6["cid"], "chunk": k, "start": start, "n": n, "pred": pred,
                                 "group": "n6"})
    for gk in plan["group_order"]:
        # interleave the cells of a group (round robin over chunk index) so that its cells finish together
        ts_ = sorted(by_group.get(gk, []), key=lambda t: (t["chunk"], t["path"]))
        out += ts_
        g = next(g for g in plan["groups"] if g["key"] == gk)
        if g["group"][1] == 3 and g["group"][3] == 3 and g["group"][2] == "HD":
            out += n6_tasks                       # N6 after the 2x3 groups
            n6_tasks = []
    out += n6_tasks
    return out


def after_cell_complete(plan, state, c):
    r = merge_cell(plan, state, c)
    st = state["cells"].setdefault(c["path"], {})
    if r["checks"]["N4"]["status"] == "FAIL_PENDING_DOUBLING":
        st["extended"] = True
        st.setdefault("flags", []).append(f"N4: se(E_PS) {r['se_E_PS']:.4g} > {N4_TOL[c['Lx']]} with N_f "
                                          f"{c['N_f']}: N_f doubled once (plan section 4, N4)")
        log(f"N4 {c['path']}: se {r['se_E_PS']:.4g} > {N4_TOL[c['Lx']]}: doubling N_f")
        r = merge_cell(plan, state, c)
    elif r["checks"]["N4"]["status"] == "FLAGGED":
        if not any(f.startswith("N4 FLAGGED") for f in st.get("flags", [])):
            st.setdefault("flags", []).append(f"N4 FLAGGED: se(E_PS) {r['se_E_PS']:.4g} > {N4_TOL[c['Lx']]} after "
                                              "doubling N_f")
        r = merge_cell(plan, state, c)
    st["merged_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return r


def cell_complete(c, state):
    return all(chunk_done(c, k) for k, _, _, _ in cell_chunks(c, state))


def handle_cap(plan, state, gk, a):
    """A group passed its stop cap_of(gk) (no chunk of it in flight any more).  Under h3 the coordinator's last group
    is flagged and moved to Perlmutter; any other group, and every group under another circuit source (ruling R4 of
    prompts/001: the Perlmutter hook is off there), blocks the queue."""
    g = next(g for g in plan["groups"] if g["key"] == gk)
    gs = state["groups"].setdefault(gk, {})
    if gs.get("cap_handled"):
        return False
    gs["cap_handled"] = True
    used = group_used_s(plan, state, gk) / 3600
    load_caps(plan)
    cap = cap_of(gk)
    if not g["last"] or CIRCUITS != "h3":
        blocked(f"desktop group exceeded {cap:g} core-hours",
                {"group": gk, "used_core_h": used, "cap_core_h": cap, "cap_source": cap_source(gk)}, state)
        return True
    missing = []
    for c in plan["cells"]:
        if c["group"] != gk:
            continue
        miss = [k for k, _, _, _ in cell_chunks(c, state) if not chunk_done(c, k)]
        if miss:
            missing.append({"device": c["device"], "cid": c["cid"], "chunks": miss})
        st = state["cells"].setdefault(c["path"], {})
        st.setdefault("flags", []).append(
            f"group stopped on the desktop at {used:.2f} core-hours (cap {cap}, coordinator rule for the last "
            f"group); {len(miss)} chunks left -> Perlmutter package (scripts/h_perlmutter.py remaining)")
        merge_cell(plan, state, c, final_reason="PARTIAL_DESKTOP_MOVED_TO_PERLMUTTER")
    state.setdefault("events", []).append({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                           "event": "cap", "group": gk, "used_core_h": used, "missing": missing})
    log(f"CAP: group {gk} stopped at {used:.2f} core-hours; {sum(len(m['chunks']) for m in missing)} chunks left "
        "-> Perlmutter (h_perlmutter.py remaining)")
    if not a.no_perlmutter_hook:                     # h3 only (other circuit sources blocked above)
        cmd = [sys.executable, os.path.join(HERE, "h_perlmutter.py"), "remaining", "--group", gk]
        p = subprocess.run(cmd, capture_output=True, text=True, cwd=STUDY)
        log(f"h_perlmutter remaining: rc {p.returncode}\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
        state["events"].append({"event": "perlmutter_remaining", "rc": p.returncode, "cmd": " ".join(cmd)})
    return False


def run(a):
    os.makedirs(QDIR, exist_ok=True)
    plan = load(PLAN)
    if plan is None:
        plan = make_plan()
        dump(plan, PLAN)
        log(f"plan written: {len(plan['cells'])} cells, {sum(len(c['chunks']) for c in plan['cells'])} chunks, "
            f"{len(plan['n6']['chunks'])} N6 chunks, predicted {plan['predicted_desktop_core_h']:.2f} core-h")
    _plan_guard(plan)
    state = load(STATE) or {"cells": {}, "groups": {}, "events": [], "worker_deaths": 0}
    if not os.path.exists(CTL):
        dump({"workers": a.workers}, CTL)
    stopping = {"flag": False, "why": None, "blocked": False}
    run_total_hit = None                             # caps.json run_total_core_h reached (prompts/001 R6)

    def on_sig(signum, frame):
        stopping["flag"], stopping["why"] = True, f"signal {signal.Signals(signum).name}"
        log(f"{stopping['why']}: no new task; waiting for the running ones")
    signal.signal(signal.SIGTERM, on_sig)
    signal.signal(signal.SIGINT, on_sig)
    pool = cf.ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn"), max_tasks_per_child=1)
    inflight = {}
    t0 = time.time()
    last_status = 0.0
    # cells already complete from an earlier run but not merged
    for c in plan["cells"]:
        if cell_complete(c, state) and not os.path.exists(os.path.join(STUDY, c["path"])):
            after_cell_complete(plan, state, c)
    dump(state, STATE)
    while True:
        if os.path.exists(STOPF) and not stopping["flag"]:
            stopping["flag"], stopping["why"] = True, "stop file"
            log("stop file present: no new task; waiting for the running ones")
        ctl = load(CTL, {}) or {}
        nw = max(0, min(a.workers, int(ctl.get("workers", a.workers))))
        caps = load_caps(plan)
        # cap of the groups (finished + running time)
        now = time.time()
        for g in plan["groups"]:
            gs = state["groups"].setdefault(g["key"], {})
            if gs.get("capped"):
                continue
            run_s = sum(now - ts for t, ts in inflight.values() if t["group"] == g["key"])
            if run_s == 0:
                continue                          # checked while the group has tasks in flight
            used = group_used_s(plan, state, g["key"])
            cap = cap_of(g["key"])
            if used + run_s >= cap * 3600:
                gs["capped"] = True
                gs["capped_at_core_h"] = (used + run_s) / 3600
                log(f"group {g['key']} reached {(used + run_s) / 3600:.2f} core-hours (finished + running) against its "
                    f"stop {cap:g} ({cap_source(g['key'])}): no new chunk of it is started")
        # run total (finished chunks + exports of every group, plus the running seconds of all tasks in flight)
        if run_total_hit is None and caps is not None and "run_total_core_h" in caps:
            tot_s = (sum(group_used_s(plan, state, g["key"]) for g in plan["groups"])
                     + sum(now - ts for _, ts in inflight.values()))
            if tot_s >= caps["run_total_core_h"] * 3600:
                run_total_hit = {"used_core_h_at_stop": tot_s / 3600, "run_total_core_h": caps["run_total_core_h"],
                                 "authority": caps["authority"]}
                if not stopping["flag"]:
                    stopping["flag"], stopping["why"] = True, "run total core-hours reached"
                log(f"run total {tot_s / 3600:.2f} core-hours (finished + running) reached the stop "
                    f"{caps['run_total_core_h']:g} ({caps['authority']}): no new task; waiting for the running ones")
        for g in plan["groups"]:
            gs = state["groups"][g["key"]]
            if gs.get("capped") and not gs.get("cap_handled") and not any(
                    t["group"] == g["key"] for t, _ in inflight.values()):
                if handle_cap(plan, state, g["key"], a):
                    stopping["flag"], stopping["why"], stopping["blocked"] = True, "blocked", True
                dump(state, STATE)
        if not stopping["flag"]:
            keys = {t["key"] for t, _ in inflight.values()}
            pend = pending_tasks(plan, state, keys)
            while pend and len(inflight) < nw:
                t = pend.pop(0)
                if t["kind"] == "export" and any(x["kind"] == "export" and x["cell"] == t["cell"] and
                                                 x["cid"] == t["cid"] for x, _ in inflight.values()):
                    continue
                inflight[pool.submit(run_task, t)] = (t, time.time())
                log(f"start {t['key']} (pred {t['pred']:.0f} s); {len(inflight)} running")
        else:
            pend = []
        if not inflight:
            if stopping["flag"] or not pending_tasks(plan, state, set()):
                break
            time.sleep(2)
            continue
        fin, _ = cf.wait(list(inflight), timeout=10.0, return_when=cf.FIRST_COMPLETED)
        for f in fin:
            t, ts = inflight.pop(f)
            try:
                r = f.result()
            except cf.process.BrokenProcessPool as exc:
                state["worker_deaths"] = state.get("worker_deaths", 0) + 1
                state["events"].append({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                        "event": "worker_killed", "task": t["key"], "error": repr(exc)})
                log(f"WORKER KILLED ({state['worker_deaths']}x; memory cap of the scope?) on {t['key']}: {exc!r}")
                lost = [x for x, _ in inflight.values()]
                inflight.clear()
                pool.shutdown(wait=False, cancel_futures=True)
                pool = cf.ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn"), max_tasks_per_child=1)
                log(f"pool restarted; {len(lost)} other in-flight tasks lost (they are rerun)")
                if state["worker_deaths"] >= 2:
                    blocked("a worker was killed twice (memory cap of the scope)", state["events"][-1], state)
                    stopping["flag"], stopping["why"], stopping["blocked"] = True, "blocked", True
                break
            except Exception:                         # recorded and the queue stops (never swallowed)
                tb = traceback.format_exc()
                state["events"].append({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                        "event": "task_error", "task": t["key"], "traceback": tb})
                log(f"TASK ERROR {t['key']}:\n{tb}")
                stopping["flag"], stopping["why"] = True, "task error"
                continue
            log(f"done {t['key']}: {r['wall_s']:.1f} s (pred {t['pred']:.0f}) peak {r['peak_rss_MiB']:.0f} MiB")
            if t["kind"] == "chunk":
                c = next(c for c in plan["cells"] if c["path"] == t["path"])
                if cell_complete(c, state):
                    rr = after_cell_complete(plan, state, c)
                    log(f"cell {c['path']}: {rr['status']} E_PS {rr['E_PS']:.6f} +- {rr['se_E_PS']:.2g} "
                        f"(E0 {rr['E0_exact']:.6f}, E_noiseless {rr['E_noiseless_ansatz']:.6f}) Y {rr['Y']:.4f} "
                        f"P0 {rr['P0']:.4f} N4 {rr['checks']['N4']['status']} N5 {rr['checks']['N5']['status']} "
                        f"N7 {rr['checks']['N7']['status']} [optimistic for VQE]")
                    write_summary(plan, state)
            if t["kind"] in ("chunk", "n6") and t["group"] in ("n6", plan["n6"]["group"]):
                r6 = merge_n6(plan, state)
                if r6 is not None and not state.get("n6_logged"):
                    state["n6_logged"] = True
                    log(f"N6: {r6['status']} E_shot {r6['E_shot']:.5f} vs E_PS {r6['E_PS_stratified']:.5f}, "
                        f"diff {r6['difference']:.4g}, sigma_shot {r6['sigma_shot_at_N']:.4g} (z {r6['z_sigma_shot']:.2f})")
                    write_summary(plan, state)
                    if r6["status"] == "FAIL":
                        blocked("N6 failed", {"n6": rel(N6_JSON)}, state)
                        stopping["flag"], stopping["why"], stopping["blocked"] = True, "blocked", True
            dump(state, STATE)
        if time.time() - last_status > 600:
            last_status = time.time()
            print_status(plan, state, inflight)
    pool.shutdown(wait=True)
    if run_total_hit is not None and not stopping["blocked"]:
        blocked("run total core-hours reached",
                {"used_core_h": sum(group_used_s(plan, state, g["key"]) for g in plan["groups"]) / 3600,
                 **run_total_hit},
                state, rule="prompts/001-h5-hc-v1-group-cap-ruling.md R6: run-total stop; to the coordinator and the "
                            "owner (not the planner)")
        stopping["why"] = "run total core-hours reached"
    S = write_summary(plan, state, time.time() - t0)
    dump(state, STATE)
    log(f"queue ends ({stopping['why'] or 'all tasks done'}): summary {S['status']} {S['cells_ok']}/{S['cells_total']} "
        f"cells ok, N6 {None if S['N6'] is None else S['N6']['status']}, core-hours used {S['core_hours_used']:.2f}")
    return 0


def uncap(plan, state, gk):
    """Clear the stop of group gk, allowed only when caps.json gives gk a stop above its used core-hours.  Returns the
    exit code (0 done, 2 refused with state.json untouched)."""
    caps = load_caps(plan)
    if gk not in {g["key"] for g in plan["groups"]}:
        print(f"uncap refused: {gk!r} is not a group of {PLAN}", file=sys.stderr)
        return 2
    used = group_used_s(plan, state, gk) / 3600
    new = None if caps is None else caps.get("group_cap_core_h", {}).get(gk)
    if new is None:
        print(f"uncap refused: {CAPS} holds no stop for {gk}", file=sys.stderr)
        return 2
    if not float(new) > used:
        print(f"uncap refused: stop {new} for {gk} in {CAPS} is not above its used {used:.4f} core-hours",
              file=sys.stderr)
        return 2
    target = None
    b = load(BLOCKED)
    if isinstance(b, dict) and isinstance(b.get("detail"), dict) and b["detail"].get("group") == gk:
        target = os.path.join(os.path.dirname(BLOCKED),
                              "BLOCKED.resolved-" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + ".json")
        if os.path.exists(target):
            raise FileExistsError(f"{target} exists; retry in a second (nothing was changed)")
    gs = state.setdefault("groups", {}).setdefault(gk, {})
    for k in ("capped", "capped_at_core_h", "cap_handled"):
        gs.pop(k, None)
    state.setdefault("events", []).append({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                           "event": "uncap", "group": gk, "used_core_h": used,
                                           "new_cap_core_h": float(new), "authority": caps["authority"]})
    dump(state, STATE)
    print(f"uncap {gk}: used {used:.4f} core-hours, new stop {float(new):g} ({caps['authority']}); wrote {STATE}")
    if target is not None:
        os.rename(BLOCKED, target)
        print(f"renamed {BLOCKED} -> {target}")
    return 0


def _plan_guard(plan):
    """A plan is run only under the circuit source (and N6 mode) it was written for."""
    got = (plan.get("circuits", "h3"), plan.get("n6_mode", "run"))
    if got != (CIRCUITS, N6_MODE):
        raise RuntimeError(f"{PLAN} was written for circuits/N6 {got}, this run is {(CIRCUITS, N6_MODE)}")


def print_status(plan, state, inflight=None):
    tot = done = 0
    rem_s = 0.0
    for c in plan["cells"]:
        for k, _, _, pred in cell_chunks(c, state):
            tot += 1
            if chunk_done(c, k):
                done += 1
            elif not state["groups"].get(c["group"], {}).get("capped"):
                rem_s += pred
    n6 = plan["n6"]
    c6 = {"cell": n6["cell"], "device": n6["device"], "cid": n6["cid"]}
    d6 = sum(chunk_done(c6, k, "n6") for k, _, _, _ in n6["chunks"])
    if N6_MODE == "run":
        rem_s += sum(p for k, _, _, p in n6["chunks"] if not chunk_done(c6, k, "n6"))
    ncell = sum(os.path.exists(os.path.join(STUDY, c["path"])) for c in plan["cells"])
    ctl = load(CTL, {}) or {}
    log(f"status: chunks {done}/{tot}, N6 chunks {d6}/{len(n6['chunks'])}, cells merged {ncell}/{len(plan['cells'])}; "
        f"predicted remaining {rem_s / 3600:.2f} core-h (timing.json rates) on {ctl.get('workers')} workers; "
        f"{0 if inflight is None else len(inflight)} running")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "plan", "status", "merge", "stop", "uncap"])
    ap.add_argument("--group", default=None, help="uncap: the group key (plan.json) whose stop is cleared")
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--no-perlmutter-hook", action="store_true")
    ap.add_argument("--circuits", choices=CIRCUITS_CHOICES, default=None,
                    help="circuit source (default: env H_CIRCUITS, else h3)")
    ap.add_argument("--timing", default=None, help="hc_v1: timing.json of the timing pass on the hc_v1 circuits")
    ap.add_argument("--n6", choices=("run", "inherit"), default=None, help="hc_v1: N6 (default inherit from h3)")
    ap.add_argument("--wmax", type=int, default=None, help="hc_v1 block width (default h_hcv1.WMAX)")
    a = ap.parse_args()
    if (a.cmd == "uncap") != (a.group is not None):
        ap.error("--group is required by uncap and used by uncap only")
    for opt, env in ((a.circuits, "H_CIRCUITS"), (a.timing, "H_QUEUE_TIMING"), (a.n6, "H_QUEUE_N6"),
                     (a.wmax, "H_HCV1_WMAX")):
        if opt is not None:
            os.environ[env] = os.path.abspath(opt) if env == "H_QUEUE_TIMING" else str(opt)
    _configure()                                     # the spawned workers read the same environment
    if CIRCUITS == "h3" and WMAX is not None:
        raise ValueError("--wmax applies to --circuits hc_v1 only")
    if a.cmd == "plan":
        os.makedirs(QDIR, exist_ok=True)
        if not os.path.exists(PLAN):
            dump(make_plan(), PLAN)
        p = load(PLAN)
        print(json.dumps({"cells": len(p["cells"]), "chunks": sum(len(c["chunks"]) for c in p["cells"]),
                          "n6_chunks": len(p["n6"]["chunks"]), "predicted_core_h": p["predicted_desktop_core_h"],
                          "group_order": p["group_order"]}, indent=1))
        return 0
    if a.cmd == "stop":
        os.makedirs(QDIR, exist_ok=True)
        open(STOPF, "w").close()
        print(f"wrote {STOPF}")
        return 0
    plan = load(PLAN)
    _plan_guard(plan)
    state = load(STATE) or {"cells": {}, "groups": {}, "events": []}
    if a.cmd == "status":
        print_status(plan, state)
        return 0
    if a.cmd == "uncap":
        return uncap(plan, state, a.group)
    if a.cmd == "merge":
        for c in plan["cells"]:
            if any(chunk_done(c, k) for k, _, _, _ in cell_chunks(c, state)):
                merge_cell(plan, state, c, final_reason=None if cell_complete(c, state) else "PARTIAL")
        merge_n6(plan, state)
        S = write_summary(plan, state)
        print(S["status"], S["cells_ok"], S["cells_total"])
        return 0
    return run(a)


if __name__ == "__main__":
    sys.exit(main())

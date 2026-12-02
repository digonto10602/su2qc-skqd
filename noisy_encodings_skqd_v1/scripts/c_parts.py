"""Workstream C: split exported (cell, device) pairs into work-unit files for perlmutter/run_chunks.py (DESKTOP).

  python scripts/c_parts.py make CELL DEVICE [--workers 128] [--budget-s 2700] [--cal-budget-s 1500]
                                             [--fill 0.85] [--slowdown 1.5]
  python scripts/c_parts.py slots [--n-slots 12]      -> perlmutter/parts/slots.json (CI slot -> part files)
  python scripts/c_parts.py make-d CELL DEVICE [--workers 128] [--budget-s 20700] [--fill 0.8] [--slowdown 2.9]
                                               [--refill] [--no-cal] [--done FILE]
        --refill (after Perlmutter job 62320235): keep p00.json as it ran, put its chunks first in p01, re-pack the
        rest at the measured slowdown; --done FILE ('cid chunk' lines) leaves finished chunks out of the packing.
        block-engine cells (workstream D): chunks = D's job list results/d/queue/<CELL>__<DEVICE>.json (D's index,
        start, shots, optional flag; seeds by D's rule), predicted desktop s = D's measured clean pass
        + shots x (1 - f_engine_ir) x D's measured s per faulty shot (D's cost model plus the clean pass); packing:
        every worker gets budget_s x fill / slowdown predicted desktop seconds, chunks in D's order to the least
        loaded worker; a part closes when the next chunk fits no worker.  p00 = calibration (debug QOS, 30 min),
        then pNN for 6-h regular jobs, required chunks first; the optional N_sim padding in separate
        <CELL>__<DEVICE>__optional_pNN.json files.
  python scripts/c_parts.py make-d-cal CELL DEVICE [--cal-slowdown 4] [--cal-wall-s 620] [--workers 128]
        the safe calibration part <CELL>__<DEVICE>__p00cal.json (after Perlmutter job 62320235 hit the 30-min debug
        limit with p00): the SHORTEST required chunks of D's list, unchanged (ids, starts, shots, seeds), only those
        predicted to end within --cal-wall-s even at --cal-slowdown x the desktop time, at most one per worker;
        canary kept; run_chunks' calibration mode (shortest first, ramp, measured rate) applies.

Chunks: A's queue rule, so every chunk is the chunk A's queue would run (same index, start, shots, seed):
    per = max(1, min(MAX_CHUNK, int(CHUNK_S / (s_per_shot_probe x MARGIN))));  chunk c = [c per, min((c+1) per, N_sim))
(constants and the desktop timing probe are in the cell's manifest, copied from scripts/a_queue.py by c_export.py).
Predicted desktop seconds of a chunk = init_s + shots x s_per_shot_probe x n_gates(cid) / n_gates(probe circuit),
init_s = the probe's measured init time.  These are DESKTOP thread-seconds (i7-12700KF, measured with 11 probes running
at once).  The Perlmutter rate is unknown until the calibration part runs, so a part holds at most
    workers x budget_s x fill / slowdown   predicted desktop seconds,
with slowdown = 1.5 (assumed Perlmutter-core / desktop-core time ratio, ASSUMPTION, replaced by the calibration's
measured rate_perlmutter_over_desktop_prediction before the remaining parts are re-made).
Part 00 of each pair is the calibration part (budget --cal-budget-s, solo_first, the canary chunk if a bit-for-bit file
exists for this pair in perlmutter/bitcheck/).  Parts are contiguous runs of the chunk list in A's order.
"""
import argparse
import glob
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
PERL = os.path.join(STUDY, "perlmutter")
PARTS = os.path.join(PERL, "parts")
sys.path.insert(0, PERL)
import cpu_chunk as C  # noqa: E402


def probe_init_s(cell, device, probe):
    p = os.path.join(STUDY, "results", "campaign", "samples", cell, device, "timing", probe, "c000.json")
    return float(json.load(open(p))["timing_s"]["init"]), os.path.relpath(p, STUDY)


def chunk_list(man):
    ch = man["chunking"]
    per = int(ch["shots_per_chunk"])
    sps = float(ch["s_per_shot_probe_desktop"])
    g0 = man["circuits"][ch["probe_circuit"]]["n_gates"]
    init, src = probe_init_s(man["cell"], man["device"], ch["probe_circuit"])
    out = []
    for cid, e in man["circuits"].items():          # manifest order = a_common.circuit_ids order = A's queue order
        N = int(e["N_sim"])
        for c, st in enumerate(range(0, N, per)):
            n = min(per, N - st)
            out.append([cid, c, st, n, init + n * sps * e["n_gates"] / g0])
    return out, {"init_s": init, "init_from": src, "s_per_shot_probe": sps, "probe_gates": g0}


def canary_for(cell, device):
    fs = sorted(glob.glob(os.path.join(PERL, "bitcheck", f"{cell}__{device}__*__canary.json")))
    for f in fs:
        b = json.load(open(f))
        if b.get("identical"):
            return {"cell": cell, "device": device, "cid": b["cid"], "chunk": b["chunk"], "start": b["start"],
                    "shots": b["shots"], "tag": "canary",
                    "expected_arrays": {k: {"sha256": v["sha256"], "dtype": v["dtype"], "len": v["len"]}
                                        for k, v in b["arrays"].items()},
                    "expected_from": os.path.relpath(f, STUDY)}
    return None


def make(a):
    man = C.load_manifest(a.cell, a.device)
    chunks, pred_src = chunk_list(man)
    cap = a.workers * a.budget_s * a.fill / a.slowdown
    cap0 = a.workers * a.cal_budget_s * a.fill / a.slowdown
    longest = max(c[4] for c in chunks) * a.slowdown
    if longest > 0.5 * a.budget_s:
        raise SystemExit(f"longest chunk {longest:.0f} s (Perlmutter estimate) > half the part budget; smaller chunks")
    parts, cur, tot, limit = [], [], 0.0, cap0
    for c in chunks:
        if cur and tot + c[4] > limit:
            parts.append(cur)
            cur, tot, limit = [], 0.0, cap
        cur.append(c)
        tot += c[4]
    if cur:
        parts.append(cur)
    os.makedirs(PARTS, exist_ok=True)
    for old in glob.glob(os.path.join(PARTS, f"{a.cell}__{a.device}__p*.json")):
        os.remove(old)                              # this script owns these files; re-made from scratch
    can = canary_for(a.cell, a.device)
    total_pred = sum(c[4] for c in chunks)
    files = []
    for i, pc in enumerate(parts):
        pid = f"{a.cell}__{a.device}__p{i:02d}"
        d = {"part_id": pid, "cell": a.cell, "device": a.device, "tag": "", "index": i, "of": len(parts),
             "calibration": i == 0, "solo_first": i == 0,
             "budget_s": a.cal_budget_s if i == 0 else a.budget_s, "slowdown_prior": a.slowdown,
             "workers_assumed": a.workers, "fill": a.fill,
             "predicted_desktop_thread_s": sum(c[4] for c in pc),
             "predicted_perlmutter_wall_s": sum(c[4] for c in pc) * a.slowdown / a.workers,
             "shots": sum(c[3] for c in pc), "n_chunks": len(pc),
             "chunks_schema": "[cid, chunk index, start, shots, predicted desktop seconds]",
             "chunks": pc,
             "canary": can if i == 0 else None,
             "manifest": os.path.relpath(C.manifest_path(a.cell, a.device), STUDY),
             "manifest_sha256": C.sha256_file(C.manifest_path(a.cell, a.device)),
             "prediction": pred_src,
             "written_by": "scripts/c_parts.py make", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        f = os.path.join(PARTS, pid + ".json")
        json.dump(d, open(f, "w"), indent=1)
        files.append(f)
    summ = {"cell": a.cell, "device": a.device, "n_parts": len(parts), "n_chunks": len(chunks),
            "shots": sum(c[3] for c in chunks), "predicted_desktop_thread_hours": total_pred / 3600,
            "slowdown_assumed": a.slowdown, "workers": a.workers,
            "predicted_perlmutter_core_hours": total_pred * a.slowdown / 3600,
            "predicted_cpu_node_hours_128_workers": total_pred * a.slowdown / 3600 / a.workers,
            "budget_s": a.budget_s, "cal_budget_s": a.cal_budget_s, "canary": bool(can),
            "parts": [os.path.relpath(f, STUDY) for f in files]}
    json.dump(summ, open(os.path.join(PARTS, f"{a.cell}__{a.device}__summary.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in summ.items() if k != "parts"}))


def pack(chunks, workers, cap):
    """Greedy: chunks in order, each to the least loaded of `workers` bins if it fits within cap; returns
    (taken, rest)."""
    import heapq
    bins = [(0.0, i) for i in range(workers)]
    taken = []
    for n, c in enumerate(chunks):
        load, i = heapq.heappop(bins)
        if load + c[4] > cap:
            heapq.heappush(bins, (load, i))
            return taken, chunks[n:]
        heapq.heappush(bins, (load + c[4], i))
        taken.append(c)
    return taken, []


def make_d(a):
    man = C.load_manifest(a.cell, a.device)
    if C.engine_of(man) != "block":
        raise SystemExit("make-d is for block-engine cells (scripts/c_import_d.py)")
    qp = os.path.join(STUDY, "results", "d", "queue", f"{a.cell}__{a.device}.json")
    q = json.load(open(qp))
    if q.get("engine") != "block":
        raise SystemExit(f"{qp} is not a block-engine plan")
    ms = q["measurement"]
    sf, cp = float(ms["s_per_faulty_shot"]), float(ms["s_clean_pass"])
    req, opt = [], []
    for cell, dev, cid, ch, st, n, optional, tag in q["jobs"]:
        if (cell, dev, tag) != (a.cell, a.device, ""):
            raise SystemExit(f"unexpected job {cell} {dev} tag {tag!r}")
        pred = cp + n * (1.0 - man["circuits"][cid]["f_engine_ir"]) * sf
        (opt if optional else req).append([cid, int(ch), int(st), int(n), pred])
    os.makedirs(PARTS, exist_ok=True)
    p00f = os.path.join(PARTS, f"{a.cell}__{a.device}__p00.json")
    first, done = [], set()
    if a.done:
        for line in open(a.done):
            w = line.split()
            if w and not w[0].startswith("#"):
                done.add((w[0], int(w[1])))
    if done and not a.refill:
        # --done without --refill (2026-12-02, twelve_m7_2x4 H2-2 moved from the desktop): chunks finished elsewhere
        # (desktop D queue) are left out of every part, required and optional.
        req = [c for c in req if (c[0], c[1]) not in done]
        opt = [c for c in opt if (c[0], c[1]) not in done]
    if a.refill and os.path.exists(p00f):
        # p00 already ran on Perlmutter (job 62320235): its file is kept byte-identical, and its chunks go to the front
        # of p01 (finished ones are skipped by the runner because their files exist; --done drops them from the
        # packing too, so they do not use p01's budget).
        p00 = json.load(open(p00f))
        p00_ids = {(c[0], c[1]) for c in p00["chunks"]}
        first = [c for c in req if (c[0], c[1]) in p00_ids and (c[0], c[1]) not in done]
        req = [c for c in req if (c[0], c[1]) not in p00_ids and (c[0], c[1]) not in done]
    keep = {p00f} if a.refill else set()
    for old in glob.glob(os.path.join(PARTS, f"{a.cell}__{a.device}__*p[0-9][0-9]*.json")):
        if old not in keep:
            os.remove(old)                          # this script owns these files; re-made from scratch
    can = canary_for(a.cell, a.device)
    common = {"cell": a.cell, "device": a.device, "tag": "", "engine": "block", "slowdown_prior": a.slowdown,
              "workers_assumed": a.workers, "max_workers": a.max_workers, "fill": a.fill,
              "mem_per_worker_GB_measured_peak": float(ms["peak_rss_GB"]),
              "mem_note": (f"{a.workers} workers: Perlmutter job 62320235 (p00, 128 workers) step MaxRSS 143 GB of "
                           f"488 GB; max_workers {a.max_workers} allows the WORKERS=256 hyper-threading test (about "
                           f"290 GB by that measurement); D's single-chunk worst case is {ms['peak_rss_GB']:.2f} GB"),
              "slowdown_source": ("Perlmutter job 62320235: (init + simulate) / predicted desktop s over 111 finished "
                                  "p00 chunks, median 2.74, p90 2.91, max 3.28; prior = 2.9 (p90)"),
              "chunks_schema": "[cid, chunk index, start, shots, predicted desktop seconds]",
              "queue_plan": os.path.relpath(qp, STUDY), "queue_plan_sha256": C.sha256_file(qp),
              "manifest": os.path.relpath(C.manifest_path(a.cell, a.device), STUDY),
              "manifest_sha256": C.sha256_file(C.manifest_path(a.cell, a.device)),
              "prediction": {"s_per_faulty_shot": sf, "s_clean_pass": cp, "from": ms["file"],
                             "rule": "s_clean_pass + shots x (1 - f_engine_ir) x s_per_faulty_shot (desktop seconds)"},
              "written_by": "scripts/c_parts.py make-d", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    out = []
    cap = a.budget_s * a.fill / a.slowdown          # predicted desktop s per worker per job
    groups, i = [], 1
    if a.refill or a.no_cal:
        rest = first + req
    else:
        cal, rest = pack(req, a.workers, a.cal_budget_s * a.fill / a.slowdown)
        groups.append(("p00", cal, False, True, a.cal_budget_s))
    while rest:
        got, rest = pack(rest, a.workers, cap)
        groups.append((f"p{i:02d}", got, False, False, a.budget_s))
        i += 1
    i, rest = 1, opt
    while rest:
        got, rest = pack(rest, a.workers, cap)
        groups.append((f"optional_p{i:02d}", got, True, False, a.budget_s))
        i += 1
    for name, pc, optional, calib, budget in groups:
        pid = f"{a.cell}__{a.device}__{name}"
        d = dict(common)
        d.update({"part_id": pid, "optional": optional, "calibration": calib, "solo_first": False,
                  "budget_s": budget, "qos": "debug" if calib else "regular",
                  "walltime": "00:30:00" if calib else "06:00:00",
                  "predicted_desktop_thread_s": sum(c[4] for c in pc), "shots": sum(c[3] for c in pc),
                  "n_chunks": len(pc), "chunks": pc,
                  "canary": can if (calib or (a.no_cal and name == "p01")) else None,
                  "predicted_cpu_node_hours": sum(c[4] for c in pc) * a.slowdown / 3600 / a.workers})
        if calib:
            d["solo_first_note"] = ("off: a solo chunk takes about 15 min, half of the 30-min debug walltime; E(p) is "
                                    "not measured here (one node only, no scaling proposed)")
        f = os.path.join(PARTS, pid + ".json")
        json.dump(d, open(f, "w"), indent=1)
        out.append({"part": os.path.relpath(f, STUDY), "chunks": len(pc), "shots": d["shots"],
                    "desktop_thread_h": d["predicted_desktop_thread_s"] / 3600,
                    "node_h": d["predicted_cpu_node_hours"], "optional": optional, "qos": d["qos"],
                    "walltime": d["walltime"]})
    summ = {"cell": a.cell, "device": a.device, "engine": "block", "workers": a.workers, "slowdown_assumed": a.slowdown,
            "fill": a.fill, "budget_s": a.budget_s, "cal_budget_s": a.cal_budget_s, "canary": bool(can),
            "required": {"chunks": len(first + req), "shots": sum(c[3] for c in first + req),
                         "desktop_thread_h": sum(c[4] for c in first + req) / 3600,
                         "cpu_node_h": sum(c[4] for c in first + req) * a.slowdown / 3600 / a.workers,
                         "note": ("still to run: p00's chunks (all 133 unless --done lists the finished ones) + every "
                                  "other required chunk" if a.refill else "all required chunks")},
            "refill": a.refill, "no_cal": a.no_cal, "done_list": a.done, "n_done_excluded": len(done),
            "fill_rule": f"per worker <= budget_s x fill / slowdown = {a.budget_s:.0f} x {a.fill} / {a.slowdown} "
                         f"= {cap:.0f} predicted desktop s per job",
            "optional": {"chunks": len(opt), "shots": sum(c[3] for c in opt),
                         "desktop_thread_h": sum(c[4] for c in opt) / 3600,
                         "cpu_node_h": sum(c[4] for c in opt) * a.slowdown / 3600 / a.workers},
            "parts": out}
    json.dump(summ, open(os.path.join(PARTS, f"{a.cell}__{a.device}__summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


def make_d_cal(a):
    man = C.load_manifest(a.cell, a.device)
    if C.engine_of(man) != "block":
        raise SystemExit("make-d-cal is for block-engine cells")
    qp = os.path.join(STUDY, "results", "d", "queue", f"{a.cell}__{a.device}.json")
    q = json.load(open(qp))
    ms = q["measurement"]
    sf, cp = float(ms["s_per_faulty_shot"]), float(ms["s_clean_pass"])
    req = []
    for cell, dev, cid, ch, st, n, optional, tag in q["jobs"]:
        if not optional and tag == "":
            req.append([cid, int(ch), int(st), int(n), cp + n * (1.0 - man["circuits"][cid]["f_engine_ir"]) * sf])
    req.sort(key=lambda c: (c[4], c[0], c[1]))
    pick = [c for c in req if c[4] * a.cal_slowdown <= a.cal_wall_s][:a.workers]
    if not pick:
        raise SystemExit("no chunk is short enough")
    pid = f"{a.cell}__{a.device}__p00cal"
    d = {"part_id": pid, "cell": a.cell, "device": a.device, "tag": "", "engine": "block", "optional": False,
         "calibration": True, "solo_first": False, "budget_s": 1500.0, "qos": "debug", "walltime": "00:30:00",
         "slowdown_prior": a.cal_slowdown, "workers_assumed": a.workers, "max_workers": a.workers,
         "selection": f"shortest required chunks of D's list with predicted desktop s x {a.cal_slowdown} <= "
                      f"{a.cal_wall_s} s, at most {a.workers}; chunks unchanged (D's ids, starts, shots, seeds); "
                      "they are also in p00 / p01 / p02, which skip them once present",
         "predicted_desktop_thread_s": sum(c[4] for c in pick), "shots": sum(c[3] for c in pick),
         "n_chunks": len(pick), "longest_chunk_pred_desktop_s": max(c[4] for c in pick),
         "predicted_wall_s_at_cal_slowdown": max(c[4] for c in pick) * a.cal_slowdown,
         "chunks_schema": "[cid, chunk index, start, shots, predicted desktop seconds]", "chunks": pick,
         "canary": canary_for(a.cell, a.device),
         "queue_plan": os.path.relpath(qp, STUDY), "queue_plan_sha256": C.sha256_file(qp),
         "manifest": os.path.relpath(C.manifest_path(a.cell, a.device), STUDY),
         "manifest_sha256": C.sha256_file(C.manifest_path(a.cell, a.device)),
         "prediction": {"s_per_faulty_shot": sf, "s_clean_pass": cp, "from": ms["file"]},
         "written_by": "scripts/c_parts.py make-d-cal", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    f = os.path.join(PARTS, pid + ".json")
    json.dump(d, open(f, "w"), indent=1)
    print(json.dumps({k: v for k, v in d.items() if k not in ("chunks", "canary")}, indent=1),
          "shots per chunk:", sorted({c[3] for c in pick}), "canary:", bool(d["canary"]))


def slots(a):
    """Assign parts to CI slots NCPU_CAL, NCPU_01..NN in priority order (lsh 2x4 H2-2 first).  The calibration part of
    the first pair goes to NCPU_CAL; every other part to the next free numbered slot.  A slot's content changes only
    when this is re-run; never request a slot while its previous request is pending."""
    order = json.load(open(os.path.join(PARTS, "priority.json")))["pairs"]
    queue, cal = [], None
    for cell, dev in order:
        fs = sorted(glob.glob(os.path.join(PARTS, f"{cell}__{dev}__p*.json")))
        for f in fs:
            d = json.load(open(f))
            if cal is None and d["calibration"]:
                cal = os.path.relpath(f, PERL)
            else:
                queue.append(os.path.relpath(f, PERL))
    m = {"NCPU_CAL": [cal] if cal else []}
    for i in range(a.n_slots):
        m[f"NCPU_{i + 1:02d}"] = [queue[i]] if i < len(queue) else []
    out = {"slots": m, "deferred": queue[a.n_slots:], "note": "paths relative to noisy_encodings_skqd_v1/perlmutter",
           "written_by": "scripts/c_parts.py slots", "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    json.dump(out, open(os.path.join(PARTS, "slots.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in m.items()}, indent=0), "deferred", len(out["deferred"]))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("cell"); m.add_argument("device")
    m.add_argument("--workers", type=int, default=128)
    m.add_argument("--budget-s", type=float, default=2700.0)
    m.add_argument("--cal-budget-s", type=float, default=1500.0)
    m.add_argument("--fill", type=float, default=0.85)
    m.add_argument("--slowdown", type=float, default=1.5)
    d = sub.add_parser("make-d")
    d.add_argument("cell"); d.add_argument("device")
    d.add_argument("--workers", type=int, default=128)
    d.add_argument("--max-workers", type=int, default=256)
    d.add_argument("--budget-s", type=float, default=20700.0)     # 6 h - 15 min
    d.add_argument("--cal-budget-s", type=float, default=1500.0)
    d.add_argument("--fill", type=float, default=0.80)
    d.add_argument("--slowdown", type=float, default=2.9)         # p90 measured on Perlmutter, job 62320235
    d.add_argument("--refill", action="store_true",
                   help="keep the p00 that already ran; fold its chunks into p01; no new calibration part")
    d.add_argument("--no-cal", action="store_true",
                   help="no p00 calibration part (the slowdown is already measured for this engine on Perlmutter)")
    d.add_argument("--done", help="file of 'cid chunk' lines already finished on Perlmutter (left out of packing)")
    dc = sub.add_parser("make-d-cal")
    dc.add_argument("cell"); dc.add_argument("device")
    dc.add_argument("--workers", type=int, default=128)
    dc.add_argument("--cal-slowdown", type=float, default=4.0)
    dc.add_argument("--cal-wall-s", type=float, default=620.0)
    s = sub.add_parser("slots")
    s.add_argument("--n-slots", type=int, default=12)
    a = ap.parse_args()
    {"make": make, "make-d": make_d, "make-d-cal": make_d_cal, "slots": slots}[a.cmd](a)


if __name__ == "__main__":
    main()

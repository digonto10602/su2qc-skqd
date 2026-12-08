"""Workstream H: the N4 doubling package for the 2x4 duplicated-flux noisy VQE cells (owner decision "Double on Perlmutter").

PLAN-H-vqe.md section 4, check N4: if the bootstrap standard error of E_PS is above 0.2 (2x4) the cell's N_f is doubled
once and the cell is flagged.  The 11 cells whose merged record (results/h/noisy/cells/dupflux/2x4/<device>/*.json,
scripts/h_import_perlmutter.py) says checks.N4.status == FAIL_PENDING_DOUBLING get N_f more faulty trajectories, as the
desktop queue's extension does it (scripts/h_queue.cell_chunks with state.extended): the chunks of the first N_f
trajectories are repeated with the next chunk indices and starts N_f ..., same chunk size; seeds by the unchanged rule
zlib.crc32("H|cell|device|cid|tag|chunk") (src/h_chunk.chunk_seed).  No new circuit: same export, same manifest
(results/h/export/h_vqe_dupflux_2x4/manifest.json, not rewritten here).

  python scripts/h_n4_package.py parts     perlmutter/parts/h_vqe_dupflux_2x4__<device>__p03.json (h_perlmutter.build_part)
  python scripts/h_n4_package.py canary    desktop canary of one p03 chunk, run A (h_chunk) vs run B (h_run_chunks.py
                                           --canary-only) -> results/h/perlmutter/canary_n4.json; expected arrays are
                                           written into the canary block of that device's p03 part
  python scripts/h_n4_package.py entry     results/h/perlmutter/request_entry_n4.json (enabled false, commit TO_FILL)
  python scripts/h_n4_package.py all
Nothing is submitted, committed or pushed here.
"""
from __future__ import annotations

import os
import sys

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import argparse  # noqa: E402
import glob  # noqa: E402
import json  # noqa: E402
import subprocess  # noqa: E402
import time  # noqa: E402

import numpy as np  # noqa: E402

import h_chunk as HK  # noqa: E402
import h_perlmutter as HP  # noqa: E402

ROOT = HP.ROOT
CELL = HP.CELL
TAG = "p03"
ENTRY_ID = "h_vqe_dupflux_2x4_n4"
CELLS_DIR = os.path.join(STUDY, "results", "h", "noisy", "cells", "dupflux", "2x4")
CANARY_N4 = os.path.join(HP.OUTD, "canary_n4.json")
ENTRY_N4 = os.path.join(HP.OUTD, "request_entry_n4.json")
# canary: a cheap-to-check p03 chunk of the heaviest circuit family (HPD L=3) on the Helios-1 model (4 trajectories)
CANARY = {"device": "quantinuum_helios_1", "cid": "B0_HPD_L3", "chunk": 80, "start": 400, "shots": 4, "tag": "canary"}
WALLTIME = "01:30:00"
load, dump, log, rel = HP.load, HP.dump, HP.log, HP.rel


def doubling_cells():
    """[(device, cid, cell record)] of the cells with N4 FAIL_PENDING_DOUBLING (sorted)."""
    out = []
    for f in sorted(glob.glob(os.path.join(CELLS_DIR, "*", "*.json"))):
        c = load(f)
        if c["checks"]["N4"]["status"] == "FAIL_PENDING_DOUBLING":
            out.append((c["device"], c["cid"], c))
    return out


def existing_chunk_keys():
    """Every chunk id that exists anywhere: desktop tree (incl. imported), imported extracts, all part files."""
    keys = {}
    for j in glob.glob(os.path.join(STUDY, "results", "h", "noisy", "chunks", CELL, "*", "*", "c*.json")):
        p = j.split("/")
        keys[(p[-3], p[-2], int(p[-1][1:4]))] = "desktop chunk tree"
    for j in glob.glob(os.path.join(STUDY, "results", "h", "perlmutter", "import", "*", "extract", CELL, "*", "*", "c*.json")):
        p = j.split("/")
        keys.setdefault((p[-3], p[-2], int(p[-1][1:4])), "imported extract")
    for f in glob.glob(os.path.join(HP.PARTS_DIR, f"{CELL}__*__p0[12].json")):
        d = load(f)
        for cid, k, _s, _n, _p in d["chunks"]:
            keys.setdefault((d["device"], cid, int(k)), os.path.basename(f))
    return keys


def build_parts():
    import h_noisy as HN
    T = load(HP.TIMING)
    plan = load(HP.QPLAN)
    perl = {(tb, v, L): c for tb, v, L, c in HP.perl_cells()}
    cells = doubling_cells()
    if len(cells) != 11:
        raise AssertionError(f"expected 11 cells with N4 FAIL_PENDING_DOUBLING, found {len(cells)}")
    taken = existing_chunk_keys()
    parts, rows = {}, []
    for dev in HP.DEVICES:
        chunks, pred_rows = [], []
        for d_, cid, c in cells:
            if d_ != dev:
                continue
            twoB, var, L = HK.parse_cid(cid)
            nf = HN.N_F[(HP.ENC, HP.LX)][L]
            if c["N_f"] != nf or c["chunks_done"] != len(c["chunks"]):
                raise AssertionError(f"{dev} {cid}: unexpected N_f {c['N_f']} or chunk list")
            if (var, L) == ("HD", 3):
                pc = next(x for x in plan["cells"] if x["device"] == dev and x["cid"] == cid and x["cell"] == CELL)
                spt = float(pc["s_per_trajectory_timing"])
                src = "results/h/noisy/queue/plan.json"
            else:
                spt = HP.sub_rate(perl[(twoB, var, L)], twoB, dev)[0]
                src = perl[(twoB, var, L)]["part"]
            base = sorted((m["chunk"], m["start"], m["trajectories"]) for m in c["chunks"])
            if [b[0] for b in base] != list(range(len(base))) or base[-1][1] + base[-1][2] != nf:
                raise AssertionError(f"{dev} {cid}: existing chunks do not tile [0, {nf})")
            k0, new = len(base), []
            for j, (_k, st, n) in enumerate(base):
                key = (dev, cid, k0 + j)
                if key in taken:
                    raise AssertionError(f"chunk id collision {key}: already in {taken[key]}")
                new.append([cid, k0 + j, nf + st, n, n * spt + HP.INIT_S])
            chunks += new
            pred_rows.append({"cid": cid, "N_f_existing": nf, "new_trajectories": sum(x[3] for x in new),
                              "new_chunks": len(new), "first_new_chunk": k0, "chunk_trajectories": base[0][2],
                              "s_per_trajectory_desktop": spt, "s_per_trajectory_source": src,
                              "existing_se_E_PS": c["se_E_PS"]})
        if not chunks:
            continue
        mem = load(HP.part_path(dev, "p01"))["mem_per_worker_GB_measured_peak"]
        parts[dev] = HP.build_part(dev, chunks, TAG, {
            "prediction": {"rule": "per chunk: trajectories x desktop s per trajectory of (sector, device) + %g s "
                                   "(same rule as p01 / the desktop queue plan)" % HP.INIT_S, "rows": pred_rows},
            "mem_per_worker_GB_measured_peak": mem,
            "mem_note": "p01's desktop H4 timing peak; the Perlmutter job 62826485 measured a single-process "
                        "high-water mark of 2.13 GB (results/h/perlmutter/import/h_vqe_dupflux_2x4/raw/telemetry)",
            "n4_doubling": "PLAN-H-vqe.md section 4 check N4: N_f more faulty trajectories (chunk indices after the "
                           "existing ones, starts N_f ..., same chunk size) for the cells with se(E_PS) > 0.2 at "
                           "N_f = 400; merged into the same cells by scripts/h_import_perlmutter.py"})
    return parts


def cmd_parts():
    parts = build_parts()
    for dev, p in parts.items():
        old = HP.part_path(dev, TAG)
        if os.path.exists(old):
            prev = load(old)
            if prev.get("canary"):
                p["canary"] = prev["canary"]
        dump(p, HP.part_path(dev, TAG))
        log(f"part {rel(HP.part_path(dev, TAG))}: {p['n_chunks']} chunks, {p['shots']} trajectories, predicted "
            f"{p['predicted_desktop_thread_s'] / 3600:.2f} desktop core-h")
    return parts


def cmd_canary():
    """Run A: src/h_chunk.run_chunk in a fresh process; run B: scripts/h_run_chunks.py --canary-only on the p03 part
    (the Perlmutter runner's own canary path, with A's array hashes as the expected values)."""
    parts = build_parts()
    spec = dict(CANARY, cell=CELL)
    dev = spec["device"]
    part = parts[dev]
    if not any(c[0] == spec["cid"] and c[1] == spec["chunk"] and c[2] == spec["start"] for c in part["chunks"]):
        raise AssertionError("the canary's production twin is not a p03 chunk")
    outA = os.path.join(HP.OUTD, "canary_desktop_n4", "runA")
    outB = os.path.join(HP.OUTD, "canary_desktop_n4", "runB")
    fA = HK.chunk_file(outA, CELL, dev, spec["cid"], spec["chunk"], "canary")
    fB = HK.chunk_file(outB, CELL, dev, spec["cid"], spec["chunk"], "canary")
    for f in (fA, fB):
        for ext in (".npz", ".json"):
            if os.path.exists(f[:-4] + ext):
                os.remove(f[:-4] + ext)
    py = sys.executable
    code = ("import sys; sys.path.insert(0, %r); import h_chunk as HK; "
            "m = HK.run_chunk(%r, %r, %r, %d, %d, %d, %r, tag='canary'); print(m['timing_s']['total'])"
            % (os.path.join(STUDY, "src"), CELL, dev, spec["cid"], spec["chunk"], spec["start"], spec["shots"], outA))
    t0 = time.time()
    pA = subprocess.run([py, "-c", code], capture_output=True, text=True, cwd=STUDY)
    tA = time.time() - t0
    if pA.returncode != 0:
        raise RuntimeError(f"canary run A failed:\n{pA.stderr[-3000:]}")
    hA = HK.array_hashes(fA)
    part["canary"] = dict(spec, expected_arrays=hA, expected_from=rel(CANARY_N4))
    dump(part, HP.part_path(dev, TAG))
    t0 = time.time()
    pB = subprocess.run([py, os.path.join(HERE, "h_run_chunks.py"), "--canary-only", HP.part_path(dev, TAG),
                         "--out", outB], capture_output=True, text=True, cwd=ROOT)
    tB = time.time() - t0
    if pB.returncode not in (0, 1):
        raise RuntimeError(f"canary run B failed (rc {pB.returncode}):\n{pB.stderr[-3000:]}")
    resB = json.loads(pB.stdout)
    hB = HK.array_hashes(fB)
    mA, mB = load(fA[:-4] + ".json"), load(fB[:-4] + ".json")
    per = {k: hA[k]["sha256"] == hB.get(k, {}).get("sha256") for k in hA}
    ok = bool(per) and all(per.values()) and set(hA) == set(hB) and all(r["all_identical"] for r in resB)
    import h_ansatz as HA
    out = {"what": "N4 doubling package canary: one p03 chunk's twin (tag canary) run twice on the desktop, bit for bit",
           "label": HK.LABEL, "canary": spec,
           "production_twin": {"part": rel(HP.part_path(dev, TAG)), "chunk": [spec["cid"], spec["chunk"], spec["start"]],
                               "note": "the production chunk of the same id has a different seed (tag '' vs 'canary')"},
           "run_A": {"how": "src/h_chunk.run_chunk in a fresh python process", "wall_s": tA,
                     "chunk_total_s": mA["timing_s"]["total"], "s_per_trajectory": mA["timing_s"]["per_shot"],
                     "init_s": mA["timing_s"]["init"], "peak_rss_MiB": mA["peak_rss_MiB"],
                     "seed_simulator": mA["seed_simulator"], "file": rel(fA), "arrays": hA},
           "run_B": {"how": "scripts/h_run_chunks.py --canary-only <p03 part> (perlmutter/run_chunks.run_canary through "
                            "the patched cpu_chunk, spawned worker)", "wall_s": tB,
                     "chunk_total_s": mB["timing_s"]["total"], "s_per_trajectory": mB["timing_s"]["per_shot"],
                     "init_s": mB["timing_s"]["init"], "peak_rss_MiB": mB["peak_rss_MiB"],
                     "seed_simulator": mB["seed_simulator"], "file": rel(fB), "arrays": hB, "runner_report": resB},
           "arrays_identical": per, "status": "PASS" if ok else "FAIL",
           "rule": "every array of the chunk .npz (w, e, a, b, nf, support, bound) has the same sha256 in both runs",
           "values": {"P0": mA["P0"], "clean_E": mA["clean_E"], "E_ansatz": mA["E_ansatz"], "trajectories": mA["shots"]},
           "machine_note": "desktop cores 14-17, one thread per process (taskset), MemoryMax 6G scope",
           "provenance": HA.provenance()}
    dump(out, CANARY_N4)
    log(f"canary: {out['status']} {per}; run A {tA:.1f} s, run B {tB:.1f} s")
    return out


def estimate(parts):
    """Node-hours from the two measured Perlmutter jobs (telemetry), scaled by predicted desktop thread-seconds.
    HPD cells: job 62826485 (3200 trajectories, 0.4192 node-h, rate 1.283 x desktop prediction); HD L3 cells: job
    62826486 (571 trajectories, 0.1069 node-h, rate 0.546).  A prediction, not a measurement."""
    imp = os.path.join(STUDY, "results", "h", "perlmutter", "import")
    tel1 = load(os.path.join(imp, "h_vqe_dupflux_2x4", "raw", "telemetry", "62826485.json"))
    tel2 = load(os.path.join(imp, "h_vqe_dupflux_2x4_hd_l3", "raw", "telemetry", "62826486.json"))
    man1 = load(os.path.join(imp, "h_vqe_dupflux_2x4", "raw", "manifest.json"))
    man2 = load(os.path.join(imp, "h_vqe_dupflux_2x4_hd_l3", "raw", "manifest.json"))
    T_hpd = sum(c[4] for p in parts.values() for c in p["chunks"] if "_HPD_" in c[0])
    T_hd = sum(c[4] for p in parts.values() for c in p["chunks"] if "_HD_" in c[0])
    r1, r2 = tel1["rate_perlmutter_over_desktop_prediction"], tel2["rate_perlmutter_over_desktop_prediction"]
    thread_s = T_hpd * r1 + T_hd * r2
    ideal_h = thread_s / (HP.WORKERS_ASSUMED * 3600)
    eff1 = tel1["thread_seconds"] / (tel1["wall_s"] * HP.WORKERS_ASSUMED)
    by_job = (man1["jobs"][0]["node_hours"] * T_hpd / tel1["predicted_desktop_thread_seconds_of_run_chunks"]
              + man2["jobs"][0]["node_hours"] * T_hd / tel2["predicted_desktop_thread_seconds_of_run_chunks"])
    longest = max(c[4] for p in parts.values() for c in p["chunks"])
    return {"rule": "node-hours of the two finished jobs scaled by predicted desktop thread-seconds of each family "
                    "(HPD: job 62826485, HD L3: job 62826486); one job packs both families, so this is an upper-ish "
                    "figure for the tail, and the cross-check ideal = thread-s / (128 x 3600 x parallel efficiency "
                    "of job 62826485)",
            "desktop_predicted_thread_h": {"HPD": T_hpd / 3600, "HD_L3": T_hd / 3600},
            "measured_rates_perlmutter_over_desktop_prediction": {"62826485_HPD": r1, "62826486_HD_L3": r2},
            "parallel_efficiency_job_62826485": eff1,
            "node_hours_scaled_from_jobs": by_job,
            "node_hours_ideal_cross_check": ideal_h / eff1,
            "longest_chunk_desktop_s": longest,
            "node_hours_estimate": by_job,
            "walltime_cap_h": 1.5,
            "caveat": "heavy-tailed trajectory times: other seeds can move one job's wall time by tens of percent; "
                      "the walltime 01:30:00 caps the spend at 1.5 node-hours (the runner starts no chunk predicted to "
                      "end later than walltime - 600 s)",
            "finished_jobs": {"62826485": {"node_hours": man1["jobs"][0]["node_hours"], "wall_s": tel1["wall_s"]},
                              "62826486": {"node_hours": man2["jobs"][0]["node_hours"], "wall_s": tel2["wall_s"]}}}


def cmd_entry(parts=None):
    import h_ansatz as HA
    parts = parts or {d: load(HP.part_path(d, TAG)) for d in HP.DEVICES if os.path.exists(HP.part_path(d, TAG))}
    if not parts[CANARY["device"]].get("canary"):
        raise AssertionError("run the canary first (the part has no canary block)")
    est = estimate(parts)
    sb = os.path.join(STUDY, "perlmutter", "sbatch", "h_vqe_cpu.sbatch")
    sb_sha = HK.sha256_file(sb)
    if sb_sha != HK.sha256_file(HP.SBATCH_PROPOSED):
        raise AssertionError("proposed sbatch differs from the committed one")
    man_p = os.path.join(HK.EXPORT_ROOT, CELL, "manifest.json")
    man = load(man_p)
    if man["code_sha256"] != HK.code_hashes():
        raise AssertionError("the H chunk code differs from the export manifest: the Perlmutter runner would refuse")
    entry = {"id": ENTRY_ID, "enabled": False, "mode": "submit", "commit": "TO_FILL", "runner": HP.RUNNER,
             "sbatch": HP.SBATCH_REPO, "parts": [rel(HP.part_path(d, TAG), ROOT) for d in HP.DEVICES if d in parts],
             "out": "$SCRATCH/h_vqe_out", "walltime": WALLTIME, "max_followups": 2, "followup_mode": "reactive",
             "export_name": ENTRY_ID + "_out",
             "note": ("Workstream H, N4 doubling (PLAN-H-vqe.md section 4; owner decision 'Double on Perlmutter'): "
                      "noisy VQE dupflux 2x4 class A v2, %d more faulty trajectories per cell for the %d cells with "
                      "se(E_PS) > 0.2 at N_f = 400 (HPD L2, L3 and HD L3, both devices; Helios-1 B0 HD L3 was doubled "
                      "earlier), %d chunks, %d trajectories; chunk indices continue the existing ones, same export and "
                      "manifest as h_vqe_dupflux_2x4.  Predicted %.2f node-hours from jobs 62826485 / 62826486 "
                      "(walltime cap 1.5).  OPTIMISTIC FOR VQE.  Disabled until the owner enables it."
                      % (400, len(doubling_cells()), sum(p["n_chunks"] for p in parts.values()),
                         sum(p["shots"] for p in parts.values()), est["node_hours_estimate"]))}
    # validate_request needs a 40-hex sha: once with HEAD standing in for TO_FILL, once literally
    stand_in = dict(entry, commit=HP.git_head())
    val = HP.validate_entry(stand_in)
    try:
        import g_autopilot as G
        cfg = dict(G.DEFAULTS)
        cfg.update({"SCRATCH": "/pscratch/sd/d/digonto", "OUT_PREFIX": "/pscratch/sd/d/digonto"})
        G.validate_request(cfg, entry)
        literal = {"valid": True}
    except ValueError as exc:
        literal = {"valid": False, "error": str(exc)}
    # planned chunks vs existing ones
    import g_autopilot as G
    keys = G.planned_chunks(ROOT, stand_in)
    taken = existing_chunk_keys()
    taken_p3 = {k for k in taken if taken[k] == "desktop chunk tree" or taken[k] == "imported extract"
                or "__p01" in taken[k] or "__p02" in taken[k]}
    coll = sorted(k for k in keys if (k[1], k[2], k[3]) in taken_p3)
    out = {"what": "N4 doubling: proposed request entry for perlmutter/auto/requests.json (NOT applied; enabled false)",
           "label": HK.LABEL, "entry": entry,
           "validation": {"with_commit_standing_in_for_TO_FILL": val,
                          "with_commit_literally_TO_FILL": literal,
                          "note": "validate_request demands a full 40-hex commit, so TO_FILL fails exactly that "
                                  "check and nothing else; the stand-in run uses the current HEAD for the commit",
                          "planned_chunks": len(keys), "collisions_with_existing_chunk_ids": coll,
                          "sbatch_sha256_committed": sb_sha,
                          "sbatch_walltime_note": "the sbatch header says -t 03:00:00; the autopilot submits with "
                                                  "-t <entry.walltime> (g_autopilot.py), so 01:30:00 overrides it; "
                                                  "h_perlmutter's sbatch_walltime_matches_entry is therefore false by "
                                                  "design here"},
           "node_hour_estimate": est,
           "canary": {"file": rel(CANARY_N4), "status": load(CANARY_N4)["status"] if os.path.exists(CANARY_N4) else None},
           "parts": {d: {"file": rel(HP.part_path(d, TAG)), "sha256": HK.sha256_file(HP.part_path(d, TAG)),
                         "chunks": p["n_chunks"], "trajectories": p["shots"]} for d, p in parts.items()},
           "actions_before_enabling": [
               "commit the new files (perlmutter/parts/h_vqe_dupflux_2x4__*__p03.json, scripts/h_n4_package.py, "
               "scripts/h_import_perlmutter.py) and set entry.commit to that full sha (TO_FILL now)",
               "the sbatch is unchanged: perlmutter/sbatch/h_vqe_cpu.sbatch sha256 %s (already allowlisted for the "
               "earlier h_vqe requests)" % sb_sha,
               "owner sets enabled true and pushes; after the export lands on origin/perlmutter-results run "
               "scripts/h_import_perlmutter.py n4-verify / n4-merge (see its docstring)"],
           "provenance": HA.provenance()}
    dump(out, ENTRY_N4)
    log(f"entry {rel(ENTRY_N4)}: chunks {len(keys)}, collisions {len(coll)}, stand-in valid "
        f"{val['with_runner_allowed']}, literal {literal}; node-h {est['node_hours_estimate']:.2f}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["parts", "canary", "entry", "all"])
    a = ap.parse_args()
    os.makedirs(HP.OUTD, exist_ok=True)
    if a.cmd in ("parts", "all"):
        cmd_parts()
    if a.cmd in ("canary", "all"):
        if cmd_canary()["status"] != "PASS":
            return 1
    if a.cmd in ("entry", "all"):
        cmd_entry()
    return 0


if __name__ == "__main__":
    sys.exit(main())

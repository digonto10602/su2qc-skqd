#!/usr/bin/env python3
"""Predict, from the fused op lists alone, which of the 150 production 2x4 readbacks of report 002 are wrong, and with
which values; then (stage --compare) check the prediction against the production records.

Stage predict (default): for each circuit of 2x4_classA_v2 and 2x4_classB_v2, take the fused op list probed for its
reference (results/2x4/<fam>/fused_ops/<ref k=1>.json; the gate structure is k-independent), run the Python port of
Aer's cache-blocking pass (blocking_model.py; n = 28, blocking 26, measurement-sampling path), and predict
  readback(idx) = psi_exact[z(idx)],  z = layout^{-1} o exec_map applied to the bits of idx,
with psi_exact the exact Krylov state (targets.target, zero off the codewords).  The predicted state check uses the
production bar (c2x4.evaluate BAR_DEV, BAR_LEAK).  Writes results/2x4/predictions.json (no production data is read).
Stage compare: reads compressed_noiseless_v1/results/2x4/<fam>/per_circuit/<cid>.json/.npz (the production readback
and its pass flag) and the probe readbacks, and writes results/2x4/prediction_vs_production.json.

Run: cd /home/digimonk/Projects/su2qc-skqd && PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python \
       -B aer_readback_bug_v1/scripts/predict_2x4.py [--compare]
"""
import argparse
import datetime
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "compressed_noiseless_v1", "scripts"))
import blocking_model as BM  # noqa: E402
import noiseless_compressed as NC  # noqa: E402

import numpy as np  # noqa: E402

OUT = os.path.join(os.path.dirname(HERE), "results", "2x4")
PROD = os.path.join(ROOT, "compressed_noiseless_v1", "results", "2x4")
FAMS = ["classA_v2", "classB_v2"]


def cycles(lay):
    seen, cyc = set(), []
    for i in range(len(lay)):
        if i in seen or lay[i] == i:
            continue
        c, j = [], i
        while j not in seen:
            seen.add(j)
            c.append(j)
            j = lay[j]
        cyc.append(c)
    return cyc


def lookup(ints_sorted, order, vals, z):
    kk = np.minimum(np.searchsorted(ints_sorted, z), len(ints_sorted) - 1)
    ok = ints_sorted[kk] == z
    return np.where(ok, vals[order[kk]], 0), ok


def phase_dev(a, b):
    ov = np.vdot(b, a)
    ph = np.angle(ov) if abs(ov) > 0 else 0.0
    return float(np.abs(a * np.exp(-1j * ph) - b).max())


def model_for(fam, cid_probe, n):
    p = os.path.join(OUT, NC.short(fam), "fused_ops", cid_probe + ".json")
    d = json.load(open(p))
    m = BM.CacheBlockingModel(n, 26, sample_measure=True)
    out = m.optimize(d["ops"])
    s = [x for x in BM.execute_maps(out, n) if x["name"] == "save_amplitudes"][0]
    swaps = [o["qubits"] for o in out[:next(i for i, o in enumerate(out) if o["name"] == "save_amplitudes")]
             if o["name"] == "swap_chunk"]
    return s, swaps, p


def predict(args):
    import targets
    from c2x4.evaluate import BAR_DEV, BAR_LEAK
    L = 4
    mdl = targets.model(L)
    ints, n = np.asarray(mdl["ints"], dtype=np.int64), int(mdl["n"])
    order = np.argsort(ints)
    si = ints[order]
    ids4, ids5 = NC.id_order(L)
    res = {"what": "prediction of the blocked save_amplitudes readback from the fused op list only",
           "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "git_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True,
                                        text=True).stdout.strip(),
           "bar": {"BAR_DEV": BAR_DEV, "BAR_LEAK": BAR_LEAK}, "families": {}}
    pred_dir = os.path.join(OUT, "predicted_readback")
    os.makedirs(pred_dir, exist_ok=True)
    for which in FAMS:
        fam = NC.family_names(L, which)[0]
        first = {}
        for cid in ids4 + ids5:
            twoB, ref, k = NC.parse(cid)
            first.setdefault((twoB, ref), cid)
        rows = {}
        for cid in ids4 + ids5:
            twoB, ref, k = NC.parse(cid)
            s, swaps, src = model_for(fam, first[(twoB, ref)], n)
            tgt = targets.target(L, twoB, ref, k)
            pred, z_in = BM.predict_readback(lambda z: lookup(si, order, tgt, z)[0], ints, s)
            ex = NC.compare_states(pred, tgt)
            lay = s["layout"]
            rows[cid] = {"op_list_from": os.path.relpath(src, ROOT), "chunk_swaps_before_save": swaps,
                         "layout_cycles": cycles(lay), "layout_is_involution": all(len(c) <= 2 for c in cycles(lay)),
                         "exec_map_equals_layout_inverse": all(s["exec_map"][lay[i]] == i for i in range(n)),
                         "predicted_vs_exact": ex,
                         "predicted_fail": bool(not (ex["max_abs_dpsi_phase_aligned"] < BAR_DEV
                                                     and abs(ex["leakage"]) < BAR_LEAK))}
            np.save(os.path.join(pred_dir, f"{NC.short(fam)}__{cid}.npy"), pred)
        res["families"][NC.short(fam)] = {
            "predicted_fail": sorted(c for c, r in rows.items() if r["predicted_fail"]),
            "n_predicted_fail": sum(r["predicted_fail"] for r in rows.values()), "circuits": rows}
        print(NC.short(fam), "predicted fail:", res["families"][NC.short(fam)]["predicted_fail"])
    with open(os.path.join(OUT, "predictions.json"), "w") as f:
        json.dump(res, f, indent=1)


def compare(args):
    pred = json.load(open(os.path.join(OUT, "predictions.json")))
    out = {"what": "predictions.json vs the production records of report 002 and the probe readbacks",
           "predictions_created_utc": pred["created_utc"], "families": {}}
    for fam_s, fd in pred["families"].items():
        rows = {}
        for cid, r in fd["circuits"].items():
            pj = os.path.join(PROD, fam_s, "per_circuit", cid + ".json")
            d = json.load(open(pj))
            key = "vs_exact_gpu_readback" if "vs_exact_gpu_readback" in d else "vs_exact"
            prod_fail = not d[key]["pass"]
            a = np.load(os.path.join(PROD, fam_s, "per_circuit", cid + ".npz"))["amplitudes"]
            p = np.load(os.path.join(OUT, "predicted_readback", f"{fam_s}__{cid}.npy"))
            row = {"production_fail": prod_fail, "predicted_fail": r["predicted_fail"],
                   "agree": prod_fail == r["predicted_fail"],
                   "production_readback_vs_prediction_maxabs_phase_aligned": phase_dev(a, p),
                   "production_readback_max_abs_dpsi": d[key]["max_abs_dpsi_phase_aligned"]}
            pr = os.path.join(OUT, fam_s, "probe_readback", cid + ".npz")
            if os.path.exists(pr):
                b = np.load(pr)["amplitudes"]
                row["probe_readback_vs_prediction_maxabs_phase_aligned"] = phase_dev(b, p)
                row["probe_readback_vs_production_readback_maxabs"] = float(np.abs(b - a).max())
            rows[cid] = row
        out["families"][fam_s] = {
            "n": len(rows), "n_agree": sum(r["agree"] for r in rows.values()),
            "production_fail": sorted(c for c, r in rows.items() if r["production_fail"]),
            "predicted_fail": fd["predicted_fail"],
            "worst_production_vs_prediction": max(r["production_readback_vs_prediction_maxabs_phase_aligned"]
                                                  for r in rows.values()),
            "circuits": rows}
        print(fam_s, {k: v for k, v in out["families"][fam_s].items() if k != "circuits"})
    with open(os.path.join(OUT, "prediction_vs_production.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()
    compare(a) if a.compare else predict(a)

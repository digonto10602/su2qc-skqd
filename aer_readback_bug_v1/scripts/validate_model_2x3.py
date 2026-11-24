#!/usr/bin/env python3
"""Validate the mechanism on the 55 compressed 2x3 class-A circuits (20 qubits).

For every circuit and every blocking size in --blocks: run Aer (CPU, fp64, fusion on as in production, fusion_verbose
to obtain the exact fused op list that enters the cache-blocking pass) with save_amplitudes on the codewords in front
of the terminal measurements (the production driver's combined_circuit); separately run it unblocked with
save_statevector (the reference, same global phase).  The Python port (blocking_model.py) takes ONLY the fused op
list and predicts the readback as sv[z(idx)].  Recorded: Aer readback vs exact, model vs Aer, whether the true layout
at the save is an involution, and the readback bit permutation layout^2.  For B = 18 the stored GPU readbacks of
report 002 (compressed_noiseless_v1/results/gpu_semantics_2x3/amp_b18 and cpu_amp_b17 / cpu_amp_b19) are also compared
with the model.

Run: cd /home/digimonk/Projects/su2qc-skqd && PYTHONPATH=$PWD/src taskset -c 14-17 \
       ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/validate_model_2x3.py --blocks 17 18 19
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "compressed_noiseless_v1", "scripts"))
import blocking_model as BM  # noqa: E402
import noiseless_compressed as NC  # noqa: E402
import noiseless_compressed_gpu as G  # noqa: E402

import numpy as np  # noqa: E402

OLD = os.path.join(ROOT, "compressed_noiseless_v1", "results", "gpu_semantics_2x3")
OLD_DIRS = {17: "cpu_amp_b17", 18: "amp_b18", 19: "cpu_amp_b19"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", type=int, nargs="+", default=[17, 18, 19])
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    import qiskit_aer
    from qiskit_aer import AerSimulator
    import targets
    L = 3
    fam = NC.family_names(L, "classA")[0]
    ids4, ids5 = NC.id_order(L)
    cids = ids4 + ids5
    if args.limit:
        cids = cids[:args.limit]
    model = targets.model(L)
    ints = np.asarray(model["ints"], dtype=np.int64)
    n = int(model["n"])
    base = dict(method="statevector", device="CPU", precision="double", zero_threshold=1e-13,
                max_parallel_threads=args.threads)
    sv_sim = AerSimulator(**base)
    basis = sv_sim.configuration().basis_gates
    rows = {}
    t0 = time.time()
    for cid in cids:
        circ, md = NC.get_circuit(L, fam, cid)
        uni = circ.remove_final_measurements(inplace=False)
        uni.save_statevector(label="sv")
        sv = np.asarray(sv_sim.run(uni, shots=1).result().data(0)["sv"])
        tgt = targets.target(L, *NC.parse(cid))
        cc, _ = G.combined_circuit(circ, ints, basis)
        rows[cid] = {"unblocked_vs_exact": NC.compare_states(sv[ints], tgt)["max_abs_dpsi_phase_aligned"]}
        for B in args.blocks:
            sim = AerSimulator(**base, blocking_enable=True, blocking_qubits=B, fusion_verbose=True)
            r = sim.run(cc, shots=8, seed_simulator=1).result()
            r0 = r.results[0]
            amp = np.asarray(r0.data.amplitudes, dtype=np.complex128)
            ops = BM.ops_from_fusion_verbose(r0.metadata["fusion"]["output_ops"])
            m = BM.CacheBlockingModel(n, B, sample_measure=True)
            out = m.optimize(ops)
            s = [x for x in BM.execute_maps(out, n) if x["name"] == "save_amplitudes"][0]
            pred, z = BM.predict_readback(lambda zz: sv[zz], ints, s)
            lay = s["layout"]
            sq = [lay[lay[i]] for i in range(n)]
            cyc = []
            seen = set()
            for i in range(n):
                if i in seen or lay[i] == i:
                    continue
                c, j = [], i
                while j not in seen:
                    seen.add(j)
                    c.append(j)
                    j = lay[j]
                cyc.append(c)
            row = {"aer_vs_exact_maxabs": float(np.abs(amp - sv[ints]).max()),
                   "aer_vs_model_maxabs": float(np.abs(amp - pred).max()),
                   "model_predicts_wrong": bool(np.abs(pred - sv[ints]).max() > 1e-10),
                   "layout_cycles": cyc, "layout_is_involution": all(len(c) <= 2 for c in cyc),
                   "readback_bitperm_layout_squared": sq,
                   "n_chunk_swaps_before_save": sum(1 for o in out[:out.index(next(o for o in out if o['name'] == 'save_amplitudes'))]
                                                    if o["name"] == "swap_chunk"),
                   "n_fused_ops": len(ops), "aer_cacheblocking_md": r0.metadata.get("cacheblocking")}
            p_old = os.path.join(OLD, OLD_DIRS.get(B, "-"), "2x3", "2x3_classA", "per_circuit", cid + ".npz")
            if os.path.exists(p_old):
                a_old = np.load(p_old)["amplitudes"]
                # stored runs: same circuit, same settings; the global phase is the circuit's own, so compare directly
                row["report002_readback_vs_model_maxabs"] = float(np.abs(a_old - pred).max())
                row["report002_readback_vs_this_cpu_readback_maxabs"] = float(np.abs(a_old - amp).max())
            rows[cid][f"b{B}"] = row
        print(cid, {B: (rows[cid][f'b{B}']['aer_vs_exact_maxabs'] > 1e-10, f"{rows[cid][f'b{B}']['aer_vs_model_maxabs']:.1e}",
                        rows[cid][f'b{B}']['layout_cycles']) for B in args.blocks}, f"{time.time() - t0:.0f}s", flush=True)
    summ = {}
    for B in args.blocks:
        rr = [rows[c][f"b{B}"] for c in cids]
        summ[f"b{B}"] = {
            "n": len(rr), "aer_wrong (>1e-10)": sum(r["aer_vs_exact_maxabs"] > 1e-10 for r in rr),
            "model_predicts_wrong": sum(r["model_predicts_wrong"] for r in rr),
            "prediction_agrees": sum((r["aer_vs_exact_maxabs"] > 1e-10) == r["model_predicts_wrong"] for r in rr),
            "worst_aer_vs_model": max(r["aer_vs_model_maxabs"] for r in rr),
            "wrong_iff_not_involution": sum((r["aer_vs_exact_maxabs"] > 1e-10) == (not r["layout_is_involution"]) for r in rr),
            "worst_report002_readback_vs_model": max((r.get("report002_readback_vs_model_maxabs", -1) for r in rr)),
            "n_with_report002_readback": sum("report002_readback_vs_model_maxabs" in r for r in rr)}
    res = {"what": "model (blocking_model.py, from the fused op list only) vs Aer save_amplitudes at 2x3 class A",
           "aer": qiskit_aer.__version__, "family": fam, "n_qubits": n, "n_codewords": int(len(ints)),
           "settings": {**base, "blocking_enable": True, "fusion_verbose": True, "shots": 8, "seed_simulator": 1},
           "git_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True,
                                        text=True).stdout.strip(),
           "summary": summ, "circuits": rows, "wall_s": time.time() - t0}
    print(json.dumps(summ, indent=1))
    os.makedirs(os.path.join(os.path.dirname(HERE), "results"), exist_ok=True)
    with open(os.path.join(os.path.dirname(HERE), "results", f"validate_model_2x3_aer{qiskit_aer.__version__}.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()

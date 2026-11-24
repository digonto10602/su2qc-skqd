#!/usr/bin/env python3
"""Workarounds for the cache-blocked save_amplitudes bug, verified on the 55 compressed 2x3 class-A circuits.

W1 'corrected index map' (keeps save_amplitudes and blocking):
   run 1: the production combined circuit (save_amplitudes on the codewords before the measurements) with
          fusion_verbose=True; the Python port of the blocking pass (blocking_model.py) gives the bit map
          c = layout^{-1} o exec_map that Aer applies to every requested index (Aer returns psi[c(idx)]).
   if c fixes every requested index: run 1's readback is already right (accepted, and checked here).
   else run 2: the same circuit with save_amplitudes on c^{-1}(codewords) (the blocking pass ignores the index
          values, so c is unchanged; asserted from run 2's own fused op list) -> Aer returns psi[codewords].
W2 'save_statevector' under blocking (correct: a restore of the qubit order is inserted before it; costs a full
   2^n copy, 16 MiB at 20 qubits, 4 GiB at 28).
Every readback is compared with the exact Krylov state at the production bar.

Run: cd /home/digimonk/Projects/su2qc-skqd && PYTHONPATH=$PWD/src taskset -c 14-17 \
       ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/workaround_2x3.py --block 18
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


def readback_map(r0, n, B):
    """Bit map c (bit i of the requested index -> bit c[i] of the logical index Aer actually reads)."""
    ops = BM.ops_from_fusion_verbose(r0.metadata["fusion"]["output_ops"])
    out = BM.CacheBlockingModel(n, B, sample_measure=True).optimize(ops)
    s = [x for x in BM.execute_maps(out, n) if x["name"] == "save_amplitudes"][0]
    inv = [0] * n
    for lq, pq in enumerate(s["layout"]):
        inv[pq] = lq
    return [inv[s["exec_map"][i]] for i in range(n)]


def with_indices(circ, idx):
    cc = circ.copy_empty_like()
    done = False
    for inst in circ.data:
        if inst.operation.name == "measure" and not done:
            cc.save_amplitudes([int(x) for x in idx], label="amplitudes")
            done = True
        cc.append(inst)
    return cc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--block", type=int, default=18)
    ap.add_argument("--device", default="CPU")
    ap.add_argument("--threads", type=int, default=4)
    args = ap.parse_args()
    import qiskit_aer
    from qiskit_aer import AerSimulator
    import targets
    from c2x4.evaluate import BAR_DEV, BAR_LEAK
    L = 3
    fam = NC.family_names(L, "classA")[0]
    ids4, ids5 = NC.id_order(L)
    mdl = targets.model(L)
    ints = np.asarray(mdl["ints"], dtype=np.int64)
    n = int(mdl["n"])
    kw = dict(method="statevector", device=args.device, precision="double", zero_threshold=1e-13,
              max_parallel_threads=args.threads, blocking_enable=True, blocking_qubits=args.block,
              fusion_verbose=True)
    if args.device == "GPU":
        kw["cuStateVec_enable"] = False
    sim = AerSimulator(**kw)
    basis = sim.configuration().basis_gates

    def check(a, tgt):
        ex = NC.compare_states(a, tgt)
        ex["pass"] = bool(ex["max_abs_dpsi_phase_aligned"] < BAR_DEV and abs(ex["leakage"]) < BAR_LEAK)
        return ex

    rows = {}
    t0 = time.time()
    for cid in ids4 + ids5:
        twoB, ref, k = NC.parse(cid)
        tgt = targets.target(L, twoB, ref, k)
        circ, _ = NC.get_circuit(L, fam, cid)
        cc, _ = G.combined_circuit(circ, ints, basis)
        r0 = sim.run(cc, shots=8, seed_simulator=1).result().results[0]
        a1 = np.asarray(r0.data.amplitudes)
        c = readback_map(r0, n, args.block)
        z = BM.permute_bits(ints, c)
        row = {"plain_save_amplitudes": check(a1, tgt), "readback_bit_map": c,
               "map_fixes_requested_indices": bool(np.array_equal(z, ints))}
        if row["map_fixes_requested_indices"]:
            row["W1"] = {"runs": 1, **check(a1, tgt)}
        else:
            cinv = [0] * n
            for i, ci in enumerate(c):
                cinv[ci] = i
            idx2 = BM.permute_bits(ints, cinv)
            r2 = sim.run(with_indices(circ, idx2), shots=8, seed_simulator=1).result().results[0]
            c2 = readback_map(r2, n, args.block)
            row["W1"] = {"runs": 2, "map_unchanged_in_run2": c2 == c, **check(np.asarray(r2.data.amplitudes), tgt)}
        uni = circ.remove_final_measurements(inplace=False)
        uni.save_statevector(label="sv")
        sv = np.asarray(sim.run(uni, shots=1).result().data(0)["sv"])
        row["W2_save_statevector"] = check(sv[ints], tgt)
        rows[cid] = row
        print(cid, row["plain_save_amplitudes"]["pass"], row["W1"]["runs"], row["W1"]["pass"],
              row["W2_save_statevector"]["pass"], f"{time.time() - t0:.0f}s", flush=True)
    summ = {"n": len(rows),
            "plain_pass": sum(r["plain_save_amplitudes"]["pass"] for r in rows.values()),
            "W1_pass": sum(r["W1"]["pass"] for r in rows.values()),
            "W1_second_run_needed": sum(r["W1"]["runs"] == 2 for r in rows.values()),
            "W1_worst_dpsi": max(r["W1"]["max_abs_dpsi_phase_aligned"] for r in rows.values()),
            "W1_map_unchanged_in_run2": all(r["W1"].get("map_unchanged_in_run2", True) for r in rows.values()),
            "W2_pass": sum(r["W2_save_statevector"]["pass"] for r in rows.values()),
            "W2_worst_dpsi": max(r["W2_save_statevector"]["max_abs_dpsi_phase_aligned"] for r in rows.values())}
    print(json.dumps(summ, indent=1))
    res = {"what": "workarounds W1 (model-corrected indices) and W2 (save_statevector) at 2x3 class A",
           "aer": qiskit_aer.__version__, "settings": kw, "bar": {"BAR_DEV": BAR_DEV, "BAR_LEAK": BAR_LEAK},
           "git_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True,
                                        text=True).stdout.strip(),
           "summary": summ, "circuits": rows}
    p = os.path.join(os.path.dirname(HERE), "results", f"workaround_2x3_b{args.block}_{args.device}.json")
    with open(p, "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()

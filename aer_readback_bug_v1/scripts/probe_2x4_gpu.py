#!/usr/bin/env python3
"""28-qubit probe: obtain the fused op list that enters Aer's cache-blocking pass, one circuit per reference.

Same Aer settings as the production run of report 002 (noiseless_compressed_gpu.make_sim: GPU, fp64, cuStateVec off,
4 threads, blocking_qubits 26, zero_threshold 1e-13) plus fusion_verbose=True; the same combined circuit
(save_amplitudes on the 37165 codewords in front of the terminal measurements); shots = 1.  Per circuit it writes
results/2x4/<family>/fused_ops/<cid>.json (op names, qubits, exact-diagonal flag of fused unitaries; matrices dropped)
and results/2x4/<family>/probe_readback/<cid>.npz (the save_amplitudes values of this run, NOT read by the predictor).
The gate structure of a reference's circuits is identical for k = 1..5 (results/structure_2x4_*.json), so k = 1 is
probed per reference; --extra adds further circuit ids to test that the fused list does not depend on k.

Run (GPU, ~13 min):
  cd /home/digimonk/Projects/su2qc-skqd && systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 --quiet \
    env PYTHONPATH=$PWD/src taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B \
    aer_readback_bug_v1/scripts/probe_2x4_gpu.py --extra 2x4_classA_v2:B0_ref281_k3 2x4_classB_v2:B1_ref103_k4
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

OUT = os.path.join(os.path.dirname(HERE), "results", "2x4")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=["classA_v2", "classB_v2"])
    ap.add_argument("--extra", nargs="*", default=[])
    args = ap.parse_args()
    import qiskit_aer
    from qiskit_aer import AerSimulator
    import targets
    L = 4
    kw = dict(method="statevector", device="GPU", precision="double", cuStateVec_enable=False,
              max_parallel_threads=4, blocking_enable=True, blocking_qubits=26, zero_threshold=G.CHOP,
              fusion_verbose=True)
    sim = AerSimulator(**kw)
    basis = sim.configuration().basis_gates
    ints = targets.model(L)["ints"]
    ids4, ids5 = NC.id_order(L)
    jobs = []
    for which in args.families:
        fam = NC.family_names(L, which)[0]
        seen = set()
        for cid in ids4 + ids5:
            twoB, ref, k = NC.parse(cid)
            if (twoB, ref) not in seen:
                seen.add((twoB, ref))
                jobs.append((fam, cid))
    for e in args.extra:
        f, cid = e.split(":")
        jobs.append((NC.family_names(L, f.replace("2x4_", ""))[0], cid))
    commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True,
                            text=True).stdout.strip()
    t0 = time.time()
    for fam, cid in jobs:
        d = os.path.join(OUT, NC.short(fam))
        os.makedirs(os.path.join(d, "fused_ops"), exist_ok=True)
        os.makedirs(os.path.join(d, "probe_readback"), exist_ok=True)
        pj = os.path.join(d, "fused_ops", cid + ".json")
        if os.path.exists(pj):
            continue
        circ, md = NC.get_circuit(L, fam, cid)
        cc, _ = G.combined_circuit(circ, ints, basis)
        ts = time.time()
        r = sim.run(cc, shots=1, seed_simulator=1).result()
        dt = time.time() - ts
        if not r.success:
            raise RuntimeError(f"{cid}: {r.status}")
        r0 = r.results[0]
        ops = BM.ops_from_fusion_verbose(r0.metadata["fusion"]["output_ops"])
        meta = {k: v for k, v in r0.metadata.items() if k != "fusion"}
        meta["fusion"] = {k: v for k, v in r0.metadata["fusion"].items() if k != "output_ops"}
        np.savez_compressed(os.path.join(d, "probe_readback", cid + ".npz"),
                            amplitudes=np.asarray(r0.data.amplitudes, dtype=np.complex128))
        with open(pj, "w") as f:
            json.dump({"family": fam, "cid": cid, "aer": qiskit_aer.__version__, "settings": kw, "shots": 1,
                       "seed_simulator": 1, "git_commit": commit, "run_s": dt, "aer_metadata": meta,
                       "n_ops": len(ops), "ops": ops}, f)
        print(f"{NC.short(fam)} {cid}: {len(ops)} fused ops, {dt:.1f} s [{time.time() - t0:.0f} s]", flush=True)


if __name__ == "__main__":
    main()

"""Tester 009: independent check of fenc.sim.apply (vs qiskit Statevector on the GLOBAL circuit), fenc.counts, S2 settings.
Seed family 9_000_000 + i (the builder used 1000 + i).  Writes scratch/tester/sim_counts_009.json."""
import json
import pathlib
import sys

import numpy as np

STUDY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STUDY / "src"))
import fenc  # noqa
from fenc import counts, paths, sim
from fenc.terms import TermCircuit
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

out = {}


def rand_circ(rng, n, ng):
    qc = QuantumCircuit(n)
    for _ in range(ng):
        r = rng.integers(0, 7)
        q = [int(x) for x in rng.permutation(n)]
        if r == 0:
            [qc.h, qc.x, qc.z, qc.s, qc.sdg, qc.t, qc.tdg, qc.sx][rng.integers(8)](q[0])
        elif r == 1:
            qc.rz(float(rng.uniform(-4, 4)), q[0])
        elif r == 2:
            qc.u(*[float(v) for v in rng.uniform(-3, 3, 3)], q[0])
        elif r == 3 and n >= 2:
            [qc.cx, qc.cz, qc.swap][rng.integers(3)](q[0], q[1])
        elif r == 4 and n >= 2:
            qc.cp(float(rng.uniform(-4, 4)), q[0], q[1])
        elif r == 5 and n >= 3:
            [qc.ccx, qc.ccz][rng.integers(2)](q[0], q[1], q[2])
        elif r == 6 and n >= 3:
            qc.rccx(q[0], q[1], q[2])
    qc.global_phase = float(rng.uniform(-2, 2))
    return qc


maxerr, maxslack_err, n_dirty = 0.0, 0.0, 0
NT = 40
for i in range(NT):
    rng = np.random.default_rng(9_000_000 + i)
    k = int(rng.integers(2, 6)); na = int(rng.integers(0, 5)); ns = int(rng.integers(0, 4))
    ng = k + ns
    qubits = [int(x) for x in rng.permutation(ng)[:k]]
    qc = rand_circ(rng, k + na, int(rng.integers(8, 45)))
    tc = TermCircuit(circuit=qc, qubits=qubits, n_anc=na)
    ncol = int(rng.integers(1, 4))
    keys, cols, amps = [], [], []
    for c in range(ncol):
        sel = rng.choice(1 << ng, size=int(rng.integers(1, (1 << ng) + 1)), replace=False)
        for kk in sel:
            keys.append(int(kk)); cols.append(c); amps.append(complex(rng.normal(), rng.normal()))
    keys, cols, amps = np.array(keys, dtype=np.int64), np.array(cols, dtype=np.int64), np.array(amps)
    K, C, A, slack = sim.apply(tc, keys, cols, amps, ncol)
    # global circuit: data wires on qubits[i]; ancillas on ng .. ng+na-1; map local wire w -> global
    gmap = qubits + [ng + j for j in range(na)]
    G = QuantumCircuit(ng + na, global_phase=qc.global_phase)
    for inst in qc.data:
        G.append(inst.operation, [gmap[qc.find_bit(q).index] for q in inst.qubits])
    got = np.zeros((ncol, 1 << ng), dtype=complex)
    np.add.at(got, (C, K), A)
    for c in range(ncol):
        v = np.zeros(1 << (ng + na), dtype=complex)
        m = cols == c
        np.add.at(v, keys[m], amps[m])
        o = Statevector(v).evolve(G).data
        clean, dirty = o[: 1 << ng], o[1 << ng:]
        e = np.abs(got[c] - clean).max()
        d = np.linalg.norm(dirty)
        maxerr = max(maxerr, e)
        maxslack_err = max(maxslack_err, abs(slack[c] - d))
        n_dirty += d > 1e-6
out["apply"] = {"n_circuits": NT, "max_abs_err": float(maxerr), "max_slack_err": float(maxslack_err),
                "n_columns_with_dirty_ancilla": int(n_dirty), "seed_family": "9_000_000+i"}
print("apply:", out["apply"])

# --- counts.logical on vendored build_UB vs vendored UB.json
from su2plaq.circuits import spinnet as sn, twelve as tw
from su2plaq.metrics.cliffordt import t_table
res, tres = {}, {}
for name, mod in (("twelve", tw), ("spinnet", sn)):
    qc = mod.build_UB(0.61)
    got = counts.logical(qc)
    meta = json.load(open(paths.VENDOR / "results" / name / "UB.json"))["metrics"]
    d = meta["logical"]
    keys5 = ("cx", "n_rot", "t_fixed", "depth", "qubits")
    res[name] = {"got": {k: got[k] for k in keys5}, "vendored": {k: d[k] for k in keys5},
                 "angle_independent_cx": counts.logical(mod.build_UB(0.17))["cx"] == got["cx"],
                 "raw_count_ops_cx": int(qc.count_ops().get("cx", 0))}
    res[name]["match"] = res[name]["got"] == res[name]["vendored"]
    st = [r for r in meta["t_table"] if r["eps"] == 1e-6]
    tres[name] = {"got": counts.t_count(qc, 1e-6), "stored": st[0]["t_total"] if st else None}
out["logical"] = res
out["t_count"] = tres
print("logical:", json.dumps(res, indent=1))
print("t_count:", tres)

# --- cz_all_to_all settings vs the package (gate S2 -> skqd.circuits_qiskit.transpile_counts, gate_ENC_compare.tcounts)
import inspect
from skqd import circuits_qiskit as cq
sig = inspect.signature(cq.transpile_counts)
out["s2_defaults"] = {"basis": list(sig.parameters["basis"].default), "coupling_map": sig.parameters["coupling_map"].default,
                      "optimization_level": sig.parameters["optimization_level"].default, "seed": sig.parameters["seed"].default,
                      "fenc_basis": counts.CZ_BASIS, "fenc_level": counts.CZ_LEVEL}
print("s2_defaults:", out["s2_defaults"])
from qiskit import transpile
rng = np.random.default_rng(9_100_000)
qc = rand_circ(rng, 6, 60)
eq = []
for seed in (7, 8, 9):
    a = counts.cz_all_to_all(qc, seed)
    tq = transpile(qc, basis_gates=list(sig.parameters["basis"].default), coupling_map=None,
                   optimization_level=sig.parameters["optimization_level"].default, seed_transpiler=seed)
    eq.append({"seed": seed, "cz": a["cz"], "cz_ref": int(tq.count_ops().get("cz", 0)), "depth": a["depth"], "depth_ref": tq.depth(),
               "deterministic": a == counts.cz_all_to_all(qc, seed)})
out["cz_eq_random"] = eq
print("cz_eq_random:", eq)
# the real thing: the same circuit through the package's own transpile_counts (IR route) vs counts.cz_all_to_all (qiskit route)
from skqd.circuits_ir import gate_counts  # noqa
from skqd import circuits_ir  # noqa
sn_qc = sn.build_UB(0.61)
czs = [counts.cz_all_to_all(sn_qc, s)["cz"] for s in (7, 7, 8, 9)]
out["spinnet_UB_cz_seed7_7_8_9"] = czs
print("spinnet UB cz seeds 7,7,8,9:", czs)
json.dump(out, open(STUDY / "scratch" / "tester" / "sim_counts_009.json", "w"), indent=1, default=str)

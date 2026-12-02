"""IonQ Forte cost of the duplicated-flux class A and class B cells (2x3, 2x4), same formulas as scripts/b1_costs.py.

Gate counts: each plan circuit's Quantinuum package file (pytket JSON: Rz, PhasedX, ZZPhase, Measure; angles in
half-turns) is rewritten to qiskit (Rz(a)->rz(pi a); PhasedX(a,b)->rz(-pi b) rx(pi a) rz(pi b); ZZPhase(a)->rzz(pi a)),
then counted by scripts/b1_cost_counts.native_counts after transpile(basis rz,sx,x,rzz, opt 3, seed 7), exactly as B1.
Run (coding env, cores 15-17): python explain/data/ionq_dupflux_costs.py explain/data/ionq_dupflux_costs.json
Shots / f: results/plan/shot_plan_e.json rows with device ionq_forte (and ionq_tempo for 1/f only), role 'plan'.
"""
import gzip, json, math, os, sys, time
STUDY = "/home/digimonk/Projects/su2qc-skqd/noisy_encodings_skqd_v1"
sys.path.insert(0, os.path.join(STUDY, "scripts"))
import b1_costs as C
from b1_cost_counts import native_counts
from qiskit import QuantumCircuit, transpile

PK = os.path.join(STUDY, "packages", "quantinuum")
DIRS = {"dupflux_classA_2x3": "2x3/dupflux_classA", "dupflux_classB_2x3": "2x3/dupflux_classB",
        "dupflux_classA_v2_2x4": "2x4/dupflux_classA_v2", "dupflux_classB_v2_2x4": "2x4/dupflux_classB_v2"}


def load(cell, cid):
    p = os.path.join(PK, DIRS[cell], cid.split("_")[0], cid + ".json")
    d = json.load(gzip.open(p + ".gz")) if not os.path.exists(p) else json.load(open(p))
    n = len(d["qubits"])
    qc = QuantumCircuit(n, n)
    for c in d["commands"]:
        t = c["op"]["type"]; q = [a[1][0] for a in c["args"] if a[0] == "q"]
        a = [float(x) * math.pi for x in c["op"].get("params", [])]
        if t == "Rz":
            qc.rz(a[0], q[0])
        elif t == "PhasedX":
            qc.rz(-a[1], q[0]); qc.rx(a[0], q[0]); qc.rz(a[1], q[0])
        elif t == "ZZPhase":
            qc.rzz(a[0], q[0], q[1])
        elif t == "Measure":
            qc.measure(q[0], [b[1][0] for b in c["args"] if b[0] == "c"][0])
        else:
            raise ValueError(t)
    return qc


P = C.prices()
plan = json.load(open(os.path.join(STUDY, "results", "plan", "shot_plan_e.json")))
rows = [r for r in plan["rows"] if r["role"] == "plan"]
out = {"what": __doc__, "prices": P, "cells": {}}
for cell in DIRS:
    t0 = time.time()
    res = {}
    for sec in ("B=0", "B=1"):
        fr = [r for r in rows if r["cell"] == cell and r["sector"] == sec and r["device"] == "ionq_forte"]
        tempo = {r["circuit"]: r["inv_f"] for r in rows if r["cell"] == cell and r["sector"] == sec
                 and r["device"] == "ionq_tempo"}
        s = dict(n_circuits=len(fr), shots_a=0, shots_b=0, braket_a=0.0, braket_mit_a=0.0, azure_on_a=0.0,
                 azure_off_a=0.0, braket_b=0.0, azure_b=0.0, max_inv_f=0.0, max_inv_f_tempo=0.0, zz=[], n1q=[],
                 wires=sorted({r["n_wires"] for r in fr}))
        for r in fr:
            g, g2, zz = native_counts(transpile(load(cell, r["circuit"]), basis_gates=["rz", "sx", "x", "rzz"],
                                                optimization_level=3, seed_transpiler=7))
            n1 = g + g2
            s["zz"].append(zz); s["n1q"].append(n1)
            a, b = r["N_noiseless"], r["N_noisy"]
            s["shots_a"] += a; s["shots_b"] += b
            s["braket_a"] += P["braket_usd_per_task"] + P["braket_usd_per_shot"] * a
            s["braket_mit_a"] += P["braket_usd_per_task"] + P["braket_usd_per_shot"] * max(a, P["braket_mitigation_min_shots"])
            s["braket_b"] += P["braket_usd_per_task"] + P["braket_usd_per_shot"] * b
            s["azure_on_a"] += C.azure(n1, zz, a, P, True)
            s["azure_off_a"] += C.azure(n1, zz, a, P, False)
            s["azure_b"] += C.azure(n1, zz, b, P, True)
            s["max_inv_f"] = max(s["max_inv_f"], r["inv_f"])
            s["max_inv_f_tempo"] = max(s["max_inv_f_tempo"], tempo[r["circuit"]])
        s["usable_b"] = s["max_inv_f"] <= C.USABLE_INV_F
        res[sec] = s
    out["cells"][cell] = res
    print(cell, f"{time.time() - t0:.0f}s", {k: (v["shots_a"], round(v["braket_a"]), round(v["azure_on_a"]),
          round(v["braket_b"]), round(v["azure_b"]), f'{v["max_inv_f"]:.3g}', min(v["zz"]), max(v["zz"]))
          for k, v in res.items()}, flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)

"""Test B1 at 2x3, dupflux class A: how the circuits change when the diagonal block (mass + electric) is dropped.

For every plan circuit (k <= 4, both sectors; families.get_family('compressed_circuit_llm_2x3_classA')):
  * the circuit is [prepare: one X per set reference bit] [diag: 37 gates] [hop0..hop6, plaq0, plaq1] [measure]
    (segment table of explain/data/dupflux_2x3_circuits.json; the skeleton is the same for every circuit);
    the no-diag circuit removes the 37 gates after the prepare X gates.  Checks: the removed gates are exactly
    {cx: 16, p: 19, cp: 2} in every circuit, and prepare + diag maps |0...0> to the reference basis state times a
    phase (statevector of those 40 gates: |amplitude on the reference| = 1).  The rest of the circuit is identical,
    so the outcome probabilities of the two circuits are identical (max |dp| reported = 1 - |amplitude|^2).
  * counts: logical 2q / 1q / 2q depth; native (campaign compile noise_models.native_circuit 'quantinuum',
    used for Quantinuum and IonQ): ZZ (rzz) and PhasedX counts; clean fraction f (noise_models.analytic_f) on
    quantinuum_h2_2, quantinuum_helios_1, ionq_forte; real-device shots N' = ceil(N_c / f / 100) * 100 with N_c from
    noisy_encodings_skqd_v1/results/plan/shot_plan_e.json.

Run from the repo root (coding env, cores 15-17):
  nice -n 10 taskset -c 15-17 ~/miniforge3/envs/coding/bin/python explain/data/make_b1_nodiag_2x3.py
Writes explain/data/b1_nodiag_2x3.json and .js.
"""
import json
import math
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "noisy_encodings_skqd_v1", "src"))
import a_common as A  # noqa: E402  (sets sys.path for families, noise_models)
import families as F  # noqa: E402
import noise_models as nm  # noqa: E402
from qiskit import QuantumCircuit  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402

FAM = "compressed_circuit_llm_2x3_classA"
N_DIAG = 37
DIAG_OPS = {"cx": 16, "p": 19, "cp": 2}
DEVS = ["quantinuum_h2_2", "quantinuum_helios_1", "ionq_forte"]
plan = json.load(open(os.path.join(ROOT, "noisy_encodings_skqd_v1", "results", "plan", "shot_plan_e.json")))
Nc = {r["circuit"]: r["N_noiseless"] for r in plan["rows"]
      if r["cell"] == "dupflux_classA_2x3" and r["role"] == "plan" and r["device"] == "quantinuum_h2_2"}


def unitary_part(qc):
    u = QuantumCircuit(qc.num_qubits)
    for ins in qc.data:
        if ins.operation.name in ("measure", "barrier"):
            continue
        u.append(ins.operation, [qc.find_bit(q).index for q in ins.qubits])
    return u


def depth2q(qc):
    lay = [0] * qc.num_qubits
    for ins in qc.data:
        if ins.operation.num_qubits == 2:
            a, b = (qc.find_bit(q).index for q in ins.qubits)
            lay[a] = lay[b] = max(lay[a], lay[b]) + 1
    return max(lay)


def counts(qc, n_data):
    u = unitary_part(qc)
    nat, _ = nm.native_circuit(qc, "quantinuum")
    ops = nat.count_ops()
    out = {"n_2q": sum(1 for i in u.data if i.operation.num_qubits == 2),
           "n_1q": sum(1 for i in u.data if i.operation.num_qubits == 1),
           "depth_2q": depth2q(u), "native_zz": int(ops.get("rzz", 0)),
           "native_1q": int(sum(v for k_, v in ops.items() if k_ not in ("rzz", "measure", "barrier"))), "f": {}}
    for d in DEVS:
        out["f"][d] = nm.analytic_f(nat, d, n_data)["f"]
    return out, u


rows = []
t0 = time.time()
for cid, qc, md in F.get_family(FAM):
    if cid not in Nc:
        continue
    ref_bits = int(md["reference_bits"])
    npre = bin(ref_bits).count("1")
    data = list(qc.data)
    assert all(data[i].operation.name == "x" for i in range(npre)), cid
    diag = data[npre:npre + N_DIAG]
    got = {}
    for ins in diag:
        got[ins.operation.name] = got.get(ins.operation.name, 0) + 1
    assert got == DIAG_OPS, (cid, got)
    nod = qc.copy_empty_like()
    for ins in data[:npre] + data[npre + N_DIAG:]:
        nod.append(ins)
    full, _uf = counts(qc, int(md["n_qubits"]))
    nodg, _un = counts(nod, int(md["n_qubits"]))
    pre = QuantumCircuit(qc.num_qubits)
    for ins in data[:npre + N_DIAG]:
        pre.append(ins.operation, [qc.find_bit(q).index for q in ins.qubits])
    amp = Statevector(pre).data[ref_bits]
    dp = float(1.0 - abs(amp) ** 2)
    r = {"circuit": cid, "sector": "B=%d" % (int(md["twoB"]) // 2), "reference": int(md["reference"]), "k": int(md["k"]),
         "N_c": Nc[cid], "diag_phase_rad": float(__import__("cmath").phase(amp)), "with_diag": full, "without_diag": nodg, "max_abs_dprob": dp}
    for v in (full, nodg):
        v["N_noisy"] = {d: int(math.ceil(Nc[cid] / v["f"][d] / 100 - 1e-12) * 100) for d in DEVS}
    rows.append(r)
    print(cid, full["n_2q"], nodg["n_2q"], full["native_zz"], nodg["native_zz"],
          {d: round(nodg["f"][d] / full["f"][d], 4) for d in DEVS}, f"dp {dp:.1e}", f"{time.time() - t0:.0f}s", flush=True)

tot = {}
for lab in ("with_diag", "without_diag"):
    tot[lab] = {d: sum(r[lab]["N_noisy"][d] for r in rows) for d in DEVS}
out = {"what": __doc__, "family": FAM, "n_circuits": len(rows), "rows": rows, "N_noisy_totals": tot,
       "N_c_total": sum(r["N_c"] for r in rows), "max_abs_dprob_all": max(r["max_abs_dprob"] for r in rows),
       "git_commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                    text=True).stdout.strip(),
       "script": "explain/data/make_b1_nodiag_2x3.py", "wall_s": time.time() - t0}
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, "b1_nodiag_2x3.json"), "w"), indent=1)
open(os.path.join(here, "b1_nodiag_2x3.js"), "w").write("// generated by make_b1_nodiag_2x3.py; do not edit\nwindow.B1ND = "
                                                       + json.dumps(out).replace("<", "\\u003c") + ";\n")
print("totals", tot, "max dp", out["max_abs_dprob_all"])

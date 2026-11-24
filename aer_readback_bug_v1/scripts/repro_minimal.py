#!/usr/bin/env python3
"""Minimal reproducer of the Aer cache-blocking save_amplitudes bug + factor study + randomized model check.

Part 1 (minimal): 3 qubits, blocking_qubits = 2.  The cache-blocking pass needs two chunk swaps, (1,2) then (0,2),
whose product is a 3-cycle of the qubit layout; save_amplitudes then reads the wrong amplitudes, save_statevector is
right.  Part 2 (factors): one factor changed at a time.  Part 3 (random): 300 random circuits (n = 4..6, blocking
2..n-1); for each the Python port of the pass (blocking_model.py) predicts the readback from the op list alone; the
prediction is compared with Aer's save_amplitudes and with the correct statevector.

Run (either env):
  taskset -c 14-17 ~/miniforge3/envs/skqd-gpu/bin/python -B aer_readback_bug_v1/scripts/repro_minimal.py
  taskset -c 14-17 ~/miniforge3/envs/coding/bin/python  -B aer_readback_bug_v1/scripts/repro_minimal.py
Writes aer_readback_bug_v1/results/repro_minimal_<aer version>.json
"""
import json
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blocking_model as BM  # noqa: E402

import numpy as np  # noqa: E402
import qiskit  # noqa: E402
import qiskit_aer  # noqa: E402
from qiskit import QuantumCircuit  # noqa: E402
from qiskit_aer import AerSimulator  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(os.path.dirname(HERE), "results")


def run(qc, block, readback_first=False, sq=False, extra_sv_before=False, measure=True, idx=None):
    """qc: unitary part.  Appends [save_statevector('sv_pre')] save_amplitudes(idx) [measure] save_statevector('sv')."""
    n = qc.num_qubits
    idx = list(range(2 ** n)) if idx is None else list(idx)
    c = qc.copy()
    if extra_sv_before:
        c.save_statevector(label="sv_pre")
    if sq:
        c.save_amplitudes_squared(idx, label="amp")
    else:
        c.save_amplitudes(idx, label="amp")
    if not measure:
        c.save_statevector(label="sv")
    else:
        c.measure_all()
    opts = dict(method="statevector", device="CPU", precision="double", zero_threshold=1e-13, max_parallel_threads=1)
    if block:
        opts.update(blocking_enable=True, blocking_qubits=block)
    r = AerSimulator(**opts).run(c, shots=16, seed_simulator=7).result()
    d = r.data(0)
    return np.asarray(d["amp"]), r.results[0].metadata


def exact(qc):
    from qiskit.quantum_info import Statevector
    return Statevector(qc).data


def predict(qc, block, n_extra_save=False):
    ops = BM.ops_from_qiskit(qc)
    if n_extra_save:
        ops.append({"name": "save_statevector", "qubits": list(range(qc.num_qubits))})
    ops.append({"name": "save_amplitudes", "qubits": list(range(qc.num_qubits))})
    ops += [{"name": "measure", "qubits": [q]} for q in range(qc.num_qubits)]
    m = BM.CacheBlockingModel(qc.num_qubits, block, sample_measure=True)
    out = m.optimize(ops)
    if out is None:
        return None, None
    saves = BM.execute_maps(out, qc.num_qubits)
    s = [x for x in saves if x["name"] == "save_amplitudes"][0]
    return s, out


def bitperm_from(amp, psi, n):
    """Bit permutation P with amp[x] = psi[P(x)], found from the 1-bit indices of a generic state."""
    P = []
    for i in range(n):
        hit = [k for k in range(n) if abs(amp[1 << i] - psi[1 << k]) < 1e-12]
        P.append(hit[0] if len(hit) == 1 else None)
    return P


def generic_1q(qc, rng, q):
    qc.u(*rng.uniform(0.2, 2.9, 3), q)


def minimal_circuit():
    qc = QuantumCircuit(3)
    for q, (a, b, c) in enumerate([(0.3, 0.7, 1.1), (1.3, 0.2, 0.5), (0.9, 1.7, 0.4)]):
        qc.u(a, b, c, q)
    qc.rxx(0.8, 0, 2)
    qc.rxx(1.1, 1, 2)
    for q, (a, b, c) in enumerate([(0.6, 0.1, 0.9), (0.4, 1.9, 0.3), (1.2, 0.8, 0.6)]):
        qc.u(a, b, c, q)
    return qc


def main():
    ver = qiskit_aer.__version__
    res = {"aer": ver, "qiskit": qiskit.__version__, "python": platform.python_version(),
           "git_commit": subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], capture_output=True,
                                        text=True).stdout.strip()}
    # ---------------- part 1: minimal
    qc = minimal_circuit()
    psi = exact(qc)
    amp_b0, _ = run(qc, 0)
    amp_b2, md = run(qc, 2)
    s, out = predict(qc, 2)
    pred, _ = BM.predict_readback(lambda z: psi[z], np.arange(8), s)
    res["minimal"] = {
        "circuit": "u(0),u(1),u(2); rxx(0.8) q0,q2; rxx(1.1) q1,q2; u(0),u(1),u(2); save_amplitudes(0..7); measure_all",
        "blocking_qubits": 2, "aer_metadata_cacheblocking": md.get("cacheblocking"),
        "max_abs_unblocked_minus_exact": float(np.abs(amp_b0 - psi).max()),
        "max_abs_blocked_minus_exact": float(np.abs(amp_b2 - psi).max()),
        "max_abs_blocked_minus_model_prediction": float(np.abs(amp_b2 - pred).max()),
        "readback_bit_permutation_P (amp[x] = psi[P(x)], bit i -> bit P[i])": bitperm_from(amp_b2, psi, 3),
        "model_blocked_ops": [o["name"] + str(o["qubits"]) for o in out if o["name"] in ("swap_chunk", "swap", "save_amplitudes")],
        "model_true_layout_logical_to_physical": s["layout"], "model_executor_qubit_map": s["exec_map"],
        "model_transpiler_mapped_op_qubits": s["op_qubits"],
        "exact": [[float(v.real), float(v.imag)] for v in psi],
        "blocked_readback": [[float(v.real), float(v.imag)] for v in amp_b2]}
    print(json.dumps({k: v for k, v in res["minimal"].items() if k not in ("exact", "blocked_readback")}, indent=1))

    # ---------------- part 2: factors (one at a time, same minimal circuit unless noted)
    fac = {}
    a, _ = run(qc, 2, measure=False)
    fac["no_measurement_after_save"] = float(np.abs(a - psi).max())
    a, _ = run(qc, 2, sq=True)
    fac["save_amplitudes_squared"] = float(np.abs(a - np.abs(psi) ** 2).max())
    perm = [5, 0, 3, 7, 1, 6, 2, 4]
    a, _ = run(qc, 2, idx=perm)
    fac["index_order_permuted"] = float(np.abs(a - psi[perm]).max())
    a, _ = run(qc, 2, extra_sv_before=True)
    s2, _ = predict(qc, 2, n_extra_save=True)
    p2, _ = BM.predict_readback(lambda z: psi[z], np.arange(8), s2)
    fac["save_statevector_before_save_amplitudes"] = {"vs_exact": float(np.abs(a - psi).max()),
                                                      "vs_model": float(np.abs(a - p2).max()),
                                                      "model_layout": s2["layout"], "model_exec_map": s2["exec_map"]}
    one = QuantumCircuit(3)       # one chunk swap only: layout is a transposition (an involution)
    for q in range(3):
        one.u(0.3 + q, 0.5 * q + 0.1, 0.7, q)
    one.rxx(0.8, 0, 2)
    for q in range(3):
        one.u(0.2 * q + 0.4, 1.1, 0.3 * q, q)
    a, _ = run(one, 2)
    s1, _ = predict(one, 2)
    fac["single_chunk_swap"] = {"vs_exact": float(np.abs(a - exact(one)).max()), "model_layout": s1["layout"],
                                "model_exec_map": s1["exec_map"]}
    inside = QuantumCircuit(3)    # nothing ever needs qubit 2 inside the chunk: no chunk swap at all
    for q in range(2):
        inside.u(0.3 + q, 0.5 * q + 0.1, 0.7, q)
    inside.rxx(0.8, 0, 1)
    inside.t(2)                   # diagonal: blockable anywhere (cacheblocking.hpp:741-765)
    inside.cx(2, 1)               # control outside the chunk is allowed (target_qubits: only the target counts)
    a, _ = run(inside, 2)
    s0, _ = predict(inside, 2)
    fac["no_chunk_swap_needed"] = {"vs_exact": float(np.abs(a - exact(inside)).max()), "model_layout": s0["layout"]}
    res["factors"] = fac
    print(json.dumps(fac, indent=1))

    # ---------------- part 3: random circuits, model prediction vs Aer
    rng = np.random.default_rng(20261124)
    rows = []
    for t in range(300):
        n = int(rng.integers(4, 7))
        B = int(rng.integers(2, n))
        qc = QuantumCircuit(n)
        for q in range(n):
            generic_1q(qc, rng, q)
        for _ in range(int(rng.integers(2, 12))):
            kind = rng.integers(0, 4)
            a_, b_ = rng.choice(n, 2, replace=False)
            if kind == 0:
                qc.rxx(rng.uniform(0.2, 2.9), int(a_), int(b_))
            elif kind == 1:
                qc.cx(int(a_), int(b_))
            elif kind == 2:
                generic_1q(qc, rng, int(a_))
            else:
                qc.rzz(rng.uniform(0.2, 2.9), int(a_), int(b_))
            generic_1q(qc, rng, int(b_))
        psi = exact(qc)
        amp, md = run(qc, B)
        s, _ = predict(qc, B)
        pred, _ = BM.predict_readback(lambda z: psi[z], np.arange(2 ** n), s)
        lay = s["layout"]
        inv = all(lay[lay[i]] == i for i in range(n))
        rows.append({"n": n, "B": B, "wrong": bool(np.abs(amp - psi).max() > 1e-12),
                     "model_predicts_wrong": bool(np.abs(pred - psi).max() > 1e-12),
                     "max_abs_aer_minus_model": float(np.abs(amp - pred).max()),
                     "layout_is_involution": inv, "layout": lay, "exec_map": s["exec_map"]})
    agree = sum(r["wrong"] == r["model_predicts_wrong"] for r in rows)
    exact_match = sum(r["max_abs_aer_minus_model"] < 1e-12 for r in rows)
    n_wrong = sum(r["wrong"] for r in rows)
    inv_ok = sum((not r["layout_is_involution"]) == r["model_predicts_wrong"] for r in rows)
    exec_is_inverse = sum(all(r["exec_map"][r["layout"][i]] == i for i in range(r["n"])) for r in rows)
    res["random"] = {"n_circuits": len(rows), "n_wrong_readback": n_wrong,
                     "pass_fail_prediction_agrees": agree, "values_equal_model_to_1e-12": exact_match,
                     "wrong_iff_layout_not_involution (on model prediction)": inv_ok,
                     "executor_map_equals_inverse_of_true_layout": exec_is_inverse, "rows": rows}
    print({k: v for k, v in res["random"].items() if k != "rows"})
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"repro_minimal_aer{ver}.json"), "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()

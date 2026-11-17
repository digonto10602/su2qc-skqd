"""M3 -- gate counts (METHODS section 9) -- step 3.1.

Logical counts always come from the vendored level-0 lowering (`su2plaq.metrics.logical`), never from raw `count_ops`
(macro gates ccx, rccx, cry, ... are counted lowered).  The CZ count follows gate S2 / ENC_compare exactly:
transpile(basis_gates = rz, sx, x, cz; optimization_level = 3; seed_transpiler = seed; no coupling map).
"""
from __future__ import annotations

from . import paths

paths.ensure()

CZ_BASIS = ["rz", "sx", "x", "cz"]
CZ_LEVEL = 3


def logical(circuit) -> dict:
    """cx, n_rot, t_fixed, depth, qubits (+ the lowered gate counts) of su2plaq.metrics.logical.logical_metrics."""
    from su2plaq.metrics.logical import logical_metrics

    m = logical_metrics(circuit)
    return {"cx": int(m["cx"]), "n_rot": int(m["n_rot"]), "t_fixed": int(m["t_fixed"]), "depth": int(m["depth"]),
            "qubits": int(m["qubits"]), "gates": {k: int(v) for k, v in m["gates"].items()}}


def t_count(circuit, eps: float = 1e-6) -> int:
    """T(eps) = T_fixed + sum over rotations of the pygridsynth T count (Ross-Selinger, arXiv:1403.2975)."""
    from su2plaq.metrics.cliffordt import pygridsynth_tcount
    from su2plaq.metrics.logical import logical_metrics

    m = logical_metrics(circuit)
    return int(m["t_fixed"] + sum(pygridsynth_tcount(th, eps) for th in m["rz_angles"]))


def cz_all_to_all(circuit, seed: int) -> dict:
    """Qiskit level 3 to {rz, sx, x, cz} without coupling map: cz count, depth, two-qubit depth, plus one-qubit counts."""
    from qiskit import transpile

    tq = transpile(circuit, basis_gates=CZ_BASIS, optimization_level=CZ_LEVEL, seed_transpiler=int(seed))
    ops = {k: int(v) for k, v in tq.count_ops().items()}
    return {
        "cz": ops.get("cz", 0),
        "depth": int(tq.depth()),
        "depth_2q": int(tq.depth(lambda inst: inst.operation.num_qubits == 2)),
        "n_1q": ops.get("sx", 0) + ops.get("x", 0),
        "rz": ops.get("rz", 0),
        "ops": ops,
        "seed": int(seed),
    }

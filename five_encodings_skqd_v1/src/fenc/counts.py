"""M3 -- gate counts (METHODS section 9) -- step 3.1."""
from __future__ import annotations


def logical(circuit) -> dict:
    """cx, n_rot, t_fixed, depth, qubits from su2plaq.metrics.logical.logical_metrics."""
    raise NotImplementedError("fenc.counts.logical: plan 002 step 3.1")


def t_count(circuit, eps: float = 1e-6) -> int:
    """T(eps) = T_fixed + sum of pygridsynth T counts (su2plaq.metrics.cliffordt)."""
    raise NotImplementedError("fenc.counts.t_count: plan 002 step 3.1")


def cz_all_to_all(circuit, seed: int) -> dict:
    """Qiskit level 3 to rz/sx/x/cz without coupling map: cz, depth, depth_2q."""
    raise NotImplementedError("fenc.counts.cz_all_to_all: plan 002 step 3.1")

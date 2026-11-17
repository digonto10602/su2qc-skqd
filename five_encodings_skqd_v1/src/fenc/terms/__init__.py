"""Term circuits (plan 002 section 4.3).  `TermCircuit` is defined here; per-encoding builders live in the submodules."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TermCircuit:
    """circuit: qiskit QuantumCircuit on len(qubits) + n_anc wires; wire i < len(qubits) is data qubit qubits[i] of the
    codec register; ancilla wires come after and are |0> before and after."""
    circuit: object
    qubits: list
    n_anc: int
    meta: dict = field(default_factory=dict)


def _builder(name: str):
    if name == "twelve":
        from . import twelve as mod
    elif name == "spinnet":
        from . import spinnet as mod
    elif name == "lsh":
        from . import lsh as mod
    else:
        raise ValueError(f"unknown encoding {name!r}")
    return mod


def build_term(name, Lx, kind, index, theta, g2, m=None, variant="general") -> TermCircuit:
    """exp(-i theta H_gamma) for gamma = (kind in 'diag', 'hop', 'plaq'; index); variant 'general' or 'compressed'."""
    if kind not in ("diag", "hop", "plaq"):
        raise ValueError(f"unknown term kind {kind!r}")
    return _builder(name).build_term(Lx, kind, index, theta, g2, m, variant)


def build_prepare(name, Lx, basis_index) -> TermCircuit:
    """|0...0> -> |enc(basis state)>."""
    return _builder(name).build_prepare(Lx, basis_index)


def build_step(name, Lx, theta, g2, m=None, variant="general") -> list:
    """The coarse step as a list of TermCircuit applied in list order (diag, hop_*, plaq_*)."""
    return _builder(name).build_step(Lx, theta, g2, m, variant)


__all__ = ["TermCircuit", "build_term", "build_prepare", "build_step"]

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


def term_sequence(Lx) -> list:
    """[(kind, index)] in the order of `fenc.ks.group_names(Lx)` = skqd.krylov.term_groups ('diag', 'hop0', ..., 'plaq0', ...); every group is
    one term (one link or one plaquette), so there is no ordering inside a group."""
    from .. import ks

    out = []
    for g in ks.group_names(int(Lx)):
        if g == "diag":
            out.append(("diag", 0))
        elif g.startswith("hop"):
            out.append(("hop", int(g[3:])))
        elif g.startswith("plaq"):
            out.append(("plaq", int(g[4:])))
        else:
            raise ValueError(f"unknown term group {g!r}")
    return out


def build_step(name, Lx, theta, g2, m=None, variant="general") -> list:
    """The coarse step as a list of TermCircuit applied in list order (diag, hop_*, plaq_*; first group acts first, as
    skqd.krylov.apply_groups).  twelve and spinnet: the term circuits in that order.  lsh: transcoder T, the spin-network terms on the
    transcoded wires, T^dagger (`fenc.terms.lsh.build_step`)."""
    return _builder(name).build_step(Lx, theta, g2, m, variant)


def _plain_step(name, Lx, theta, g2, m, variant) -> list:
    """One TermCircuit per group of `term_sequence`, in order."""
    return [build_term(name, Lx, kind, index, theta, g2, m, variant) for kind, index in term_sequence(Lx)]


__all__ = ["TermCircuit", "build_term", "build_prepare", "build_step", "term_sequence"]

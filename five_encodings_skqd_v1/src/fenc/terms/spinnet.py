"""Term circuits of the spin-network encoding (plan 002 section 4.3) -- step 3.2: diagonal term and preparation.

The register is skqd.codec_dedup.DedupCodec.  Diagonal term and preparation are the package's circuits
(`skqd.circuits_ir.CircuitFactory(model, g2, m, codec=DedupCodec(basis))`: `diag_gates`, `prepare`) translated by
`fenc.terms.ir_qiskit.to_qiskit`; the codec is unit, so the circuits are unsigned.  Hopping and plaquette: steps 3.4, 3.5.
"""
from __future__ import annotations

import functools

from .. import ks
from ..codecs import get_codec
from . import TermCircuit
from .ir_qiskit import to_qiskit


@functools.lru_cache(maxsize=None)
def _factory(Lx: int, g2: float, m: float):
    from skqd.circuits_ir import CircuitFactory

    codec = get_codec("spinnet", Lx)
    return CircuitFactory(ks.model(Lx), g2, m, codec=codec.dedup)


def build_term(Lx, kind, index, theta, g2, m=None, variant="general"):
    if variant != "general":
        raise NotImplementedError("spinnet compressed variant: plan 002 step 4.3")
    m = ks._mass(g2, m)
    n = get_codec("spinnet", Lx).n_qubits
    if kind == "diag":
        gates = _factory(int(Lx), float(g2), float(m)).diag_gates(float(theta))
        construction = "package CircuitFactory.diag_gates (dedup)"
    elif kind == "hop":
        raise NotImplementedError("spinnet hopping: plan 002 step 3.4")
    elif kind == "plaq":
        raise NotImplementedError("spinnet plaquette: plan 002 step 3.5")
    else:
        raise ValueError(kind)
    qc = to_qiskit(gates, n)
    return TermCircuit(circuit=qc, qubits=list(range(n)), n_anc=0,
                       meta={"encoding": "spinnet", "kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2),
                             "m": float(m), "variant": variant, "construction": construction})


def build_prepare(Lx, basis_index):
    codec = get_codec("spinnet", Lx)
    gates = _factory(int(Lx), 4.0, 0.75).prepare(int(basis_index))
    n = codec.n_qubits
    return TermCircuit(circuit=to_qiskit(gates, n), qubits=list(range(n)), n_anc=0,
                       meta={"encoding": "spinnet", "kind": "prepare", "basis_index": int(basis_index),
                             "construction": "X on the codeword bits"})


def build_step(Lx, theta, g2, m=None, variant="general"):
    raise NotImplementedError("spinnet step: plan 002 step 3.8")

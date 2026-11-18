"""Term circuits of the spin-network encoding (plan 002 section 4.3) -- steps 3.2 (diagonal, preparation), 3.4 (hopping), 3.5
(plaquette).

The register is skqd.codec_dedup.DedupCodec.  Diagonal, preparation and hopping are the package's circuits
(`skqd.circuits_ir.CircuitFactory(model, g2, m, codec=DedupCodec(basis))`: `diag_gates`, `prepare`, `hop_gates` = the exact block
synthesis `structured_term_gates`, gates cx / ry / rz / one-qubit unitary / gphase) translated by `fenc.terms.ir_qiskit.to_qiskit`
(one-qubit unitaries become Rz Ry Rz; no `unitary` instruction is emitted); the codec is unit, so the circuits are unsigned.
Hopping circuits act on the term's support only (the data wires are `DedupCodec.support("hop", l)`).  The plaquette is the
vendored general circuit inside the wrapper of `fenc.terms.spinnet_wrap` (V_P^dag U_B(-beta) V_P).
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


def _local(gates, support):
    """Remap the global qubits of IR gates to wires 0..len(support)-1 (support sorted); every gate qubit must be in it."""
    wire = {int(q): i for i, q in enumerate(support)}
    out = []
    for name, qs, par in gates:
        try:
            out.append((name, [wire[int(q)] for q in qs], par))
        except KeyError as e:
            raise AssertionError(f"IR gate {name} acts on qubit {e.args[0]} outside the term support {list(support)}") from None
    return out


def build_term(Lx, kind, index, theta, g2, m=None, variant="general"):
    if variant == "compressed" and kind == "plaq":
        return _plaquette_compressed(Lx, index, theta, g2, m)
    if variant == "compressed" and kind in ("diag", "hop"):
        # variant "compressed" changes the plaquette only (plan 003 step 4.5): the general circuit, gate for gate
        tc = build_term(Lx, kind, index, theta, g2, m, "general")
        tc.meta["variant"] = "compressed"
        return tc
    if variant == "m7":
        # plaquette and diagonal as "compressed"; the hopping circuit of the loop program where it is cheaper (fenc.terms.m7)
        from . import m7

        cur = build_term(Lx, kind, index, theta, g2, m, "compressed")
        return m7.spinnet_hop(Lx, index, theta, g2, m, cur) if kind == "hop" else m7._tag(cur)
    if variant != "general":
        raise ValueError(f"unknown spinnet variant {variant!r}; use 'general', 'compressed' or 'm7'")
    m = ks._mass(g2, m)
    codec = get_codec("spinnet", Lx)
    n = codec.n_qubits
    meta = {"encoding": "spinnet", "kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2),
            "m": float(m), "variant": variant}
    if kind == "diag":
        gates = _factory(int(Lx), float(g2), float(m)).diag_gates(float(theta))
        meta["construction"] = "package CircuitFactory.diag_gates (dedup)"
        return TermCircuit(circuit=to_qiskit(gates, n), qubits=list(range(n)), n_anc=0, meta=meta)
    if kind == "hop":
        sup = sorted(int(q) for q in codec.dedup.support("hop", int(index)))
        gates = _factory(int(Lx), float(g2), float(m)).hop_gates(int(index), float(theta))
        meta["construction"] = "package CircuitFactory.hop_gates (exact block synthesis, structured_term_gates)"
        return TermCircuit(circuit=to_qiskit(_local(gates, sup), len(sup)), qubits=sup, n_anc=0, meta=meta)
    if kind == "plaq":
        from .spinnet_wrap import build_wrapped

        tc = build_wrapped(int(Lx), int(index), float(theta), float(g2))
        tc.meta["m"] = float(m)
        return tc
    raise ValueError(kind)


def _plaquette_compressed(Lx, index, theta, g2, m):
    """exp(-i theta H_plaq_P) = V_P^dag U^{r02-F1-002}(0, -beta) V_P, beta = theta / (2 g^2), the archive program inserted gate for
    gate into the wrapper of `fenc.terms.spinnet_wrap` (plan 003 section 3.1; METHODS sections 5, 7); its 8 outer wires carry no
    gate and are removed.  meta: archive_id, program_sha256, inner_span, inner_wires (see `build_wrapped`)."""
    from ..params import ARCHIVE
    from . import archive
    from .spinnet_wrap import build_wrapped

    eid = ARCHIVE["spinnet"]
    e = archive.entry("spinnet", eid)
    qc, nd, no = archive.program_circuit("spinnet", eid, 0.0, -float(theta) / (2.0 * float(g2)))
    inner, n_anc = archive.strip_outer(qc, nd, no)
    tc = build_wrapped(int(Lx), int(index), float(theta), float(g2),
                       inner=(inner, list(range(nd)), list(range(nd, nd + n_anc))))
    tc.meta.update({"m": float(ks._mass(g2, m)), "variant": "compressed", "archive_id": eid,
                    "program_sha256": e["program_sha256"], "construction": f"wrapped su2qc archive {eid} at (alpha, beta) = (0, -theta/2g^2)"})
    return tc


def build_prepare(Lx, basis_index):
    codec = get_codec("spinnet", Lx)
    gates = _factory(int(Lx), 4.0, 0.75).prepare(int(basis_index))
    n = codec.n_qubits
    return TermCircuit(circuit=to_qiskit(gates, n), qubits=list(range(n)), n_anc=0,
                       meta={"encoding": "spinnet", "kind": "prepare", "basis_index": int(basis_index),
                             "construction": "X on the codeword bits"})


def build_step(Lx, theta, g2, m=None, variant="general"):
    """Coarse step = the term circuits in the order of `fenc.ks.group_names` (diag, hop_*, plaq_*), first group first."""
    from . import _plain_step

    tcs = _plain_step("spinnet", Lx, theta, g2, m, variant)
    for tc in tcs:
        tc.meta["step_construction"] = "terms in group order, no frame change"
    return tcs

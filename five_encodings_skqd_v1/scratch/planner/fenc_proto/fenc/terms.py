"""PLANNER PROTOTYPE of fenc.terms (general variant): twelve and spinnet; lsh raises NotImplementedError."""
import functools, itertools, types
from collections import namedtuple
import numpy as np
import scipy.sparse as sp
from qiskit import QuantumCircuit
from . import ks
from .codecs import get_codec

TermCircuit = namedtuple("TermCircuit", "circuit qubits n_anc meta")

def _m(g2, m):
    return ks.POINTS[float(g2)] if m is None else m

def _ir_to_qc(gates, wire_of, n_wires):
    """skqd IR -> qiskit on local wires, 1-qubit `unitary` gates as ZYZ rotations (no `unitary` instruction)."""
    from qiskit.synthesis import OneQubitEulerDecomposer
    dec = OneQubitEulerDecomposer("ZYZ")
    qc = QuantumCircuit(n_wires)
    for name, qs, par in gates:
        w = [wire_of[q] for q in qs]
        if name in ("x", "z", "h"): getattr(qc, name)(w[0])
        elif name in ("rz", "ry", "p"): getattr(qc, name)(par, w[0])
        elif name == "gphase": qc.global_phase += par
        elif name == "cp": qc.cp(par, w[0], w[1])
        elif name == "cx": qc.cx(w[0], w[1])
        elif name == "unitary":
            assert len(w) == 1
            sub = dec(np.asarray(par))
            qc.global_phase += sub.global_phase
            for inst in sub.data:
                qc.append(inst.operation, [w[0]])
        else:
            raise ValueError(name)
    return qc

# ------------------------------------------------------------------ spin network
@functools.lru_cache(maxsize=None)
def _factory(Lx, g2, m):
    from skqd.circuits_ir import CircuitFactory
    from skqd.codec_dedup import DedupCodec
    M = ks.model(Lx)
    return CircuitFactory(M, g2, m=m, codec=DedupCodec(M.basis))

def _spinnet_term(Lx, kind, index, theta, g2, m):
    c = get_codec("spinnet", Lx); n = c.n_qubits
    if kind == "plaq":
        import sys, os
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
        from proto_spinnet_wrap import wrapped
        from skqd.codec_dedup import DedupCodec
        qc, w = wrapped(ks.model(Lx), DedupCodec(ks.model(Lx).basis), index, theta, g2, "general")
        return TermCircuit(qc, list(range(n)), qc.num_qubits - n, {"construction": "wrapped su2qc general"})
    F = _factory(Lx, g2, m)
    gates = F.diag_gates(theta) if kind == "diag" else F.hop_gates(index, theta)
    qs = sorted({q for _, q, _ in gates for q in q})
    qc = _ir_to_qc(gates, {q: i for i, q in enumerate(qs)}, len(qs))
    return TermCircuit(qc, qs, 0, {"construction": "package block synthesis" if kind == "hop" else "package diag"})

# ------------------------------------------------------------------ twelve
@functools.lru_cache(maxsize=None)
def _twelve_hop_local(eta, theta):
    """block synthesis of exp(-i theta K) on 7 local qubits: 0,1 x modes; 2,3 y modes; 4,5,6 link (q_m', q_m, q_j)."""
    from skqd.circuits_ir import structured_term_gates
    from skqd.fermions import PSI, PARITY
    from su2plaq.su2.algebra import paulo_U, PAULO_ORDER
    from su2plaq.encodings.twelve import TwelveQubit
    code3 = [TwelveQubit.LINK_CODE[nm] for nm in PAULO_ORDER]; U = paulo_U()
    fb = lambda c: (c >> 1) | ((c & 1) << 1)
    states = [fb(cx) | (fb(cy) << 2) | (code3[p] << 4) for cx in range(4) for cy in range(4) for p in range(5)]
    Tm = np.zeros((80, 80), dtype=complex)
    for a in range(2):
        for b in range(2):
            Tm += np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), U[a][b])
    K = -0.5 * eta * Tm; K = K + K.conj().T
    cw = np.array([[(s >> q) & 1 for q in range(7)] for s in states], dtype=np.int8)
    fm = types.SimpleNamespace(basis=types.SimpleNamespace(dim=80)); fc = types.SimpleNamespace(n_qubits=7, all_codewords=lambda: cw)
    return structured_term_gates(fm, sp.csr_matrix(K), list(range(7)), theta, codec=fc)

def _twelve_term(Lx, kind, index, theta, g2, m):
    c = get_codec("twelve", Lx); lat = c.lat; nl = lat.n_links
    if kind == "diag":
        qs = list(range(c.n_qubits)); qc = QuantumCircuit(c.n_qubits)
        for l in range(nl): qc.p(-theta * g2 * 0.375, 3 * l + 2)
        for s in range(lat.n_sites):
            sgn = 1.0 if lat.parity(s) == 0 else -1.0
            for i in range(2): qc.p(-theta * m * sgn, c.f0 + 2 * s + i)
        return TermCircuit(qc, qs, 0, {})
    if kind == "plaq":
        from su2plaq.circuits import twelve as c12
        pl = lat.plaquettes[index]
        qs = [3 * pl[k] + i for k in "brtl" for i in range(3)]
        qc = c12.build_UB(theta / (2 * g2))
        return TermCircuit(qc, qs, qc.num_qubits - 12, {"construction": "su2plaq.circuits.twelve.build_UB"})
    x, y, _ = lat.links[index]
    local = [c.f0 + 2 * x, c.f0 + 2 * x + 1, c.f0 + 2 * y, c.f0 + 2 * y + 1, 3 * index, 3 * index + 1, 3 * index + 2]
    between = [c.f0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
    qs = local + between
    qc = QuantumCircuit(len(qs))
    core = _ir_to_qc(_twelve_hop_local(complex(lat.eta(index)), float(theta)), {q: q for q in range(7)}, 7)
    for bq in range(7, len(qs)):
        qc.cz(bq, 0); qc.cz(bq, 1)
    qc.compose(core, qubits=list(range(7)), inplace=True)
    for bq in range(7, len(qs)):
        qc.cz(bq, 0); qc.cz(bq, 1)
    return TermCircuit(qc, qs, 0, {"construction": "block synthesis on the 80 local codes + JW parity by CZ"})

def _two_component(qc, wires, kA, kB, a, b):
    """prepare a |kA> + b |kB> on `wires` (bit i of k = wires[i]) from |0..0>; a, b real."""
    n = len(wires)
    diff = [i for i in range(n) if ((kA ^ kB) >> i) & 1]
    p = diff[0]
    if (kA >> p) & 1:
        kA, kB, a, b = kB, kA, b, a
    qc.ry(2 * np.arctan2(b, a), wires[p])                     # |0> -> a |0> + b |1> on the pivot
    for i in range(n):
        if i == p: continue
        if ((kA >> i) & 1) and ((kB >> i) & 1): qc.x(wires[i])
        elif (kB >> i) & 1: qc.cx(wires[p], wires[i])
        elif (kA >> i) & 1: qc.x(wires[i]); qc.cx(wires[p], wires[i])

def build_prepare(name, Lx, basis_index):
    c = get_codec(name, Lx)
    if name == "lsh" or name == "spinnet":
        key = int(c.encode(basis_index)[0][0])
        qc = QuantumCircuit(c.n_qubits)
        for q in range(c.n_qubits):
            if (key >> q) & 1: qc.x(q)
        return TermCircuit(qc, list(range(c.n_qubits)), 0, {})
    b = c.basis.labels[basis_index]; qc = QuantumCircuit(c.n_qubits)
    for l in range(c.nl):
        if b[0][l]: qc.x(3 * l + 2)
    for s in range(c.ns):
        kk, aa = c.vertex_vector(s, c.hb.local_label(b, s))
        wires = sorted({q for k in kk.tolist() for q in range(c.n_qubits) if (k >> q) & 1})
        loc = [sum(((k >> q) & 1) << i for i, q in enumerate(wires)) for k in kk.tolist()]
        if len(kk) == 1:
            for q in wires: qc.x(q)
            if aa[0] < 0: qc.global_phase += np.pi
        elif len(kk) == 2:
            _two_component(qc, wires, loc[0], loc[1], aa[0], aa[1])
        else:
            raise NotImplementedError("reference with more than two components at a vertex")
    return TermCircuit(qc, list(range(c.n_qubits)), 0, {})

def build_term(name, Lx, kind, index, theta, g2, m=None, variant="general"):
    m = _m(g2, m)
    if variant != "general": raise NotImplementedError(variant)
    if name == "twelve": return _twelve_term(Lx, kind, index, float(theta), float(g2), m)
    if name == "spinnet": return _spinnet_term(Lx, kind, index, float(theta), float(g2), m)
    raise NotImplementedError("prototype: lsh terms")

def build_step(name, Lx, theta, g2, m=None, variant="general"):
    M = ks.model(Lx)
    out = [build_term(name, Lx, "diag", 0, theta, g2, m, variant)]
    out += [build_term(name, Lx, "hop", l, theta, g2, m, variant) for l in range(M.lat.n_links)]
    out += [build_term(name, Lx, "plaq", p, theta, g2, m, variant) for p in range(len(M.lat.plaquettes))]
    return out

"""Term circuits of the 12-qubit encoding (plan 002 section 4.3) -- step 3.2: diagonal term and reference preparation.

Diagonal (METHODS section 4): exp(-i theta (m M + g^2/2 E)) = p(-theta m s_x) on both mode qubits of every site x
(s_x = +1 / -1 for even / odd site parity, `lat.parity`) and p(-3 g^2 theta / 8) on every q_j (E = 3/4 per j = 1/2 link).
Preparation: X on q_j of every flux link and, per vertex, the real vertex tensor T (on the touched qubits: the m-bit of each
j = 1/2 end and the two mode qubits) by a chain of uniformly controlled Ry rotations (Gray code, `skqd.circuits_ir.ucr_gray`);
controls on which the angle table does not depend are dropped.  Hopping and plaquette: steps 3.3, 3.6.
"""
from __future__ import annotations

import numpy as np

from .. import ks
from ..codecs import get_codec
from . import TermCircuit
from .ir_qiskit import to_qiskit


def _meta(kind, index, theta, g2, m, variant, construction):
    return {"encoding": "twelve", "kind": kind, "index": int(index), "theta": float(theta), "g2": float(g2), "m": float(m),
            "variant": variant, "construction": construction}


def build_term(Lx, kind, index, theta, g2, m=None, variant="general"):
    if variant != "general":
        raise NotImplementedError("twelve compressed variant: plan 002 step 4.1")
    m = ks._mass(g2, m)
    codec = get_codec("twelve", Lx)
    if kind == "diag":
        lat = codec.lat
        qubits, phases = [], []
        for s in range(codec.n_sites):
            sgn = 1.0 if lat.parity(s) == 0 else -1.0
            for i in range(2):
                qubits.append(codec.mode0 + 2 * s + i)
                phases.append(-float(theta) * m * sgn)
        for l in range(codec.n_links):
            qubits.append(3 * l + 2)
            phases.append(-3.0 * float(g2) * float(theta) / 8.0)
        from qiskit import QuantumCircuit

        qc = QuantumCircuit(len(qubits))
        for w, ph in enumerate(phases):
            qc.p(ph, w)
        return TermCircuit(circuit=qc, qubits=qubits, n_anc=0, meta=_meta(kind, index, theta, g2, m, variant, "single-qubit phases"))
    if kind == "hop":
        raise NotImplementedError("twelve hopping: plan 002 step 3.6a")
    if kind == "plaq":
        raise NotImplementedError("twelve plaquette: plan 002 step 3.3")
    raise ValueError(kind)


# ------------------------------------------------------------------------------------------------ preparation
def _prune(table: np.ndarray, k: int):
    """table[c] (NaN = unconstrained) over k controls; drop every control the valid entries do not depend on.
    Returns (table', kept control positions)."""
    keep = list(range(k))
    t = table.copy()
    changed = True
    while changed and keep:
        changed = False
        for pos in range(len(keep)):
            n = len(keep)
            bit = 1 << pos
            new = np.full(1 << (n - 1), np.nan)
            ok = True
            for c in range(1 << n):
                if c & bit:
                    continue
                a, b = t[c], t[c | bit]
                if not np.isnan(a) and not np.isnan(b) and abs(a - b) > 1e-12:
                    ok = False
                    break
                lo = c & (bit - 1)
                hi = c >> (pos + 1)
                new[lo | (hi << pos)] = b if np.isnan(a) else a
            if ok:
                t, keep, changed = new, keep[:pos] + keep[pos + 1:], True
                break
    return t, keep


def _vertex_prep_gates(local_amp: np.ndarray, m: int):
    """IR gates (wires 0..m-1 = local bits 0..m-1) mapping |0> to sum_loc local_amp[loc] |loc> (real amplitudes, unit norm)."""
    from skqd.circuits_ir import ucr_gray

    gates = []
    A = local_amp.reshape([2] * m)                       # axis a = local bit (m - 1 - a)
    for i in range(m - 1, -1, -1):                       # target bit i, controlled by bits above it
        nc = m - 1 - i
        table = np.full(1 << nc, np.nan)
        for c in range(1 << nc):                         # c = sum_j b_{i+1+j} 2^j
            idx = [slice(None)] * m
            for j in range(nc):
                idx[m - 1 - (i + 1 + j)] = (c >> j) & 1
            sub = A[tuple(idx)]                          # axes of bits i..0
            s0, s1 = sub[0], sub[1]                      # bit i = 0 / 1 (axis 0 is bit i)
            if i == 0:
                a, b = float(s0), float(s1)
                if abs(a) < 1e-15 and abs(b) < 1e-15:
                    continue
                table[c] = 2.0 * np.arctan2(b, a)
            else:
                n0, n1 = float(np.linalg.norm(s0)), float(np.linalg.norm(s1))
                if n0 < 1e-15 and n1 < 1e-15:
                    continue
                table[c] = 2.0 * np.arctan2(n1, n0)
        t, keep = _prune(table, nc)
        t = np.where(np.isnan(t), 0.0, t)
        if np.all(np.abs(t) < 1e-14):
            continue
        controls = [i + 1 + j for j in keep]
        gates += ucr_gray(list(t), controls, i, axis="y")
    return gates


def build_prepare(Lx, basis_index):
    codec = get_codec("twelve", Lx)
    label = codec.basis.labels[int(basis_index)]
    j2 = label[0]
    qubits, gates = [], []
    for l in range(codec.n_links):
        if j2[l]:
            gates.append(("x", [len(qubits)], None))
            qubits.append(3 * l + 2)
    for s in range(codec.n_sites):
        loc = codec._builder.local_label(label, s)
        keys, amps = codec._vertex_vector(s, loc)
        vq = [(3 * l + 1 if role == "out" else 3 * l) for (l, role), f in zip(codec.ends[s], loc[0]) if f]
        vq += [codec.mode0 + 2 * s, codec.mode0 + 2 * s + 1]
        local = np.zeros(1 << len(vq))
        for key, a in zip(keys.tolist(), amps.tolist()):
            li = sum(((key >> q) & 1) << i for i, q in enumerate(vq))
            local[li] += a
        if abs(np.linalg.norm(local) - 1.0) > 1e-12:
            raise AssertionError("vertex tensor is not normalised")
        base = len(qubits)
        for g, qs, par in _vertex_prep_gates(local, len(vq)):
            gates.append((g, [base + q for q in qs], par))
        qubits += vq
    qc = to_qiskit(gates, len(qubits))
    return TermCircuit(circuit=qc, qubits=qubits, n_anc=0,
                       meta={"encoding": "twelve", "kind": "prepare", "basis_index": int(basis_index),
                             "construction": "X on q_j; per vertex a chain of uniformly controlled Ry (Gray code)"})


def build_step(Lx, theta, g2, m=None, variant="general"):
    raise NotImplementedError("twelve step: plan 002 step 3.8")

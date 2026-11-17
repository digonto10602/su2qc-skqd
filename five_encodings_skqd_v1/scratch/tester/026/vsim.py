"""Tester 026: own vectorised sparse state simulator for term circuits (local-frame, env-id packing).
state = (keys int64 over system qubits, amps complex128).  Term circuit wire i<k -> system qubit qubits[i]; wires >= k are ancillas (|0>)."""
import numpy as np
from qiskit.quantum_info import Operator

_cache = {}
def gate_matrix(op):
    key = (op.name, op.num_qubits, tuple(float(p) for p in op.params))
    if key not in _cache:
        _cache[key] = Operator(op).data
    return _cache[key]

def merge(keys, amps, prune=1e-18):
    uk, inv = np.unique(keys, return_inverse=True)
    re = np.bincount(inv, weights=amps.real, minlength=len(uk)); im = np.bincount(inv, weights=amps.imag, minlength=len(uk))
    a = re + 1j * im
    keep = np.abs(a) > prune
    return uk[keep], a[keep]

def apply_gate(keys, amps, U, qs):
    k = len(qs); mask = 0
    for q in qs: mask |= 1 << q
    loc = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(qs): loc |= ((keys >> q) & 1) << i
    base = keys & ~np.int64(mask)
    K = []; A = []
    for lo in range(1 << k):
        coef = U[lo, loc]
        nz = np.abs(coef) > 1e-16
        if not nz.any(): continue
        sc = 0
        for i, q in enumerate(qs): sc |= ((lo >> i) & 1) << q
        K.append(base[nz] | np.int64(sc)); A.append(coef[nz] * amps[nz])
    return merge(np.concatenate(K), np.concatenate(A))

def apply_term(tc, keys, amps):
    qc = tc.circuit; k = len(tc.qubits); nw = qc.num_qubits
    assert nw == k + tc.n_anc and nw <= 40, (nw, k, tc.n_anc)
    mask = 0
    for q in tc.qubits: mask |= 1 << q
    env = keys & ~np.int64(mask)
    local = np.zeros(len(keys), dtype=np.int64)
    for i, q in enumerate(tc.qubits): local |= ((keys >> q) & 1) << i
    uenv, inv = np.unique(env, return_inverse=True)
    comp = (inv.astype(np.int64) << 40) | local
    a = amps.astype(np.complex128)
    for inst in qc.data:
        qs = [qc.find_bit(q).index for q in inst.qubits]
        comp, a = apply_gate(comp, a, gate_matrix(inst.operation), qs)
    a = a * np.exp(1j * qc.global_phase)
    low = comp & np.int64((1 << 40) - 1)
    clean = (low >> k) == 0
    dirty = float(np.sqrt(np.sum(np.abs(a[~clean]) ** 2)))
    comp = comp[clean]; a = a[clean]
    lo = comp & np.int64((1 << k) - 1)
    nk = uenv[comp >> 40]
    for i, q in enumerate(tc.qubits): nk = nk | (((lo >> i) & 1) << q)
    kk, aa = merge(nk, a)
    return kk, aa, dirty

def to_dict(keys, amps): return {int(k): complex(a) for k, a in zip(keys, amps)}

def dist(k1, a1, k2, a2):
    keys = np.union1d(k1, k2)
    v1 = np.zeros(len(keys), complex); v2 = np.zeros(len(keys), complex)
    v1[np.searchsorted(keys, k1)] = a1; v2[np.searchsorted(keys, k2)] = a2
    return float(np.linalg.norm(v1 - v2))

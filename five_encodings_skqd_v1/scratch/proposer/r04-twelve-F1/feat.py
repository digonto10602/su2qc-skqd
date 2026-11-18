from t2 import *
from qiskit.quantum_info import Operator
import itertools
GW = 'g'
def frame_gates_hook(ops, phases, inserts):
    """like PAR.frame_gates but inserts extra gates before op index p: inserts = {p: [gates]}"""
    g = []
    for p in range(len(ops) + 1):
        g += inserts.get(p, [])
        for w in range(7):
            v = phases.get((p, w), 0)
            g += [(n, w) for n in PAR.PH.get(v, [])]
        if p == len(ops):
            break
        sub = PAR.frame_gates([ops[p]], {})
        g += sub[:-7]   # drop the an/ch tail appended by PAR.frame_gates
    g += [('x', 1), ('x', 3), ('rccx', 1, 3, PAR.AN), ('x', 1), ('x', 3), ('ch', 6, 4), ('ch', PAR.AN, 0)]
    return g
def emit2(b, gates, qmap, inverse=False):
    seq = reversed(gates) if inverse else gates
    for gt in seq:
        n = gt[0]
        if inverse: n = PAR.INV.get(n, n)
        getattr(b, n)(*[qmap.get(q, q) for q in gt[1:]])
def table(ctx, h1, S, gates, nanc):
    fb = ctx.new_builder(); anc = fb.alloc(nanc)
    qmap = {PAR.AN: anc[0]}
    for i in range(1, nanc): qmap[f'g{i}'] = anc[i]
    emit2(fb, gates, qmap)
    V = Operator(fb.circuit()).data[:, S]
    G = V @ h1 @ V.conj().T
    pb = 64
    nz = np.argwhere(np.abs(G) > 1e-9)
    if any(int(a) ^ int(c) != pb for a, c in nz): return None
    if len(nz) and np.abs(G[nz[:, 0], nz[:, 1]].imag).max() > 1e-9: return None
    tgt = {}
    for a in np.nonzero(np.abs(V).sum(axis=1) > 1e-9)[0]:
        s = int(a) & ~pb
        pat = (s & 63) | ((s >> 7) << 6)   # bits 0-5 wires, bit 6 an, bits 7.. extra
        val = 2 * G[s, s | pb].real
        if pat in tgt and abs(tgt[pat] - val) > 1e-10: return None
        tgt[pat] = val
    return tgt

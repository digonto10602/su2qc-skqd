"""SUMMARY: F1 endframe-givens, trimmed: the two Toffolis of P sharing controls (x0, qj) become one fanned-out Toffoli + cx, and the three landing sign fixes collapse to one relative-phase CCZ(!x1, y1, qmp) (4 CX) because every j0 code has qmp = 0 after P; same pivot (qj), same flags and Rz multiplexer as 001
DISCOVERY: After the end frame P every j0 code has w4 = 0, so cz(1,4) cz(6,4) ccz(an,6,4) (8 CX) equal the j-free phase (-1)^(w4 w3 !w1) on all physical codes; the CS^dag(w1,w3) left by a 4-CX relative CCZ is harmless because w1, w3 are never changed afterwards and the core multiplexes on them.
DISCOVERY: Toffolis w4 ^= w0 w6 and w5 ^= w0 !w6 of P are cx(0,5) plus one Toffoli fanned out to w4 and w5 (cx(4,5) ccx cx(4,5)): 9 CX instead of 12, no ancilla.
"""
import cmath
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F1"
PARENT = "001"

AN = 'an'


def tof(c1, p1, c2, p2, t):
    """t ^= (c1 == p1) & (c2 == p2), exact Toffoli with X-conjugated negative controls."""
    o = []
    if not p1: o.append(('x', c1))
    if not p2: o.append(('x', c2))
    o.append(('ccx', c1, c2, t))
    if not p1: o.append(('x', c1))
    if not p2: o.append(('x', c2))
    return o


def rel_ccz(c1, c2, t):
    """CCZ(c1,c2,t) * CS^dag(c1,c2): 4 CX."""
    return [('t', t), ('cx', c1, t), ('tdg', t), ('cx', c2, t),
            ('t', t), ('cx', c1, t), ('tdg', t), ('cx', c2, t)]


# end frame P (wires: x0=0 x1=1 y0=2 y1=3 qmp=4 qm=5 qj=6)
P = ([('cx', 6, 0), ('cx', 0, 1)]
     + [('cx', 4, 5)] + tof(0, 1, 6, 1, 4) + [('cx', 4, 5), ('cx', 0, 5)]   # w4 ^= w0 w6 ; w5 ^= w0 !w6
     + [('cx', 4, 3)] + tof(4, 0, 6, 1, 2)
     + [('cx', 2, 3), ('cx', 5, 2)]
     + tof(0, 1, 1, 0, 5) + tof(2, 0, 6, 1, 0) + tof(3, 1, 4, 1, 0))
NEG_AN = [('x', 1), ('x', 3), ('rccx', 1, 3, AN), ('x', 1), ('x', 3)]       # an = !w1 & !w3
R_OPS = ([('x', 1)] + rel_ccz(1, 3, 4) + [('x', 1)]                          # (-1)^(w4 w3 !w1)
         + [('ch', 6, 4), ('cz', 6, 0), ('ch', AN, 0)])
FRAME = P + NEG_AN + R_OPS

INV = {'t': 'tdg', 'tdg': 't', 's': 'sdg', 'sdg': 's'}


def emit(b, ops, an, inverse=False):
    seq = reversed(ops) if inverse else ops
    for op in seq:
        name = op[0]
        if inverse:
            name = INV.get(name, name)
        args = [an if q == AN else q for q in op[1:]]
        getattr(b, name)(*args)


def neg_rccx(b, c1, c2, t):
    b.x(c1); b.x(c2); b.rccx(c1, c2, t); b.x(c1); b.x(c2)


def flags(b, an, z, y):
    b.rccx(0, 1, 5)          # w5 ^= w0 w1 : the 16 j0 slots become {w4 = w5 = 0}
    neg_rccx(b, 4, 5, z)     # z = !w4 & !w5
    b.rccx(z, an, y)         # y = z & an


def unflags(b, an, z, y):
    b.rccx(z, an, y)
    neg_rccx(b, 4, 5, z)
    b.rccx(0, 1, 5)


def gray_order(nodes):
    nodes = list(nodes)
    rest = [m for m in nodes if m]
    path = [0]
    left = set(rest)
    while left:
        cur = path[-1]
        nxt = min(left, key=lambda m: (bin(m ^ cur).count('1'), m))
        path.append(nxt); left.remove(nxt)
    path.append(0)

    def cost(p): return sum(bin(p[i] ^ p[i + 1]).count('1') for i in range(len(p) - 1))
    improved = True
    while improved:
        improved = False
        for i in range(1, len(path) - 2):
            for j in range(i + 1, len(path) - 1):
                q = path[:i] + path[i:j + 1][::-1] + path[j + 1:]
                if cost(q) < cost(path):
                    path = q; improved = True
    return path


def mux(b, terms, wires, target):
    """prod_m exp(-i c_m/2 Z_target prod_{k in m} Z_wires[k])"""
    path = gray_order(list(terms) + [0])
    cur = 0
    done = set()
    for m in path:
        d = m ^ cur
        for k in range(len(wires)):
            if (d >> k) & 1:
                b.cx(wires[k], target)
        cur = m
        if m in terms and m not in done:
            b.rz(terms[m], target); done.add(m)


def core_terms(ctx, h1, S):
    fb = ctx.new_builder()
    an, z, y = fb.alloc(3)
    emit(fb, FRAME, an); flags(fb, an, z, y)
    U = Operator(fb.circuit()).data
    V = U[:, S]
    G = V @ h1 @ V.conj().T
    nz = np.argwhere(np.abs(G) > 1e-9)
    tgt = {}
    for a, c in nz:
        if a < c:
            assert a ^ c == 64, (a, c)
            tgt[a] = 2 * ctx.theta * G[a, c]
    assert max(abs(v.imag) for v in tgt.values()) < 1e-9
    occ = sorted(set(int(i) & ~64 for i in np.nonzero(np.abs(V).sum(axis=1) > 1e-9)[0]))
    wires = [z, y, 0, 1, 2]

    def bit(code, w): return (code >> w) & 1
    names = sorted({0, 8, 16, 24, 1, 9, 17, 25, 4, 20, 2, 6, 18, 22})
    rows = []; rhs = []
    for code in occ:
        rows.append([(-1) ** sum(bit(code, wires[k]) for k in range(len(wires)) if (m >> k) & 1) for m in names])
        rhs.append(tgt.get(code, 0).real)
    A = np.array(rows, float); r = np.array(rhs)
    c, *_ = np.linalg.lstsq(A, r, rcond=None)
    assert np.max(np.abs(A @ c - r)) < 1e-12, np.max(np.abs(A @ c - r))
    return {m: float(v) for m, v in zip(names, c)}, wires


def build(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    h1 = d.conj()[:, None] * H * d[None, :]
    terms, wires = core_terms(ctx, h1, S)
    b = ctx.new_builder()
    an, z, y = b.alloc(3)
    b.p(-phi, 0); b.p(-phi, 1)
    emit(b, FRAME, an)
    flags(b, an, z, y)
    b.h(6)
    mux(b, terms, wires, 6)
    b.h(6)
    unflags(b, an, z, y)
    emit(b, FRAME, an, inverse=True)
    b.p(phi, 0); b.p(phi, 1)
    b.free([an, z, y])
    return b

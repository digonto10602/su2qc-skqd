"""SUMMARY: F1 endframe-givens: Toffoli/CX end frame P (41 CX) + CZ/CCZ landing fixes + ch(j,mp) and flagged H(x0) put all 13 bright/center pairs on one pivot (qj); core = H-conjugated parity-network Rz multiplexer over 2 flag ancillas; eta handled by p(+-arg eta) on x0,x1
DISCOVERY: After the end frame every physical slot is occupied on the qj=1 side (the j1 block is full), so the core multiplexer has no don't-care slots; flag ancillas (z = j0-slot, y = z & !w1 & !w3) cut it from 64 CX (Gray code) to ~14 CX + 12 CX of flags.
DISCOVERY: rccx used as a temporary basis change around an operator that never modifies its three wires cancels exactly (rccx^2 = I, phases commute), so rccx(0,1,5) maps the 16 j0 slots onto the cube w4=w5=0 for 6 CX instead of 12.
DISCOVERY: Replacing any Toffoli of the end frame P by rccx breaks chain-constant phases; no correction with <=2 CZ/CS terms after P repairs it (only one Toffoli, saving 1 CX/side).
"""
import cmath, itertools
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F1"
PARENT = None

P = [('cx', (6, 0)), ('cx', (0, 1)), ('ccx', (0, 1, 6, 1, 4)), ('cx', (4, 3)), ('ccx', (4, 0, 6, 1, 2)),
     ('ccx', (0, 1, 6, 0, 5)), ('cx', (2, 3)), ('cx', (5, 2)), ('ccx', (0, 1, 1, 0, 5)), ('ccx', (2, 0, 6, 1, 0)),
     ('ccx', (3, 1, 4, 1, 0))]
R_OPS = [('cz', (1, 4)), ('cz', (6, 4)), ('ccz', ('an', 6, 4)), ('ch', (6, 4)), ('cz', (6, 0)), ('ch', ('an', 0))]


def emitP(b, inv=False):
    for k, args in (reversed(P) if inv else P):
        if k == 'cx':
            b.cx(*args)
        else:
            a, pa, c, pc, t = args
            if not pa: b.x(a)
            if not pc: b.x(c)
            b.ccx(a, c, t)
            if not pa: b.x(a)
            if not pc: b.x(c)


def neg_rccx(b, c1, c2, t):
    """t ^= (!c1 & !c2) up to relative phase (self-inverse)."""
    b.x(c1); b.x(c2); b.rccx(c1, c2, t); b.x(c1); b.x(c2)


def frame(b, an, inv=False):
    if not inv:
        emitP(b)
        neg_rccx(b, 1, 3, an)
    for k, a in (reversed(R_OPS) if inv else R_OPS):
        getattr(b, k)(*[an if q == 'an' else q for q in a])
    if inv:
        neg_rccx(b, 1, 3, an)
        emitP(b, True)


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
    best = None
    rest = [m for m in nodes if m]
    # greedy nearest neighbour from 0, then 2-opt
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
    frame(fb, an); flags(fb, an, z, y)
    U = Operator(fb.circuit()).data
    nq = fb.circuit().num_qubits
    V = U[:, S]
    G = V @ h1 @ V.conj().T
    nz = np.argwhere(np.abs(G) > 1e-9)
    tgt = {}
    for a, c in nz:
        if a < c:
            assert a ^ c == 64, (a, c)
            tgt[a] = 2 * ctx.theta * G[a, c]
    assert max(abs(v.imag) for v in tgt.values()) < 1e-9
    # occupied codes (j0 side, any ancilla content) -> required angle at that slot
    occ = sorted(set(int(i) & ~64 for i in np.nonzero(np.abs(V).sum(axis=1) > 1e-9)[0]))
    wires = [z, y, 0, 1, 2]
    def bit(code, w): return (code >> w) & 1
    names = [0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 16, 17, 18, 20]  # masks over wires (z,y,w0,w1,w2), see notes
    names = sorted({0, 8, 16, 24, 1, 9, 17, 25, 4, 20, 2, 6, 18, 22})
    rows = []; rhs = []
    for code in occ:
        rows.append([(-1) ** sum(bit(code, wires[k]) for k in range(len(wires)) if (m >> k) & 1) for m in names])
        rhs.append(tgt.get(code, 0).real)
    A = np.array(rows, float); r = np.array(rhs)
    c, *_ = np.linalg.lstsq(A, r, rcond=None)
    assert np.max(np.abs(A @ c - r)) < 1e-12, np.max(np.abs(A @ c - r))
    return {m: float(v) for m, v in zip(names, c) if abs(v) > 1e-14 or True}, wires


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
    frame(b, an)
    flags(b, an, z, y)
    b.h(6)
    mux(b, terms, wires, 6)
    b.h(6)
    unflags(b, an, z, y)
    frame(b, an, inv=True)
    b.p(phi, 0); b.p(phi, 1)
    b.free([an, z, y])
    return b

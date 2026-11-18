"""SUMMARY: F3 fold-route with a jointly searched kill pair: 002's fold/core frame (relative-phase Toffolis, one S fix) unchanged, but the two kill Toffolis around the multiplexer become rccx(w0,!w2->anc) then rccx(!w5,!w6->w0) (same 3 CX each), which cuts the H-conjugated Rz parity-network multiplexer from 28 to 18 Walsh terms (tour 34 -> 26 CX, 28 -> 18 rotations); eta by p(-+arg eta) on x0,x1
DISCOVERY: Kill Toffolis around the multiplexer act jointly, not one by one: the best single non-pivot Toffoli cuts the no-kill multiplexer only 64 -> 33 Walsh terms and rccx(!w2,!w3->w0) alone not at all, yet ordered pairs reach 18 terms (31 pairs, out of ~59k screened with the first gate among the 142 best singles); 002's pair gives 27-28.
DISCOVERY: Among the 18-term kill pairs the Hamming tour of the Walsh masks varies from 26 to 36 CX, so pairs must be ranked by refitted support AND tour; a third kill reaches 16 terms but does not repay its 6 CX, and a non-pivot CX around the multiplexer never shortened the tour.
DISCOVERY: For this frame, pure sign changes of the chain couplings (free Z, or a 1-CX CZ, inserted where they keep the pivot form) never shortened the multiplexer, and the CS-repaired rel4 frame variants of r02 tie at 122 CX with the new kills.
"""
import cmath
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F3"
PARENT = "002"

PIV = 1
W = [0, 2, 3, 4, 5, 6, 7]

FOLD_L = [('cx', 0, 1), ('cx', 0, 5), ('ccx', 1, 1, 5, 1, 0), ('cch', 1, 1, 6, 1, 0),
          ('cx', 0, 5), ('cx', 1, 6), ('cx', 6, 0)]
FOLD_R = [('z', 4), ('cx', 3, 2), ('cx', 3, 4), ('ccx', 2, 1, 4, 1, 3), ('cch', 2, 1, 7, 1, 3),
          ('cx', 3, 4), ('cx', 2, 7), ('cx', 7, 3)]
CORE = [('cx', 0, 3), ('cx', 1, 2), ('cch', 3, 1, 2, 0, 0), ('ccx', 1, 0, 3, 0, 0), ('cx', 1, 0), ('cx', 1, 3)]
KILL = [('rccx', 0, 1, 2, 0, 7), ('rccx', 5, 0, 6, 0, 0)]
OPS = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE + KILL
TOF = [i for i, o in enumerate(OPS) if o[0] in ('ccx', 'cch')]
VARIANT = (0, 3, 0, 3, 3, 2)
FIXES = [('s', 19, 0)]
MASKS = [0, 4, 11, 12, 15, 33, 37, 42, 48, 49, 69, 75, 100, 106, 108, 111, 112, 113]
PATH = [0, 48, 112, 113, 49, 33, 37, 69, 100, 108, 106, 42, 11, 75, 111, 15, 12, 4, 0]
ROT_SIGN = 1


def _rel4(g, a, c, t, conj=False):
    p, q = ('tdg', 't') if conj else ('t', 'tdg')
    g += [('h', t), (p, t), ('cx', a, t), (q, t), ('cx', c, t), (p, t), ('cx', a, t), (q, t),
          ('cx', c, t), ('h', t)]


def _op(g, it, var):
    nm = it[0]
    if nm == 'cx':
        g.append(('cx', it[1], it[2])); return
    if nm == 'z':
        g.append(('z', it[1])); return
    _, a, pa, c, pc, t = it
    if not pa: g.append(('x', a))
    if not pc: g.append(('x', c))
    if nm == 'cch':
        g += [('sdg', t), ('h', t), ('t', t), ('h', t), ('s', t)]
    if nm == 'rccx' or var == 1:
        g.append(('rccx', a, c, t))
    elif var == 2:
        g.append(('rccx', c, a, t))
    elif var == 3:
        _rel4(g, a, c, t)
    elif var == 4:
        _rel4(g, a, c, t, True)
    else:
        g.append(('ccx', a, c, t))
    if nm == 'cch':
        g += [('sdg', t), ('h', t), ('tdg', t), ('h', t), ('s', t)]
    if not pa: g.append(('x', a))
    if not pc: g.append(('x', c))


def _fix(g, f):
    if f[0] in ('t', 's', 'z'):
        g.append((f[0], f[2]))
    elif f[0] == 'cz':
        g.append(('cz', f[2], f[3]))
    else:
        g.append(('cp', np.pi / 2, f[2], f[3]))


def frame():
    var = dict(zip(TOF, VARIANT))
    g = []
    for pos in range(len(OPS) + 1):
        for f in FIXES:
            if f[1] == pos: _fix(g, f)
        if pos < len(OPS):
            _op(g, OPS[pos], var.get(pos, 0))
    return g


_DAG = {'t': 'tdg', 'tdg': 't', 's': 'sdg', 'sdg': 's'}


def inverse(g):
    out = []
    for it in reversed(g):
        if it[0] in _DAG:
            out.append((_DAG[it[0]],) + it[1:])
        elif it[0] == 'cp':
            out.append(('cp', -it[1], it[2], it[3]))
        else:
            out.append(it)
    return out


def emit(b, g):
    for it in g:
        nm = it[0]
        if nm == 'cp':
            b.cp(it[1], it[2], it[3])
        else:
            getattr(b, nm)(*it[1:])


def h1_of(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    return phi, S, d.conj()[:, None] * H * d[None, :]


def core_terms(ctx, g):
    _, S, h1 = h1_of(ctx)
    fb = ctx.new_builder(); fb.alloc(1)
    emit(fb, g)
    V = Operator(fb.circuit()).data[:, S]
    G = V @ h1 @ V.conj().T
    pb = 1 << PIV
    occ = np.abs(V).sum(1) > 1e-9
    lam = {}
    G2 = G.copy()
    for s in range(G.shape[0]):
        if s & pb: continue
        if occ[s] or occ[s | pb]:
            lam[s] = G[s, s | pb]; G2[s, s | pb] = 0; G2[s | pb, s] = 0
    assert np.abs(G2).max() < 1e-10
    big = max(lam.values(), key=abs)
    alpha = cmath.phase(big)
    lam = {s: v * cmath.exp(-1j * alpha) for s, v in lam.items()}
    assert max(abs(v.imag) for v in lam.values()) < 1e-10
    rows = []; rhs = []
    for s, v in lam.items():
        bv = [(s >> w) & 1 for w in W]
        rows.append([(-1) ** sum(bv[k] for k in range(len(W)) if (m >> k) & 1) for m in MASKS])
        rhs.append(v.real)
    A = np.array(rows, float); r = np.array(rhs)
    c, *_ = np.linalg.lstsq(A, r, rcond=None)
    assert np.max(np.abs(A @ c - r)) < 1e-12
    return alpha, {m: float(2 * ctx.theta * v) for m, v in zip(MASKS, c)}


def mux(b, terms):
    cur = 0; done = set()
    for m in PATH:
        d = m ^ cur
        for k in range(len(W)):
            if (d >> k) & 1:
                b.cx(W[k], PIV)
        cur = m
        if m in terms and m not in done:
            b.rz(terms[m], PIV); done.add(m)
    assert done == set(terms)


def build(ctx):
    phi, S, h1 = h1_of(ctx)
    g = frame()
    alpha, terms = core_terms(ctx, g)
    b = ctx.new_builder()
    (an,) = b.alloc(1)
    b.p(-phi, 0); b.p(-phi, 1)
    emit(b, g)
    b.rz(ROT_SIGN * alpha, PIV)
    b.h(PIV)
    mux(b, terms)
    b.h(PIV)
    b.rz(-ROT_SIGN * alpha, PIV)
    emit(b, inverse(g))
    b.p(phi, 0); b.p(phi, 1)
    b.free([an])
    return b

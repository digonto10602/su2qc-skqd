"""SUMMARY: F3 fold-route with relative-phase Toffolis: the parent's fold/core frame (001) with four of its six Toffoli-class gates replaced by relative-phase versions (three 4-CX CCX.CSdg, one 3-CX rccx, inside CCH where needed) and one free S gate on x0 inside the frame that makes every pivot coupling real again; re-fitted H-conjugated Rz parity-network multiplexer (28 Walsh terms, 34-CX tour); eta by p(-+arg eta) on x0,x1
DISCOVERY: The 4-CX relative Toffoli CCX.CSdg(controls) (and CCH built on it) leaves the parent frame's pivot form intact for 128 of the 4096 variant assignments; its control-only phase only turns some pivot couplings imaginary (+-i), and single-qubit S/T gates inside the frame repair them (Z4 linear system over pushable phase positions) for assignment (ccx, rel4-CCH, ccx, rel4-CCH, rel4-CCH, rccx) with just one S on x0 after 19 frame ops: 9 CX saved per frame direction.
DISCOVERY: In all 30 cheapest residue-free assignments the 3-CX rccx (Margolus, its phase depends on the target) sits only at the last core Toffoli (either control order); the other frame Toffolis need the 4-CX CCX.CSdg form, consistent with r01-F3-001.
DISCOVERY: Changing the frame's relative phases changes the multiplexer sign pattern and hence its Walsh support (27 -> 28-29 terms, tour 30 -> 34-36 CX), so about half of the frame saving is lost in the core; the best of six phase-repaired variants gives 130 CX.
"""
import cmath
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F3"
PARENT = "001"

PIV = 1
W = [0, 2, 3, 4, 5, 6, 7]

FOLD_L = [('cx', 0, 1), ('cx', 0, 5), ('ccx', 1, 1, 5, 1, 0), ('cch', 1, 1, 6, 1, 0),
          ('cx', 0, 5), ('cx', 1, 6), ('cx', 6, 0)]
FOLD_R = [('z', 4), ('cx', 3, 2), ('cx', 3, 4), ('ccx', 2, 1, 4, 1, 3), ('cch', 2, 1, 7, 1, 3),
          ('cx', 3, 4), ('cx', 2, 7), ('cx', 7, 3)]
CORE = [('cx', 0, 3), ('cx', 1, 2), ('cch', 3, 1, 2, 0, 0), ('ccx', 1, 0, 3, 0, 0), ('cx', 1, 0), ('cx', 1, 3)]
KILL = [('rccx', 3, 0, 5, 0, 6), ('rccx', 0, 0, 7, 0, 6)]
OPS = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE + KILL
TOF = [i for i, o in enumerate(OPS) if o[0] in ('ccx', 'cch')]
VARIANT = (0, 3, 0, 3, 3, 2)       # per Toffoli-class op: 0 ccx, 1 rccx(a,c,t), 2 rccx(c,a,t), 3 rel4 = ccx . CSdg(a,c)
FIXES = [('s', 19, 0)]           # ('t'|'s', pos, w): T or S on w after pos ops; ('cs', pos, w1, w2): cp(pi/2) after pos ops
MASKS = [0, 1, 8, 20, 21, 24, 32, 33, 38, 39, 42, 43, 48, 53, 56, 57, 82, 86, 96, 97, 102, 103, 106, 107, 110, 120, 121, 126]
PATH = [0, 8, 24, 56, 57, 121, 120, 126, 110, 106, 42, 43, 107, 103, 102, 38, 39, 53, 21, 20, 86, 82, 48, 32, 96, 97, 33, 1, 0]
ROT_SIGN = 1


def _rel4(g, a, c, t):
    g += [('h', t), ('t', t), ('cx', a, t), ('tdg', t), ('cx', c, t), ('t', t), ('cx', a, t), ('tdg', t),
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
    else:
        g.append(('ccx', a, c, t))
    if nm == 'cch':
        g += [('sdg', t), ('h', t), ('tdg', t), ('h', t), ('s', t)]
    if not pa: g.append(('x', a))
    if not pc: g.append(('x', c))


def _fix(g, f):
    if f[0] in ('t', 's'):
        g.append((f[0], f[2]))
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

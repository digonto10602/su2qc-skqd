"""SUMMARY: F3 fold-route with every frame Toffoli relative-phase: 003's fold/core frame and kill pair, but the two fold Toffolis become 3-CX rccx (were 6-CX ccx) and the core Toffoli rccx(1,!0->3), with the rccx/rel4 relative phases cancelled by five free Sdg gates found by a Z/8 linear solve (42 CX per frame side instead of 48); the H-conjugated Rz parity-network multiplexer (18 Walsh terms) is an open path that drops its first and last CX steps, the stray CZ(y0,x1) and CZ(y0,x1)CZ(y1,x1) being realized by S/Sdg gates around the frame's own cx(1,2) and cx(1,3) (26 -> 23 CX); eta by p(-+arg eta) on x0,x1
DISCOVERY: Tracking the relative phases of rccx/rel4 as Z/8 phase polynomials through the frame's classical segments (a phase may pass a controlled H only if it is equal on the two states the H mixes; at the end it only has to give each bright slot a 0 or pi coupling phase) gives a 41 x 251 system mod 8; with it all eight Toffoli-class gates of the 003 frame take their cheapest relative-phase form (rccx 3 CX, rel4-CCH 4 CX) and need only five Sdg gates, but the reachable sign patterns span only 2^6 of the 2^12 multiplexer sign patterns, and a reweighted-L1 screen of 3314 of the 4096 patterns (and of 1500 kill pairs x 32 reachable patterns) found nothing below 18 Walsh terms.
DISCOVERY: An H-conjugated Rz parity network may start and end at a nonzero mask s, e: it then equals CZ(e,p) M CZ(s,p), and the CZs are free when a frame CX with the pivot as control acts on the same wire pair near the frame end (here cx(1,2), cx(1,3): CZ = S S before, Sdg after); the open-path search with s, e in {y0, y1, y0+y1} saves 3 CX.
DISCOVERY: Floor of this fold-route datapath: 15 linear CX + 2 fold rccx + 3 rel4-CCH + 1 core rccx + 2 kill rccx = 42 CX per side even with all Toffolis relative-phase, so 84 CX before any multiplexer; F3 cannot reach the task best (76) without a different frame.
"""
import cmath
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F3"
PARENT = "003"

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
# 1 = rccx(a, c, t) (Margolus), 3 = CCX.CSdg(a, c) (4 CX, control-only phase)
VARIANT = (1, 3, 1, 3, 3, 1)
# Z/8 solve of the relative phases: Sdg gates inserted before OPS[pos]
FIXES = [('sdg', 0, 1), ('sdg', 0, 2), ('sdg', 4, 0), ('sdg', 12, 3), ('sdg', 19, 0)]
MASKS = [6, 11, 14, 15, 18, 19, 39, 42, 67, 71, 75, 82, 83, 98, 102, 106, 110, 111]
# open path: starts at mask 2 (wire 2) and ends at mask 6 (wires 2, 3); no CX from/to mask 0
PATH = [2, 82, 18, 19, 83, 67, 75, 11, 15, 14, 42, 106, 98, 102, 110, 111, 39, 71, 6]
ROT_SIGN = 1
POS_C12 = OPS.index(('cx', 1, 2))
POS_C13 = OPS.index(('cx', 1, 3))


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


def blocks():
    """seg[pos]: phase gates before OPS[pos] (pos = len(OPS): after the last op); opg[pos]: gates of OPS[pos]."""
    var = dict(zip(TOF, VARIANT))
    seg = [[] for _ in range(len(OPS) + 1)]
    for f in FIXES:
        seg[f[1]].append((f[0], f[2]))
    opg = []
    for pos, it in enumerate(OPS):
        g = []
        _op(g, it, var.get(pos, 0))
        opg.append(g)
    return seg, opg


def frame():
    seg, opg = blocks()
    g = []
    for pos in range(len(OPS) + 1):
        g += seg[pos]
        if pos < len(OPS): g += opg[pos]
    return g


_DAG = {'t': 'tdg', 'tdg': 't', 's': 'sdg', 'sdg': 's'}


def inverse(g):
    out = []
    for it in reversed(g):
        if it[0] in _DAG:
            out.append((_DAG[it[0]],) + it[1:])
        else:
            out.append(it)
    return out


def frame_out():
    """V with CZ(start mask, pivot) appended (realized for free around the frame's cx(1,2))."""
    seg, opg = blocks()
    g = []
    for pos in range(len(OPS) + 1):
        g += seg[pos]
        if pos == POS_C12:
            g += [('sdg', 2)] + opg[pos] + [('s', 1), ('s', 2)]
        elif pos < len(OPS):
            g += opg[pos]
    return g


def frame_back():
    """CZ(end mask, pivot) followed by V^dagger, the CZs realized around the frame's cx(1,3) and cx(1,2)."""
    seg, opg = blocks()
    g = []
    for pos in range(len(OPS), -1, -1):
        if pos < len(OPS):
            body = inverse(opg[pos])
            if pos == POS_C13:
                body = [('s', 1), ('s', 3)] + body + [('sdg', 3)]
            elif pos == POS_C12:
                body = [('s', 1), ('s', 2)] + body + [('sdg', 2)]
            g += body
        g += inverse(seg[pos])
    return g


def emit(b, g):
    for it in g:
        getattr(b, it[0])(*it[1:])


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
    cur = PATH[0]; done = set()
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
    alpha, terms = core_terms(ctx, frame())
    b = ctx.new_builder()
    (an,) = b.alloc(1)
    b.p(-phi, 0); b.p(-phi, 1)
    emit(b, frame_out())
    b.rz(ROT_SIGN * alpha, PIV)
    b.h(PIV)
    mux(b, terms)
    b.h(PIV)
    b.rz(-ROT_SIGN * alpha, PIV)
    emit(b, frame_back())
    b.p(phi, 0); b.p(phi, 1)
    b.free([an])
    return b

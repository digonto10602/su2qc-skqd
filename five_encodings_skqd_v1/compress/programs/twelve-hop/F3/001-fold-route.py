"""SUMMARY: F3 fold-route: per-end fold frames (parity CX, Fredkin colour route ccx, CCH resolving the T middle; 17 CX/end) put the three spin-1 chains of each end on one (sigma,p) pattern with a spectator label, a 16-CX core frame (CCH+CCX) puts every bright/center pair on pivot x1, two rccx relocate the free-label singlets, then an H-conjugated Rz parity-network multiplexer (27 Walsh terms, 30-CX Hamming tour) over the 7 other wires; eta by p(-+arg eta) on x0,x1
DISCOVERY: After the fold frames both ends share one chain pattern code (sigma,p): T = 00-11-10, colour chains = 10-11-00, pattern 01 inert, and (q,j) is a spectator label; but one singlet per end lands on the m0 slot of the free label (q,j)=(1,0), no GF(2) relabel moves it to the inert pattern, and the resulting pivot multiplexer fills all 64 slots of its 6 free bits (64 Walsh terms, no don't-cares).
DISCOVERY: Two rccx on non-pivot wires placed directly around the multiplexer (their relative phase is diagonal on non-pivot wires, so it commutes with the multiplexer and cancels) relocate the killed singlet slots and cut the multiplexer from 64 to 27 Walsh terms (30-CX tour); a single kill flag a with lambda = G(a, w2, w3, w6) needs at least 4 Toffoli-class gates (exhaustive search over <=3 gates found none), which only ties.
DISCOVERY: cx(5,0) ccx(1,0->5) cx(5,0) cx(0,5) in the fold frame is a Fredkin followed by cx(0,5) = cx(0,5) ccx(1,5->0) (saves 2 CX per end per direction); rccx or a 4-CX relative Toffoli (CCX x CS^dag on the controls) in place of any frame Toffoli/CCH, or dropping any frame control, breaks the pivot form (all subsets checked).
"""
import cmath
import numpy as np
from qiskit.quantum_info import Operator

FAMILY = "F3"
PARENT = None

PIV = 1                       # pivot wire of the multiplexer (x1)
W = [0, 2, 3, 4, 5, 6, 7]     # multiplexer control wires (7 = clean ancilla holding the J copy)

# frame ops: ('cx', c, t), ('z', q), ('ccx'|'cch'|'rccx', c1, pol1, c2, pol2, t)   (pol 0 = negated control)
FOLD_L = [('cx', 0, 1), ('cx', 0, 5), ('ccx', 1, 1, 5, 1, 0), ('cch', 1, 1, 6, 1, 0),
          ('cx', 0, 5), ('cx', 1, 6), ('cx', 6, 0)]
FOLD_R = [('z', 4), ('cx', 3, 2), ('cx', 3, 4), ('ccx', 2, 1, 4, 1, 3), ('cch', 2, 1, 7, 1, 3),
          ('cx', 3, 4), ('cx', 2, 7), ('cx', 7, 3)]
CORE = [('cx', 0, 3), ('cx', 1, 2), ('cch', 3, 1, 2, 0, 0), ('ccx', 1, 0, 3, 0, 0), ('cx', 1, 0), ('cx', 1, 3)]
KILL = [('rccx', 3, 0, 5, 0, 6), ('rccx', 0, 0, 7, 0, 6)]
OPS = [('cx', 6, 7)] + FOLD_L + FOLD_R + CORE + KILL

MASKS = [11, 15, 27, 31, 32, 33, 38, 39, 51, 54, 62, 63, 64, 68, 96, 97, 100, 101, 102, 103, 105, 109,
         112, 113, 121, 126, 127]
# closed Hamming tour through the masks (30 CX), found offline by 2-opt / or-opt with restarts
PATH = [0, 64, 68, 100, 102, 38, 54, 62, 126, 127, 63, 31, 15, 11, 27, 51, 39, 103, 101, 109, 105, 121,
        113, 112, 96, 97, 33, 32, 0]


def _pol(b, a, pa, c, pc):
    if not pa: b.x(a)
    if not pc: b.x(c)


def emit_op(b, it):
    nm = it[0]
    if nm == 'cx':
        b.cx(it[1], it[2])
    elif nm == 'z':
        b.z(it[1])
    elif nm in ('ccx', 'rccx', 'cch'):
        _, a, pa, c, pc, t = it
        _pol(b, a, pa, c, pc)
        tof = b.rccx if nm == 'rccx' else b.ccx
        if nm == 'cch':
            # controlled-controlled-H = A ccx A^dag with A = S H Tdg H Sdg (A X A^dag = H exactly)
            b.sdg(t); b.h(t); b.t(t); b.h(t); b.s(t)
            tof(a, c, t)
            b.sdg(t); b.h(t); b.tdg(t); b.h(t); b.s(t)
        else:
            tof(a, c, t)
        _pol(b, a, pa, c, pc)
    else:
        raise ValueError(nm)


def emit(b, ops, inv=False):
    # every op is self-inverse (ccx, cch, cx, z exactly; rccx^2 = I)
    for it in (reversed(ops) if inv else ops):
        emit_op(b, it)


def h1_of(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    return phi, S, d.conj()[:, None] * H * d[None, :]


def pivot_table(ctx, ops):
    """Transform the eta-free hop by the frame; return the pivot couplings per slot and the off-pivot residue."""
    _, S, h1 = h1_of(ctx)
    fb = ctx.new_builder(); fb.alloc(1)
    emit(fb, ops)
    U = Operator(fb.circuit()).data
    V = U[:, S]
    G = V @ h1 @ V.conj().T
    pb = 1 << PIV
    occ = np.abs(V).sum(1) > 1e-9
    lam = {}
    for s in range(G.shape[0]):
        if s & pb: continue
        if occ[s] or occ[s | pb]:
            lam[s] = G[s, s | pb]
    G2 = G.copy()
    for s in lam:
        G2[s, s | pb] = 0; G2[s | pb, s] = 0
    return lam, np.abs(G2).max()


def core_terms(ctx):
    lam, bad = pivot_table(ctx, OPS)
    assert bad < 1e-10, bad
    assert max(abs(v.imag) for v in lam.values()) < 1e-10
    rows = []; rhs = []
    for s, v in lam.items():
        bv = [(s >> w) & 1 for w in W]
        rows.append([(-1) ** sum(bv[k] for k in range(len(W)) if (m >> k) & 1) for m in MASKS])
        rhs.append(v.real)
    A = np.array(rows, float); r = np.array(rhs)
    c, *_ = np.linalg.lstsq(A, r, rcond=None)
    assert np.max(np.abs(A @ c - r)) < 1e-12, np.max(np.abs(A @ c - r))
    return {m: float(2 * ctx.theta * v) for m, v in zip(MASKS, c)}


def mux(b, terms):
    """prod_m exp(-i c_m/2 Z_piv prod_{k in m} Z_W[k]) along the fixed closed tour PATH."""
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
    terms = core_terms(ctx)
    b = ctx.new_builder()
    (an,) = b.alloc(1)
    assert an == 7
    b.p(-phi, 0); b.p(-phi, 1)
    emit(b, OPS)
    b.h(PIV)
    mux(b, terms)
    b.h(PIV)
    emit(b, OPS, inv=True)
    b.p(phi, 0); b.p(phi, 1)
    b.free([an])
    return b

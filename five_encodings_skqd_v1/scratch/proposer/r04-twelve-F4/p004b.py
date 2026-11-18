"""SUMMARY: 003 with three phase-level trims found by a Z/8 phase-slot solve over every classical frame position (tau, flags, weak frame, both sides): the weak-frame entry CZ(x0,y0) is dropped (2 CX), the weak Gray-code Rx(theta) is opened (controls m, A2, mp; its stray CZ(mp,qj) becomes Z(mp) Z(qj) after the frame), and the A3 flag is replaced by two in-mux rccx(y0, A2 -> m) plus one CZ(y0,qj) (net -1 CX, -1 wire): 96 CX, 9 wires
DISCOVERY: twelve-hop: with free Z/8 phases at all classical positions of tau + flags + weak frame on both sides (solve D_out U0 D_in = e^{ig} T mod 8 on the 80 codes), the entry CZ(x0,y0) of the 003 weak frame is redundant, but CZ(x1,qj) is not, and none of the 30 BFS-minimal 7-CX tau circuits carries the x0^x1 wire value that would absorb it.
DISCOVERY: twelve-hop: after the tau-linear map L (x1^=x0, y1^=y0, mp^=x0, m^=x0^y0^mp; 5 CX) the leaf pairs of the X, Y and XY weak classes differ by e_b+e_d, e_b+e_c, e_b+e_c+e_d (b = x0^mp, c = y0, d = x0), so Toffoli(!X, b -> c) and Toffoli(!Y, b -> d) align all 24 leaves on one H bit b (also the strong centre pair); what stays class-dependent is the centre-to-bright offset (no affine map over all 12 chains), so centre placement needs class-controlled Toffolis.
DISCOVERY: twelve-hop: the strong 6-chain with one Hadamard on its middle pair is K_{2,2} between {A,B} and {nu0,nu1} with coupling 1/2, i.e. two commuting perfect matchings (A-nu0, B-nu1) and (A-nu1, B-nu0), each exactly a weak-type Rx(theta) pair; exp(-i theta h_strong) = Rx(theta)_p * CX(p,u) Rx(theta)_p CX(p,u) on that subspace.
"""
import math
FAMILY = "F4"
PARENT = "003"  # r03-F4-003: same tau frame, A1/A2 flags, all-rccx weak frame, strong frame and Gray-code rotations
X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV:
            out.append((INV[k],) + o[1:])
        elif k in ("rz", "p"):
            out.append((k, -o[1]) + o[2:])
        else:
            out.append(o)
    return out


def _mux(target, controls, fn, closing=True):
    """Gray-code uniformly controlled Rz; closing=False drops the last CX (open-ended)."""
    k = len(controls)
    n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]
    cur = 0
    seq = [i ^ (i >> 1) for i in range(1, n)] + ([0] if closing else [])
    for s in seq:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target))
        cur = s
        if s:
            ops.append(("rz", a[s], target))
    return ops


TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
# 003 weak frame without its entry CZ(x0, y0) (absorbed by the phase slots below)
def _rc3x(q0, q1, q2, t):
    """relative-phase 3-control Toffoli (6 CX, 8 T): CCCX up to a diagonal phase"""
    return [("h", t), ("t", t), ("cx", q2, t), ("tdg", t), ("h", t), ("cx", q0, t), ("t", t), ("cx", q1, t),
            ("tdg", t), ("cx", q0, t), ("t", t), ("cx", q1, t), ("tdg", t), ("h", t), ("t", t), ("cx", q2, t),
            ("tdg", t), ("h", t)]


# x0 ^= qj & !x1 & !y0 as one rc3x (the A1 flag of 003 is gone)
RC3 = [("x", X1), ("x", Y0)] + _rc3x(X1, Y0, QJ, X0) + [("x", X1), ("x", Y0)]
WFRAME = [("s", 0), ("s", 5), ("cz", 1, 6), ("cx", 4, 0), ("rccx", 0, 6, 5), ("s", 5), ("rccx", 1, 5, 0),
          ("cx", 2, 0), ("x", 0), ("x", 6), ("rccx", 6, 0, 4), ("x", 0), ("x", 6)] + RC3 + [
          ("x", 3), ("rccx", 3, 5, 4), ("x", 3), ("cx", 0, 4)]
GSTRONG = [("h", X0), ("cx", M, MP), ("sdg", M), ("x", M), ("ch", QJ, M), ("x", M), ("rccx", MP, M, QJ)]
SCONJ = [("s", M), ("h", M)]
# Z/8 phase slots (position in the full op list, wire, k): gate p(k pi/4) inserted before that op.
SLOTS = [(0, 4, 6), (0, 6, 6), (1, 2, 2), (8, 2, 2), (9, 2, 4), (20, 0, 2), (49, 0, 4),
         (109, 0, 4), (109, 4, 4), (112, 4, 4), (138, 4, 6), (142, 0, 2), (145, 0, 4), (156, 2, 2), (157, 2, 2)]
PHASE = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}


def _ops(th, phi, A2):
    flags = [("x", X1), ("x", Y0), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    # strong Rx(2 theta) on cell (A3 = A2 y0, x0 = 1, qj = 0), pivot m; the A3 control CX is an rccx(y0, A2 -> m)
    sfn = lambda c: 2 * th if c == (1, 0, 1) else 0.0
    smux = [("rccx", Y0, A2, M) if g == ("cx", "A3", M) else g for g in _mux(M, [X0, QJ, "A3"], sfn)]
    strong = GSTRONG + [("cz", Y0, QJ)] + SCONJ + smux + _inv(SCONJ) + _inv(GSTRONG)
    # weak Rx(theta) on cell (mp = 1, m = 0, A2 = 0), pivot qj; open-ended Gray code ending on mp
    wfn = lambda c: th if c == (0, 0, 1) else 0.0
    rot = [("h", QJ)] + _mux(QJ, [M, A2, MP], wfn, closing=False) + [("h", QJ)]
    wf = list(WFRAME)
    pre = TAU + flags
    core = pre + wf + strong + [("ch", QJ, M)] + rot + _inv(wf + [("ch", QJ, M)]) + _inv(pre)
    ops = [("p", -phi, X0), ("p", -phi, X1)] + core + [("p", phi, X0), ("p", phi, X1)]
    ins = {}
    for pos, w, k in SLOTS:
        ins.setdefault(pos, []).extend((g, w) for g in PHASE[k % 8])
    out = []
    for i, o in enumerate(ops):
        out += ins.get(i, [])
        out.append(o)
    return out


def build(ctx):
    b = ctx.new_builder()
    A2 = b.alloc(1)
    A2 = A2[0] if isinstance(A2, (list, tuple)) else A2
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    for o in _ops(float(ctx.theta), phi, A2):
        k = o[0]
        if k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        else:
            getattr(b, k)(*o[1:])
    b.free([A2])
    return b

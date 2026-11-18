"""SUMMARY: spin1-diag with phase-solved rccx frames: same tau-block datapath as 001, but the tau frame takes 7 CX (same linear map), every Toffoli of the weak frame (incl. the old A1 offset flag) is an rccx whose relative phases are cancelled by free S/Z gates placed inside the frame (Z4 linear solve) plus 3 CX of CZ/CS, and the Y1 restore commutes out of the core
DISCOVERY: twelve-hop: free 1q phase gates at intermediate frame times (solve d(leaf)-d(center)=R per chain as a Z4/Z8 linear system over (time, wire) phase variables; CZ/CS only as costed extras) turn all 5 Toffoli-class gates of the weak frame into rccx and shrink the 5-CX end-of-frame sign fix to 3 CX
DISCOVERY: twelve-hop: the 9-CX tau frame of 001 has a 7-CX realization of the identical linear map (BFS-minimal): cx(qj,x0) cx(x0,x1) cx(m,x0) cx(qj,y0) cx(y0,y1) cx(x0,y0) cx(mp,y0)
DISCOVERY: twelve-hop: exhaustive searches found no weak frame with <=3 generalized Toffolis (2 D-aligning + 1-2 side-only moves) that separates bright from dark/isolated for one 3-control rotation, and no classical strong-frame tail of cost <=7 after the 3 CH that allows a 2-control strong rotation (001's rccx tail at cost 3 is optimal)
"""
import math

FAMILY = "F2"
PARENT = "001"

X0, X1, Y0, Y1, MP, M, QJ = range(7)


def _inv(ops):
    out = []
    swap = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
    for o in reversed(ops):
        k = o[0]
        if k in swap:
            out.append((swap[k],) + o[1:])
        elif k in ("rz", "p", "cp"):
            out.append((k, -o[1]) + o[2:])
        else:  # x z h cx cz ch ccx rccx are self-inverse (rccx^2 = 1)
            out.append(o)
    return out


def _mux(target, controls, fn):
    k = len(controls)
    n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]
    cur = 0
    for s in [i ^ (i >> 1) for i in range(1, n)] + [0]:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target))
        cur = s
        if s:
            ops.append(("rz", a[s], target))
    return ops


def _phase(b, lam, q):
    lam = math.remainder(lam, 2 * math.pi)
    for val, name in ((0.0, None), (math.pi / 2, "s"), (-math.pi / 2, "sdg"), (math.pi, "z"), (-math.pi, "z")):
        if abs(lam - val) < 1e-12:
            if name:
                getattr(b, name)(q)
            return
    b.p(lam, q)


def _cs(a, q):
    """controlled-S as T gates: diag(1,1,1,i)."""
    return [("t", a), ("t", q), ("cx", a, q), ("tdg", q), ("cx", a, q)]


def build(ctx):
    b = ctx.new_builder()
    A2, A3 = b.alloc(2)
    th = float(ctx.theta)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)

    # tau frame (7 CX; same linear map as the 9-CX frame of 001): X0 = x0+m+qj, X1 = x0+x1+qj,
    # Y0 = x0+y0+mp+m, Y1 = y0+y1+qj; (X1, Y0, Y1) are hop-invariant labels
    tauf = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
    flags = [("x", X1), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]
    sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    strong = sfr + [("s", M), ("h", M)] + _mux(M, [X0, QJ, A3], lambda c: -2 * th if c == (0, 0, 1) else 0.0) \
        + [("h", M), ("sdg", M)] + _inv(sfr)
    # weak frame: 001's Toffoli frame (offset of block tau=001 now an in-frame rccx instead of flag A1) with every
    # Toffoli as rccx; the s/sdg/z gates are a solution of the Z4 phase system (relative rccx phases + chain signs),
    # cz(X1,QJ) and cs(X1,MP) are the only costed sign-fix terms; afterwards C=(w,0,0|qj=0), leaves (w,*,0|qj=1)
    W = [('sdg', MP), ('s', M), ('z', QJ), ('cz', X1, QJ), ('x', X1), ('cx', M, MP), ('z', MP)] + _cs(X1, MP) \
        + [('rccx', MP, X1, M), ('sdg', M), ('cx', M, X0), ('cx', X1, Y1), ('x', Y0), ('rccx', Y0, X1, X0), ('s', X0),
           ('rccx', QJ, X0, M), ('cx', M, X0), ('x', X0), ('cx', MP, M), ('s', M), ('x', X1), ('rccx', M, Y1, MP),
           ('z', MP), ('rccx', QJ, Y0, MP), ('x', Y1), ('x', Y0), ('cx', MP, M)]
    # (x(Y1), cx(X1,Y1)) restoring Y1 commute with the core and are dropped on both sides
    wk = W + [("ch", QJ, MP)]
    rot = [("h", QJ)] + _mux(QJ, [M, MP, A2], lambda c: th if c == (0, 0, 0) else 0.0) + [("h", QJ)]
    pre = tauf + flags
    ops = pre + sflag + strong + sflag + wk + rot + _inv(wk) + _inv(pre)

    _phase(b, -phi, X0)
    _phase(b, -phi, X1)
    for o in ops:
        k = o[0]
        if k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        elif k == "cp":
            b.cp(o[1], o[2], o[3])
        else:
            getattr(b, k)(*o[1:])
    _phase(b, phi, X0)
    _phase(b, phi, X1)
    b.free([A2, A3])
    return b

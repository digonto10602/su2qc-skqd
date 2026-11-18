"""SUMMARY: scratch F2-structure baseline with 7-CX tau
"""
import math
FAMILY = "F4"
PARENT = "001"
X0, X1, Y0, Y1, MP, M, QJ = range(7)
def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k == "s": out.append(("sdg",) + o[1:])
        elif k == "sdg": out.append(("s",) + o[1:])
        elif k == "t": out.append(("tdg",) + o[1:])
        elif k == "tdg": out.append(("t",) + o[1:])
        elif k in ("rz", "p", "cp"): out.append((k, -o[1]) + o[2:])
        else: out.append(o)
    return out
def _mux(target, controls, fn):
    k = len(controls); n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]; cur = 0
    for s in [i ^ (i >> 1) for i in range(1, n)] + [0]:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target)); cur = s
        if s: ops.append(("rz", a[s], target))
    return ops
def emit(b, ops):
    for o in ops:
        k = o[0]
        if k in ("rz", "p"): getattr(b, k)(o[1], o[2])
        elif k == "cp": b.cp(o[1], o[2], o[3])
        else: getattr(b, k)(*o[1:])
TAU = [("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
def build_ops(th, A1, A2, A3):
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = []
    sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP), ("cx", QJ, A1), ("cx", A1, QJ)]
    strong = sfr + [("s", M), ("h", M)] + _mux(M, [X0, QJ, A2], lambda c: -2 * th if c == (0, 0, 1) else 0.0) + [("h", M), ("sdg", M)] + _inv(sfr)
    W = [("cx", A1, X0), ("cx", M, MP), ("x", X1), ("ccx", X1, MP, M), ("x", X1),
         ("cx", M, X0), ("ccx", QJ, X0, M), ("cx", M, X0),
         ("cx", X1, Y1), ("x", Y1), ("cx", MP, M), ("ccx", Y1, M, MP), ("cx", MP, M), ("x", Y1), ("cx", X1, Y1),
         ("x", Y0), ("rccx", QJ, Y0, M), ("x", Y0)]
    D = [("s", QJ), ("z", MP), ("cz", QJ, X0), ("cz", QJ, X1), ("cp", math.pi / 2, QJ, Y0), ("cz", MP, X1)]
    wk = W + D + [("ch", QJ, MP)]
    rot = [("h", QJ)] + _mux(QJ, [M, MP, A2], lambda c: th if c == (0, 0, 0) else 0.0) + [("h", QJ)]
    pre = TAU + flags
    return pre + sflag + strong + sflag + wk + rot + _inv(wk) + _inv(pre)
def build(ctx):
    b = ctx.new_builder()
    A1, A2, A3 = b.alloc(3)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    b.p(-phi, X0); b.p(-phi, X1)
    emit(b, build_ops(float(ctx.theta), A1, A2, A3))
    b.p(phi, X0); b.p(phi, X1)
    b.free([A1, A2, A3])
    return b

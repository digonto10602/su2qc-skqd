"""SUMMARY: test candidate (scratch)"""
import math
FAMILY = "F2"
PARENT = "002"
X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV: out.append((INV[k],) + o[1:])
        elif k in ("rz", "p", "cp"): out.append((k, -o[1]) + o[2:])
        else: out.append(o)
    return out
def _mux(target, controls, fn, open_end=False):
    k = len(controls); n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]; cur = 0
    for s in [i ^ (i >> 1) for i in range(1, n)] + [0]:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target)); cur = s
        if s: ops.append(("rz", a[s], target))
    if open_end:
        assert ops[-1][0] == "cx" and ops[-1][1] == controls[-1]
        ops = ops[:-1]
    return ops
def _emit(b, ops):
    for o in ops:
        k = o[0]
        if k in ("rz", "p"): getattr(b, k)(o[1], o[2])
        elif k == "cp": b.cp(o[1], o[2], o[3])
        else: getattr(b, k)(*o[1:])
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
WFRAME = [('s', 0),('s', 5),('cz', 0, 2),('cz', 1, 6),('cx', 4, 0),('rccx', 0, 6, 5),('s', 5),('rccx', 1, 5, 0),('cx', 2, 0),('x', 0),('x', 6),('rccx', 6, 0, 4),('x', 0),('x', 6),('rccx', 6, 'A1', 0),('x', 3),('rccx', 3, 5, 4),('x', 3),('cx', 0, 4)]
# Z marks (forward frame time t = after op index t-1; t=0 = frame entry) that absorb the open end CZ(MP,QJ)
WZ = [(0, 2), (0, 6), (8, 0), (10, 0), (15, 0), (17, 4)]
def _ops(th, A1, A2, A3):
    sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) and x.startswith("A") else x for x in o) for o in ops]
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]
    chl = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ)]
    tail = [("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    sfr = chl + tail
    core = _mux(M, [X0, "T", QJ], lambda c: -2 * th if c == (0, 1, 0) else 0.0, open_end=True)
    core = [("rccx", RC1(A2), RC2(A2), M) if (o[0] == "cx" and o[1] == "T") else o for o in core]
    smux = [("s", M), ("h", M)] + core + [("h", M), ("sdg", M)] + RES(A2)
    sfr_inv = [("z", QJ)] + _inv(tail) + [("z", M), ("z", QJ)] + _inv(chl)
    strong = sfr + smux + sfr_inv
    wf = sub(WFRAME)
    marks = {}
    for t, w in WZ: marks.setdefault(t, []).append(w)
    wf_marked = []
    for t in range(len(wf) + 1):
        for w in marks.get(t, []): wf_marked.append(("zmark", w))
        if t < len(wf): wf_marked.append(wf[t])
    wk = wf + [("ch", QJ, M)]
    wk_inv = [("ch", QJ, M)] + [("z",) + o[1:] if o[0] == "zmark" else o for o in _inv(wf_marked)]
    rot = [("h", QJ)] + _mux(QJ, [M, A2, MP], lambda c: th if c == (0, 0, 1) else 0.0, open_end=True) + [("h", QJ)]
    pre = TAU + flags
    return pre + strong + wk + rot + wk_inv + _inv(pre)
import os
V=int(os.environ.get("VAR","0"))
RC1=lambda a: a if V&1 else Y0
RC2=lambda a: Y0 if V&1 else a
RES=lambda a: [("cz", (a if V&1 else Y0) if not V&2 else (Y0 if V&1 else a), QJ)] if not V&4 else []
def build(ctx):
    b = ctx.new_builder()
    A1, A2, A3 = b.alloc(3)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    b.p(-phi, X0); b.p(-phi, X1)
    _emit(b, _ops(float(ctx.theta), A1, A2, A3))
    b.p(phi, X0); b.p(phi, X1)
    b.free([A1, A2, A3])
    return b

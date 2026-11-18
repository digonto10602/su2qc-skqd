"""SUMMARY: test
"""
import math
FAMILY = "F4"
PARENT = "003"
X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV: out.append((INV[k],) + o[1:])
        elif k in ("rz", "p"): out.append((k, -o[1]) + o[2:])
        else: out.append(o)
    return out
def _mux(target, controls, fn, closing=True):
    k = len(controls); n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]; cur = 0
    seq = [i ^ (i >> 1) for i in range(1, n)] + ([0] if closing else [])
    for s in seq:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target)); cur = s
        if s: ops.append(("rz", a[s], target))
    return ops
def _rc3x(q0, q1, q2, t):
    return [("h", t), ("t", t), ("cx", q2, t), ("tdg", t), ("h", t), ("cx", q0, t), ("t", t), ("cx", q1, t),
            ("tdg", t), ("cx", q0, t), ("t", t), ("cx", q1, t), ("tdg", t), ("h", t), ("t", t), ("cx", q2, t),
            ("tdg", t), ("h", t)]
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
ORDER = (2, 1, 0)
def _rc3(order):
    q = [(QJ, 0), (X1, 1), (Y0, 1)]; q = [q[i] for i in order]
    neg = [("x", w) for w, n in q if n]
    return neg + _rc3x(q[0][0], q[1][0], q[2][0], X0) + neg
WFRAME = [("s", 0), ("s", 5), ("cz", 1, 6), ("cx", 4, 0), ("rccx", 0, 6, 5), ("s", 5), ("rccx", 1, 5, 0),
          ("cx", 2, 0), ("x", 0), ("x", 6), ("rccx", 6, 0, 4), ("x", 0), ("x", 6)] + _rc3(ORDER) + [
          ("x", 3), ("rccx", 3, 5, 4), ("x", 3), ("cx", 0, 4)]
GSTRONG = [("h", X0), ("cx", M, MP), ("sdg", M), ("x", M), ("ch", QJ, M), ("x", M), ("rccx", MP, M, QJ)]
SCONJ = [("s", M), ("h", M)]
SLOTS = [(0, 4, 6), (0, 6, 6), (1, 2, 2), (8, 2, 2), (9, 2, 4), (18, 0, 2), (47, 0, 4),
         (107, 0, 4), (107, 4, 4), (110, 4, 4), (136, 4, 6), (140, 0, 2), (143, 0, 4), (152, 2, 2), (153, 2, 2)]
PHASE = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}
def _raw(th, phi, A2):
    flags = [("x", X1), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sfn = lambda c: 2 * th if c == (1, 0, 1) else 0.0
    smux = [("rccx", Y0, A2, M) if g == ("cx", "A3", M) else g for g in _mux(M, [X0, QJ, "A3"], sfn)]
    strong = GSTRONG + [("cz", Y0, QJ)] + SCONJ + smux + _inv(SCONJ) + _inv(GSTRONG)
    wfn = lambda c: th if c == (0, 0, 1) else 0.0
    rot = [("h", QJ)] + _mux(QJ, [M, A2, MP], wfn, closing=False) + [("h", QJ)]
    wf = list(WFRAME); pre = TAU + flags
    core = pre + wf + strong + [("ch", QJ, M)] + rot + _inv(wf + [("ch", QJ, M)]) + _inv(pre)
    return [("p", -phi, X0), ("p", -phi, X1)] + core + [("p", phi, X0), ("p", phi, X1)]
def _ops(th, phi, A2, slots=SLOTS):
    ops = _raw(th, phi, A2); ins = {}
    for pos, w, k in slots: ins.setdefault(pos, []).extend((g, w) for g in PHASE[k % 8])
    out = []
    for i, o in enumerate(ops):
        out += ins.get(i, []); out.append(o)
    return out + ins.get(len(ops), [])
def build(ctx):
    b = ctx.new_builder()
    (A2,) = b.alloc(1)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    for o in _ops(float(ctx.theta), phi, A2):
        k = o[0]
        if k in ("rz", "p"): getattr(b, k)(o[1], o[2])
        else: getattr(b, k)(*o[1:])
    b.free([A2])
    return b

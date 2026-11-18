"""SUMMARY: F2-style spin1 block frame rebuilt with a 7-CX relay tau and a new all-rccx weak frame (3 CX + 5 rccx + 2 CZ, found by Z8 syndrome search) that lands all 12 weak 3-chains on (qj, target m) with one 3-control Gray-code Rx(theta); strong pair unchanged (rccx flag + 3-control Rx(2 theta)); eta as a p(-+arg eta) frame on x0, x1
DISCOVERY: The relative phases of rccx (i^{c1 c2} (-1)^{c1 t}) inside a CX/Toffoli frame are linear constraints over Z/8 in the per-position single-qubit phases; a Smith-form syndrome of the rhs decides in one solve whether k extra CZ/CS gates can fix them, so every rccx/Margolus/ccx choice and orientation of a frame is screened in milliseconds.
DISCOVERY: For the 4-Toffoli F2 weak frame no number of extra CZ/CS gates makes an all-rccx version exact (the needed phase is cubic); the 5-Toffoli frame cx(mp,x0) tof(x0,qj->m) tof(x1,m->x0) cx(y0,x0) tof(!x0,!qj->mp) tof(qj,A1->x0) tof(!y1,m->mp) cx(x0,mp) is all-rccx exact with 2 CZ at its entry.
"""
import math
FAMILY = "F4"
PARENT = "001"  # family parent r01-F4-001; datapath follows r01-F2-001 (tau frame + strong segment)
X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
def _ry(sign, q):
    return [("sdg", q), ("h", q), ("t" if sign > 0 else "tdg", q), ("h", q), ("s", q)]
def _lower(ops):
    out = []
    for o in ops:
        if o[0] == "mrg":
            c1, c2, t = o[1:]
            out += _ry(1, t) + [("cx", c2, t)] + _ry(1, t) + [("cx", c1, t)] + _ry(-1, t) + [("cx", c2, t)] + _ry(-1, t)
        else:
            out.append(o)
    return out
def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV: out.append((INV[k],) + o[1:])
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
def _emit(b, ops):
    for o in ops:
        k = o[0]
        if k in ("rz", "p"): getattr(b, k)(o[1], o[2])
        elif k == "cp": b.cp(o[1], o[2], o[3])
        else: getattr(b, k)(*o[1:])
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
WFRAME = [('s', 0),
 ('s', 5),
 ('cz', 0, 2),
 ('cz', 1, 6),
 ('cx', 4, 0),
 ('rccx', 0, 6, 5),
 ('s', 5),
 ('rccx', 1, 5, 0),
 ('cx', 2, 0),
 ('x', 0),
 ('x', 6),
 ('rccx', 6, 0, 4),
 ('x', 0),
 ('x', 6),
 ('rccx', 6, 'A1', 0),
 ('x', 3),
 ('rccx', 3, 5, 4),
 ('x', 3),
 ('cx', 0, 4)]
WD = 5
WCELLS = {(1, 0, 0): 1}
WCTRL = [4, 5, "A2"]
def _ops(th, A1, A2, A3):
    sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) and x.startswith("A") else x for x in o) for o in ops]
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]
    sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    strong = sfr + [("s", M), ("h", M)] + _mux(M, [X0, QJ, A3], lambda c: -2 * th if c == (0, 0, 1) else 0.0) + [("h", M), ("sdg", M)] + _inv(sfr)
    wk = _lower(sub(WFRAME)) + [("ch", QJ, WD)]
    ctrl = [{"A1": A1, "A2": A2}.get(c, c) for c in WCTRL]
    rot = [("h", QJ)] + _mux(QJ, ctrl, lambda c: th * WCELLS.get(c, 0)) + [("h", QJ)]
    pre = TAU + flags
    return pre + sflag + strong + sflag + wk + rot + _inv(wk) + _inv(pre)
def build(ctx):
    b = ctx.new_builder()
    DUMMY = b.alloc(1)
    A3, A2, A1 = b.alloc(3)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    b.p(-phi, X0); b.p(-phi, X1)
    _emit(b, _ops(float(ctx.theta), A1, A2, A3))
    b.p(phi, X0); b.p(phi, X1)
    b.free([A1, A2, A3]); b.free(DUMMY)
    return b

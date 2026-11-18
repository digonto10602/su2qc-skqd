"""SUMMARY: 002 with the strong segment moved inside the weak frame (after its Toffolis, before its ch(qj,m)): there x0 is a common spectator of the strong bright pair, so the strong frame is h + cx + ch + rccx (5 CX/side instead of 6) with cell (A3, x0=1, qj=0) and pivot m; tau frame, A1/A2/A3 flags, all-rccx weak frame and both 3-control Gray-code rotations unchanged (100 CX)
DISCOVERY: twelve-hop: after the 002 weak frame (before its ch(qj,m)) all 8 tau blocks have the same occupancy on (x0,mp,m,qj) (qj=0 only at (mp,m)=(1,0), qj=1 full) and the strong bright pair is |->_x0 (x) {|10,0>, (i|01>+|10>)/sqrt2 |1>}; the strong frame there is h(x0) cx(m->mp) sdg(m) x(m) ch(qj->m) x(m) rccx(mp,m->qj) = 5 CX, and it commutes with the weak rotation (A3=1 vs A2=0 subspaces), so it can sit anywhere inside the weak frame.
DISCOVERY: twelve-hop: isolating the strong pair always needs one Toffoli-class move after the basis fix (no linear frame puts it alone in a 2-condition cell: the empty slots all have qj=0); with A2 instead of A3 as the block control, a classical search over cx/rccx found no frame of cost <=5 for an (A2 + 1 or 2 bits) cell, and the cost-6 (two rccx) frames only tie with A3 + one rccx.
DISCOVERY: twelve-hop: in weak-frame coordinates the A2=0 cells other than (mp,m)=(1,0) hold only qj=1 states (qj=0 empty) and every A2=1 cell holds qj=1 states of both the tau-000 and tau-010 blocks, so the strong pair cannot take a free 2-theta cell of the weak multiplexer without extra Toffoli-class moves.
"""
import math
FAMILY = "F4"
PARENT = "002"  # r02-F4-002: same tau frame, flags, weak frame and weak rotation; strong segment moved into weak-frame coordinates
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
# Strong frame G, applied in the coordinates reached after the weak frame (before its final ch(qj, m)).
# There x0 is a common spectator |-> of the strong bright pair, the hub sits at (mp, m, qj) = (1, 0, 0) and the
# bright middle is (i|01> + |10>)/sqrt2 on (mp, m) with qj = 1.  h(x0) clears the spectator, cx(m -> mp) makes the
# middle a product (m = |y+>), sdg x ch(qj -> m) x sends it to m = 1 for qj = 1 only, and rccx(mp, m -> qj) moves it
# into the empty qj = 0 plane: the pair is then (x0, mp, qj) = (1, 1, 0) with pivot m, alone in the cell
# (A3, x0 = 1, qj = 0).  5 CX per side instead of the 6 CX tau-coordinate frame of 002.
GSTRONG = [("h", X0), ("cx", M, MP), ("sdg", M), ("x", M), ("ch", QJ, M), ("x", M), ("rccx", MP, M, QJ)]
SCONJ = [("s", M), ("h", M)]
def _ops(th, A1, A2, A3):
    sub = lambda ops: [tuple({"A1": A1, "A2": A2, "A3": A3}.get(x, x) if isinstance(x, str) and x.startswith("A") else x for x in o) for o in ops]
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]  # A3 = tau-010 (strong block) indicator; A2, y0 are never changed by the weak frame
    smux = SCONJ + _mux(M, [X0, QJ, A3], lambda c: 2 * th if c == (1, 0, 1) else 0.0) + _inv(SCONJ)
    strong = GSTRONG + smux + _inv(GSTRONG)
    wf = _lower(sub(WFRAME))
    wk = wf + [("ch", QJ, WD)]
    ctrl = [{"A1": A1, "A2": A2}.get(c, c) for c in WCTRL]
    rot = [("h", QJ)] + _mux(QJ, ctrl, lambda c: th * WCELLS.get(c, 0)) + [("h", QJ)]
    pre = TAU + flags + sflag
    # the strong segment acts only on A3 = 1 and the weak rotation only on A2 = 0: disjoint, so both sit inside one frame
    return pre + wf + strong + [("ch", QJ, WD)] + rot + _inv(wk) + _inv(pre)
def build(ctx):
    b = ctx.new_builder()
    A1, A2, A3 = b.alloc(3)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    b.p(-phi, X0); b.p(-phi, X1)
    _emit(b, _ops(float(ctx.theta), A1, A2, A3))
    b.p(phi, X0); b.p(phi, X1)
    b.free([A1, A2, A3])
    return b

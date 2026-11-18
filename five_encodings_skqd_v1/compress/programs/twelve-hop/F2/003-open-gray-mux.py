"""SUMMARY: tau-block spin1 datapath (7-CX tau, F4's all-rccx 5-Toffoli weak frame) with open-ended Gray-code multiplexers (closing CX of both 3-control muxes dropped; the stray CZ(mp,qj) / CZ(qj,m) is absorbed by free Z gates at intermediate frame times) and the strong flag A3 = A2 and Y0 replaced by two in-mux rccx(Y0,A2 -> m) plus one CZ(Y0,qj): 9 wires, 102 -> 99 CX
DISCOVERY: twelve-hop: a Gray-code uniformly controlled Rz can drop its closing CX when the stray CZ(c_last, target) left at the frame boundary lies in the GF(2) span of the classical frame's wire-time functions on the 80 codes; this saves exactly 1 CX per mux (both ends cannot be opened: no Gray Hamiltonian path joins two weight-1 parities), and the stray must commute with the CH between frame and mux (weak mux: c_last = mp works, A2 does not; strong mux: c_last = qj works, x0/A3 do not).
DISCOVERY: twelve-hop: inside the strong Rx(2 theta) mux the A3 control (2 CX) can be replaced by two rccx(Y0, A2 -> m) (6 CX); their relative phases leave (-1)^{Y0 qj}, not absorbable by free Z but fixed by one CZ(Y0,qj) that commutes with the whole mux, so the A3 flag (2 x 3 CX) and its wire disappear: net -1 CX and -1 wire.
"""
import math

FAMILY = "F2"
PARENT = "002"  # family parent r02-F2-002; weak frame and mux layout reused from r02-F4-002 (task best)

X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV:
            out.append((INV[k],) + o[1:])
        elif k in ("rz", "p", "cp"):
            out.append((k, -o[1]) + o[2:])
        else:  # x z h cx cz ch rccx are self-inverse
            out.append(o)
    return out


def _mux(target, controls, fn, open_end=False):
    """Gray-code uniformly controlled Rz; open_end drops the closing CX(controls[-1], target)."""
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
    if open_end:
        assert ops[-1][0] == "cx" and ops[-1][1] == controls[-1]
        ops = ops[:-1]
    return ops


def _emit(b, ops):
    for o in ops:
        k = o[0]
        if k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        elif k == "cp":
            b.cp(o[1], o[2], o[3])
        else:
            getattr(b, k)(*o[1:])


# 7-CX tau frame: X0 = x0+m+qj, X1 = x0+x1+qj, Y0 = x0+y0+mp+m, Y1 = y0+y1+qj
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
# all-rccx 5-Toffoli weak frame of r02-F4-002
WFRAME = [('s', 0), ('s', 5), ('cz', 0, 2), ('cz', 1, 6), ('cx', 4, 0), ('rccx', 0, 6, 5), ('s', 5),
          ('rccx', 1, 5, 0), ('cx', 2, 0), ('x', 0), ('x', 6), ('rccx', 6, 0, 4), ('x', 0), ('x', 6),
          ('rccx', 6, 'A1', 0), ('x', 3), ('rccx', 3, 5, 4), ('x', 3), ('cx', 0, 4)]
# free Z gates (frame time, wire) inserted in the uncompute of the weak frame; they cancel the stray CZ(mp, qj)
# of the open-ended weak mux (GF(2) solve over wire-time functions on the 80 physical codes)
WZ = [(0, 2), (0, 6), (8, 0), (10, 0), (15, 0), (17, 4)]


def _ops(th, A1, A2):
    sub = lambda ops: [tuple({"A1": A1, "A2": A2}.get(x, x) if isinstance(x, str) and x.startswith("A") else x
                             for x in o) for o in ops]
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1),
             ("x", Y1)]
    # strong pair: 3 CH + rccx tail, then Rx(2 theta) on m in the cell (x0=0, Y0 A2=1, qj=0)
    chl = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ)]
    tail = [("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    sfr = chl + tail
    core = _mux(M, [X0, "T", QJ], lambda c: -2 * th if c == (0, 1, 0) else 0.0, open_end=True)
    core = [("rccx", Y0, A2, M) if (o[0] == "cx" and o[1] == "T") else o for o in core]
    smux = [("s", M), ("h", M)] + core + [("h", M), ("sdg", M), ("cz", Y0, QJ)]
    # z gates absorb the stray CZ(qj, m) of the open-ended strong mux
    sfr_inv = [("z", QJ)] + _inv(tail) + [("z", M), ("z", QJ)] + _inv(chl)
    strong = sfr + smux + sfr_inv
    # weak blocks: frame, CH, 3-control Rx(theta) on qj (open-ended), frame inverse with absorbing Z marks
    wf = sub(WFRAME)
    marks = {}
    for t, w in WZ:
        marks.setdefault(t, []).append(w)
    wf_marked = []
    for t in range(len(wf) + 1):
        for w in marks.get(t, []):
            wf_marked.append(("zmark", w))
        if t < len(wf):
            wf_marked.append(wf[t])
    wk = wf + [("ch", QJ, M)]
    wk_inv = [("ch", QJ, M)] + [("z",) + o[1:] if o[0] == "zmark" else o for o in _inv(wf_marked)]
    rot = [("h", QJ)] + _mux(QJ, [M, A2, MP], lambda c: th if c == (0, 0, 1) else 0.0, open_end=True) + [("h", QJ)]
    pre = TAU + flags
    return pre + strong + wk + rot + wk_inv + _inv(pre)


def build(ctx):
    b = ctx.new_builder()
    A1, A2 = b.alloc(2)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    b.p(-phi, X0)
    b.p(-phi, X1)
    _emit(b, _ops(float(ctx.theta), A1, A2))
    b.p(phi, X0)
    b.p(phi, X1)
    b.free([A1, A2])
    return b

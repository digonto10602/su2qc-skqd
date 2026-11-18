"""SUMMARY: pair frame (3 doubly-controlled H + 3 Toffolis) turns all 13 hopping components into qubit-qj pairs; shared rccx indicators drive two multiplexed Rx (weak chains merged into one flag, strong pair alone); eta as a phase frame
DISCOVERY: every component of the eta=+1 hop becomes a two-level pair differing only in qj (strong pair: in qj, x0, y0) after a Clifford+Toffoli frame of 47 CX; 12 weak pairs then share one +theta rotation flag after one CZ(y1,qj) and one Z(x0) sign fix in the frame.
DISCOVERY: relative-phase Toffolis (rccx) are safe for every indicator computed from non-qj wires inside the core (their diagonal phases commute with the qj-multiplexor), but not for the frame Toffolis (tested: all four fail).
"""
import cmath
import math
FAMILY = "F4"
PARENT = None
VAR = "cccc"
MCH = "z"

INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


def _tof(c0, c1, t, var):
    if var.isupper():
        c0, c1 = c1, c0
    v = var.lower()
    if v == "c":
        return [("ccx", (), (c0, c1, t))]
    g = [("rccx", (), (c0, c1, t))]
    if v in ("z", "f"):
        g.append(("cz", (), (c0, t)))
    if v in ("s", "f"):
        g.append(("cp", (math.pi / 2,), (c0, c1)))
    return g


def _neg(ctrls):
    return [("x", (), (c,)) for c, v in ctrls if not v]


def _ry(a_t, q):  # Ry(+-pi/4) up to phase: sdg h t h s
    return [("sdg", (), (q,)), ("h", (), (q,)), (a_t, (), (q,)), ("h", (), (q,)), ("s", (), (q,))]


def _mch(ctrls, t, anc):
    (c0, _), (c1, _) = ctrls
    g = _neg(ctrls)
    if MCH == "z":
        g += _ry("tdg", t) + [("ccz", (), (c0, c1, t))] + _ry("t", t)
    else:
        g += [("rccx", (), (c0, c1, anc)), ("ch", (), (anc, t)), ("rccx", (), (c0, c1, anc))]
    return g + _neg(ctrls)


def _frame(w, anc):
    x0, x1, y0, y1, p, m, j = (w[k] for k in ("x0", "x1", "y0", "y1", "qmp", "qm", "qj"))
    g = []
    cx = lambda a, b: ("cx", (), (a, b))
    g += [cx(x0, x1), cx(y0, y1), ("cz", (), (y1, j))]
    g += [cx(x0, y0)] + _mch(((x1, 0), (y1, 0)), x0, anc) + [cx(x0, y0)]
    g += [cx(m, x0), ("z", (), (x0,)), cx(p, y0)]
    g += _mch(((j, 1), (x1, 1)), m, anc) + [("z", (), (p,))] + _mch(((j, 1), (y1, 1)), p, anc)
    g += _tof(x1, x0, m, VAR[0])
    g += [("x", (), (y0,))] + _tof(y1, y0, p, VAR[1]) + [("x", (), (y0,))]
    g += [cx(x0, y0), cx(m, y0), cx(p, y0), cx(y1, y0)]
    g += _tof(x1, y0, x0, VAR[2])
    return g


def _inv(g):
    out = []
    for n, pr, q in reversed(g):
        if n in ("p", "cp", "rz", "crx", "crz"):
            out.append((n, tuple(-v for v in pr), q))
        else:
            out.append((INV.get(n, n), pr, q))
    return out


def _ucrx(ctrls, t, phis):
    """multiplexed Rx on t: angle phis[idx] where bit i of idx = value of ctrls[i] (Gray-code UCR)."""
    k = len(ctrls)
    n = 1 << k
    gray = [i ^ (i >> 1) for i in range(n)]
    th = []
    for i in range(n):
        s = 0.0
        for c in range(n):
            s += phis[c] * (-1) ** bin(gray[i] & c).count("1")
        th.append(s / n)
    g = [("h", (), (t,))]
    for i in range(n):
        g.append(("rz", (th[i],), (t,)))
        flip = gray[i] ^ gray[(i + 1) % n]
        g.append(("cx", (), (ctrls[flip.bit_length() - 1], t)))
    g.append(("h", (), (t,)))
    return g


def _core(w, A, theta):
    x0, x1, y0, y1, p, m, j = (w[k] for k in ("x0", "x1", "y0", "y1", "qmp", "qm", "qj"))
    r, u, k1, k2, k3 = A
    X = lambda *qs: [("x", (), (q,)) for q in qs]
    R = lambda c0, c1, t: [("rccx", (), (c0, c1, t))]
    cx = lambda a, b: [("cx", (), (a, b))]
    g = cx(j, x1) + cx(j, y1)
    # strong pair (pair frame CX(qj->x0), CX(qj->y0)); y0 register holds y0^m^p^y1 there (= y0 on the flagged cells)
    g += cx(x0, y0) + cx(j, x0)
    comp = X(x1, y1) + R(x1, y1, k1) + X(x1, y1)
    comp += X(p, m) + R(p, m, k2) + X(p, m)
    comp += R(k1, k2, k3)
    phis = [0.0] * 8
    phis[0b101] = -2 * theta   # k3=1 (bit0), x0=0 (bit1), y0=1 (bit2)
    g += comp + _ucrx([k3, x0, y0], j, phis) + _inv(comp)
    # weak chains: y0 register := p1 = p^y0^y1 ; angle theta iff ~p1 & u, m1 = m^x0x1, u = y1 ? ~m1 : x1&~p
    g += cx(j, x0) + cx(j, y0) + cx(m, y0)
    comp = R(x1, x0, m)
    comp += X(p) + R(x1, p, r) + X(p)
    comp += X(m) + R(y1, m, u) + X(m)
    comp += X(y1) + R(y1, r, u) + X(y1)
    g += comp + _ucrx([y0, u], j, [0.0, 0.0, theta, 0.0]) + _inv(comp)
    g += cx(x0, y0) + cx(m, y0) + cx(j, y0) + cx(j, y1) + cx(j, x1)
    return g


def _phase(q, ang):
    """p(ang) on q, emitted as Clifford+T when ang is a multiple of pi/4."""
    k = ang / (math.pi / 4)
    if abs(k - round(k)) > 1e-12:
        return [("p", (ang,), (q,))]
    k = int(round(k)) % 8
    names = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}
    return [(n, (), (q,)) for n in names.get(k, [])]


def build(ctx):
    b = ctx.new_builder()
    w = ctx.wires
    phi = cmath.phase(ctx.eta)
    fa = None
    A = b.alloc(5)
    W = _frame(w, fa)
    seq = _phase(w["x0"], -phi) + _phase(w["x1"], -phi)
    seq += W + _core(w, A, ctx.theta) + _inv(W)
    seq += _phase(w["x0"], phi) + _phase(w["x1"], phi)
    for n, pr, q in seq:
        getattr(b, n)(*pr, *q)
    b.free(A)
    return b

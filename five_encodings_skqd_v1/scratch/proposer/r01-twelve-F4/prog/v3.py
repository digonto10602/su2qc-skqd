"""SUMMARY: draft v3
"""
import cmath, math, os
FAMILY = "F4"
PARENT = None
VAR = os.environ.get("VAR", "")  # per-Toffoli variant letters for T1,T2,T3,G : c=ccx r=rccx z=rccx+cz s=rccx+cs ; uppercase = swap controls
VAR = (VAR + "cccc")[:4]
MCH = os.environ.get("MCH", "z")  # z = ccz-based, r = rccx/ch/rccx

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
    g += [cx(y1, y0), cx(p, y0), cx(m, y0), cx(x0, y0)]
    g += [cx(j, x1), cx(j, y1)]
    # G: x0, y0 ^= qj & ~x1 & ~y1
    g += [("x", (), (x1,)), ("x", (), (y1,)), ("rccx", (), (x1, y1, anc)), cx(x0, y0)]
    g += _tof(anc, j, x0, VAR[3])
    g += [cx(x0, y0), ("rccx", (), (x1, y1, anc)), ("x", (), (x1,)), ("x", (), (y1,))]
    return g


def _inv(g):
    out = []
    for n, pr, q in reversed(g):
        if n in ("p", "cp", "rz", "crx", "crz"):
            out.append((n, tuple(-v for v in pr), q))
        else:
            out.append((INV.get(n, n), pr, q))
    return out


def _core(w, A, theta):
    x0, x1, y0, y1, p, m, j = (w[k] for k in ("x0", "x1", "y0", "y1", "qmp", "qm", "qj"))
    a, e, bb, f, g_, hh, s1, s = A
    X = lambda *qs: [("x", (), (q,)) for q in qs]
    R = lambda c0, c1, t: [("rccx", (), (c0, c1, t))]
    comp = []
    comp += X(y0) + R(y1, y0, p) + X(y0)          # tq
    comp += R(x1, x0, m)                          # tm
    comp += X(p, m) + R(p, m, a) + X(p, m)
    comp += R(a, y1, e)
    comp += X(y0, y1) + R(y0, y1, bb) + X(y0, y1)
    comp += X(p) + R(p, x1, f) + X(p)
    comp += R(bb, f, e)
    comp += X(x0, x1) + R(x0, x1, g_) + X(x0, x1)
    comp += X(y1) + R(y0, y1, hh) + X(y1)
    comp += R(g_, hh, s1) + R(s1, a, s)
    rot = [("crx", (theta,), (e, j)), ("crx", (-2 * theta,), (s, j))]
    return comp + rot + _inv(comp)


def build(ctx):
    b = ctx.new_builder()
    w = ctx.wires
    phi = cmath.phase(ctx.eta)
    fa = b.alloc(1)[0]
    A = b.alloc(8)
    W = _frame(w, fa)
    seq = [("p", (-phi,), (w["x0"],)), ("p", (-phi,), (w["x1"],))]
    seq += W + _core(w, A, ctx.theta) + _inv(W)
    seq += [("p", (phi,), (w["x0"],)), ("p", (phi,), (w["x1"],))]
    for n, pr, q in seq:
        getattr(b, n)(*pr, *q)
    b.free(A)
    b.free([fa])
    return b

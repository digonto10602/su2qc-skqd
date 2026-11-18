"""SUMMARY: draft v1
"""
import cmath
FAMILY = "F4"
import os
RC = set(int(v) for v in os.environ.get("RC","").split(",") if v)
PARENT = None


def _frame(w):
    x0, x1, y0, y1, p, m, j = (w[k] for k in ("x0", "x1", "y0", "y1", "qmp", "qm", "qj"))
    ops = []
    ops += [("cx", x0, x1), ("cx", y0, y1), ("cz", y1, j)]
    ops += [("cx", x0, y0), ("mch", ((x1, 0), (y1, 0)), x0), ("cx", x0, y0)]
    ops += [("cx", m, x0), ("z", x0), ("cx", p, y0)]
    ops += [("mch", ((j, 1), (x1, 1)), m), ("z", p), ("mch", ((j, 1), (y1, 1)), p)]
    ops += [("mcx", ((x1, 1), (x0, 1)), m), ("mcx", ((y1, 1), (y0, 0)), p)]
    ops += [("cx", x0, y0), ("cx", m, y0), ("cx", p, y0), ("cx", y1, y0),
            ("mcx", ((x1, 1), (y0, 1)), x0),
            ("cx", y1, y0), ("cx", p, y0), ("cx", m, y0), ("cx", x0, y0)]
    ops += [("cx", j, x1), ("cx", j, y1)]
    ops += [("mcx3", ((j, 1), (x1, 0), (y1, 0)), (x0, y0))]
    ops += [("mcx", ((y1, 1), (y0, 0)), p), ("mcx", ((x1, 1), (x0, 1)), m)]
    n = 0
    for i, o in enumerate(ops):
        if o[0] in ("mcx", "mcx3"):
            ops[i] = o + (n in RC,)
            n += 1
    return ops


def _emit(b, op):
    k = op[0]
    if k in ("cx", "cz"):
        getattr(b, k)(op[1], op[2])
    elif k in ("z", "x", "h"):
        getattr(b, k)(op[1])
    elif k in ("mch", "mcx"):
        (c1, v1), (c2, v2) = op[1]
        t = op[2]
        for c, v in op[1]:
            if not v:
                b.x(c)
        if k == "mcx":
            (b.rccx if op[3] else b.ccx)(c1, c2, t)
        else:
            a = b.alloc(1)[0]
            b.rccx(c1, c2, a)
            b.ch(a, t)
            b.rccx(c1, c2, a)
            b.free([a])
        for c, v in op[1]:
            if not v:
                b.x(c)
    elif k == "mcx3":
        (c1, v1), (c2, v2), (c3, v3) = op[1]
        for c, v in op[1]:
            if not v:
                b.x(c)
        a = b.alloc(1)[0]
        b.rccx(c2, c3, a)
        t0, t1 = op[2]
        b.cx(t0, t1)
        (b.rccx if op[3] else b.ccx)(a, c1, t0)
        b.cx(t0, t1)
        b.rccx(c2, c3, a)
        b.free([a])
        for c, v in op[1]:
            if not v:
                b.x(c)
    else:
        raise ValueError(k)


def _core(b, w, theta):
    x0, x1, y0, y1, p, m, j = (w[k] for k in ("x0", "x1", "y0", "y1", "qmp", "qm", "qj"))
    A = b.alloc(8)
    a, e, bb, f, g, hh, s1, s = A
    comp = []
    # a = ~p & ~m ; e = a & y1 ; bb = ~y0&~y1 ; f = ~p & x1 ; e ^= bb & f
    comp += [("n", (p, m)), ("r", p, m, a), ("n", (p, m)),
             ("r", a, y1, e),
             ("n", (y0, y1)), ("r", y0, y1, bb), ("n", (y0, y1)),
             ("n", (p,)), ("r", p, x1, f), ("n", (p,)),
             ("r", bb, f, e),
             ("n", (x0, x1)), ("r", x0, x1, g), ("n", (x0, x1)),
             ("n", (y1,)), ("r", y0, y1, hh), ("n", (y1,)),
             ("r", g, hh, s1), ("r", s1, a, s)]
    def run(seq):
        for o in seq:
            if o[0] == "n":
                for q in o[1]:
                    b.x(q)
            else:
                b.rccx(o[1], o[2], o[3])
    run(comp)
    b.crx(theta, e, j)
    b.crx(-2 * theta, s, j)
    run(list(reversed(comp)))
    b.free(A)


def build(ctx):
    b = ctx.new_builder()
    w = ctx.wires
    phi = cmath.phase(ctx.eta)
    ops = _frame(w)
    for q in (w["x0"], w["x1"]):
        b.p(-phi, q)
    for op in ops:
        _emit(b, op)
    _core(b, w, ctx.theta)
    for op in reversed(ops):
        _emit(b, op)
    for q in (w["x0"], w["x1"]):
        b.p(phi, q)
    return b

"""SUMMARY: spin1-diag: linear tau-frame (9 CX) splits the 80 codes into 8 hop-invariant blocks; a Toffoli frame aligns the 12 weak 3-chains so one CH + one 3-control Gray-code Rx(theta) on qj does all of them; the strong 6-chain is a separate 3-control Rx(2 theta) after a CH/rccx frame
"""
import math

FAMILY = "F2"
PARENT = "000"

# local wires (fixed by the spec): x0 x1 y0 y1 m' m qj
X0, X1, Y0, Y1, MP, M, QJ = range(7)


def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k == "s":
            out.append(("sdg",) + o[1:])
        elif k == "sdg":
            out.append(("s",) + o[1:])
        elif k in ("rz", "p"):
            out.append((k, -o[1]) + o[2:])
        else:  # x z h cx cz ch ccx rccx cswap are self-inverse
            out.append(o)
    return out


def _mux(target, controls, fn):
    """Gray-code uniformly controlled rz: rz(fn(c)) on target for control bits c; 2^k CX."""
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


def build(ctx):
    b = ctx.new_builder()
    A1, A2, A3 = b.alloc(3)
    th = float(ctx.theta)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)

    # tau frame: afterwards x0 = w (chain index), (x1, y0, y1) = tau, a label invariant under the hop
    tauf = [("cx", M, X0), ("cx", M, X1), ("cx", MP, Y0), ("cx", MP, Y1), ("cx", QJ, X0), ("cx", QJ, Y0),
            ("cx", X0, X1), ("cx", X0, Y0), ("cx", X0, Y1)]
    flag = [("x", X1), ("rccx", X1, Y1, A1), ("x", X1)]                     # A1 = tau in {001, 011}
    eflag = [("cx", Y0, Y1), ("x", X1), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1), ("cx", Y0, Y1)]  # A2 = tau in {000, 011}
    sflag = [("rccx", A1, A2, A3)]                                          # A3 = tau == 011 (strong block)
    # strong 6-chain: bright pair -> labels 0000 / 0100 on (w, m, m', qj)
    sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    strong = sfr + [("s", M), ("h", M)] + _mux(M, [X0, QJ, A3], lambda c: -2 * th if c == (0, 0, 1) else 0.0) \
        + [("h", M), ("sdg", M)] + _inv(sfr)
    # weak 3-chains: Toffoli frame -> C = (c,0,0,0), leaves (c,0,v,1) on (w, m, m', qj)
    W = [("cx", A1, X0),
         ("cx", M, MP), ("x", X1), ("ccx", X1, MP, M), ("x", X1),
         ("cx", M, X0), ("ccx", QJ, X0, M), ("cx", M, X0),
         ("cx", X1, Y1), ("cx", Y0, Y1), ("x", Y1), ("cswap", Y1, M, MP), ("x", Y1), ("cx", Y0, Y1), ("cx", X1, Y1),
         ("x", Y0), ("ccx", QJ, Y0, M), ("x", Y0)]
    D = [("x", X1), ("cz", X1, MP), ("x", X1), ("cz", QJ, X0), ("cz", QJ, X1), ("cz", QJ, Y0)]
    wk = W + D + [("ch", QJ, MP)]
    rot = [("h", QJ)] + _mux(QJ, [M, MP, A2], lambda c: th if c == (0, 0, 0) else 0.0) + [("h", QJ)]
    pre = tauf + flag + eflag
    ops = pre + sflag + strong + sflag + wk + rot + _inv(wk) + _inv(pre)

    _phase(b, -phi, X0)
    _phase(b, -phi, X1)
    for o in ops:
        k = o[0]
        if k == "cswap":
            _, c, p, q = o
            b.cx(q, p); b.ccx(c, p, q); b.cx(q, p)
        elif k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        else:
            getattr(b, k)(*o[1:])
    _phase(b, phi, X0)
    _phase(b, phi, X1)
    b.free([A1, A2, A3])
    return b

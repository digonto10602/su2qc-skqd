"""SUMMARY: spin1-diag: a 9-CX linear tau-frame splits the 80 codes into 8 hop-invariant blocks; a Toffoli frame + CZ/CS sign fix + one CH put all 12 weak 3-chains on one pair (m=m'=0, target qj) -> one 3-control Gray-code Rx(theta); the strong 6-chain gets a CH/rccx frame and one 3-control Rx(2 theta)
DISCOVERY: twelve-hop: the 9-CX linear frame of build() makes tau=(x1,y0,y1) hop-invariant: 8 blocks of 10 codes = 1 isolated (tau=000), 1 strong 6-chain (011), 6 blocks with two weak 3-chains each (center j0, two j1 leaves)
DISCOVERY: twelve-hop: in the tau frame the 12 weak chains fall into 3 affine classes (A/D: not t1; B/C: t1 and t2=t3; E: t1 and t2!=t3) whose leaves vary in m, m', w; chain signs are (-1)^(c+t1+t2), relative leaf sign -1 only in A/D, so 4-5 CX of CZ/CS fix all 12
DISCOVERY: twelve-hop: strong 6-chain = one pair (A+B)/sqrt2 <-> w_b, coupling 1; after CH(qj->m), CH(qj->m'), CH(!qj->w), rccx(m,!m'->qj) it is the pair 0000/0100 with the other (w=0,qj=0) pair empty: a 3-control Rx(2 theta) (8 CX) on the tau=011 flag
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
        elif k in ("rz", "p", "cp"):
            out.append((k, -o[1]) + o[2:])
        else:  # x z h cx cz ch ccx rccx cswap are self-inverse (rccx^2 = 1)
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

    # tau frame (9 CX): afterwards x0 = w (chain index), (x1, y0, y1) = (t1, t2, t2^t3), labels invariant under the hop
    tauf = [("cx", M, X0), ("cx", M, X1), ("cx", Y0, Y1), ("cx", QJ, Y1), ("cx", MP, Y0), ("cx", QJ, X0),
            ("cx", QJ, Y0), ("cx", X0, X1), ("cx", X0, Y0)]
    # A1 = [tau in {000, 001}], A2 = [tau in {000, 011}] (tau-only flags, so the rccx phases cancel)
    flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
    sflag = [("rccx", A2, Y0, A3)]  # A3 = [tau == 011] (strong block)
    # strong 6-chain: bright pair -> labels 0000 / 0100 on (w, m, m', qj); the other (w=0, qj=0) pair is empty
    sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
    strong = sfr + [("s", M), ("h", M)] + _mux(M, [X0, QJ, A3], lambda c: -2.02 * th if c == (0, 0, 1) else 0.0) \
        + [("h", M), ("sdg", M)] + _inv(sfr)
    # weak 3-chains: Toffoli frame -> C = (c,0,0,0), leaves (c,0,v,1) on (w, m, m', qj)
    W = [("cx", A1, X0),
         ("cx", M, MP), ("x", X1), ("ccx", X1, MP, M), ("x", X1),
         ("cx", M, X0), ("ccx", QJ, X0, M), ("cx", M, X0),
         ("cx", X1, Y1), ("x", Y1), ("cswap", Y1, M, MP), ("x", Y1), ("cx", X1, Y1),
         ("x", Y0), ("rccx", QJ, Y0, M), ("x", Y0)]
    # chain signs (incl. the rccx phase): every bright leaf -> |+> on m' with coupling +1/2
    D = [("s", QJ), ("z", MP), ("cz", QJ, X0), ("cz", QJ, X1), ("cp", math.pi / 2, QJ, Y0), ("cz", MP, X1)]
    wk = W + D + [("ch", QJ, MP)]
    rot = [("h", QJ)] + _mux(QJ, [M, MP, A2], lambda c: th if c == (0, 0, 0) else 0.0) + [("h", QJ)]
    pre = tauf + flags
    ops = pre + sflag + strong + sflag + wk + rot + _inv(wk) + _inv(pre)

    _phase(b, -phi, X0)
    _phase(b, -phi, X1)
    for o in ops:
        k = o[0]
        if k == "cswap":
            _, c, p, q = o
            b.cx(q, p)
            b.ccx(c, p, q)
            b.cx(q, p)
        elif k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        elif k == "cp":
            b.cp(o[1], o[2], o[3])
        else:
            getattr(b, k)(*o[1:])
    _phase(b, phi, X0)
    _phase(b, phi, X1)
    b.free([A1, A2, A3])
    return b

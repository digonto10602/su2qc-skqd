"""SUMMARY: 003 with phase-level trims from a Z/8 phase-slot solve over all classical frame positions: weak-frame entry CZ(x0,y0) dropped (-2 CX), weak Gray-code Rx(theta) opened (-1 CX), A3 flag replaced by two in-mux rccx(y0,A2->m) + CZ(y0,qj) (-1 CX), A1 flag replaced by one RC3X (-1 wire), negated controls folded into T signs, rccx/cz/ch lowered so a peephole merges h-h and T-power neighbours: 96 CX, 8 wires, depth 180
DISCOVERY: twelve-hop: with free Z/8 phases at all classical positions of tau + flags + weak frame on both sides (solve D_out U0 D_in = e^{ig} T mod 8 on the 80 codes), the entry CZ(x0,y0) of the 003 weak frame is redundant, but CZ(x1,qj) is not, and none of the 30 BFS-minimal 7-CX tau circuits carries the x0^x1 wire value that would absorb it.
DISCOVERY: twelve-hop: after the tau-linear map L (x1^=x0, y1^=y0, mp^=x0, m^=x0^y0^mp; 5 CX) the leaf pairs of the X, Y and XY weak classes differ by e_b+e_d, e_b+e_c, e_b+e_c+e_d (b = x0^mp, c = y0, d = x0), so Toffoli(!X, b -> c) and Toffoli(!Y, b -> d) align all 24 leaves on one H bit b; what stays class-dependent is the centre-to-bright offset (no affine map over all 12 chains), so centre placement needs class-controlled Toffolis and the F4 datapath cannot reach the F1 76 CX.
DISCOVERY: twelve-hop: the strong 6-chain with one Hadamard on its middle pair is K_{2,2} between {A,B} and {nu0,nu1} with coupling 1/2, i.e. two commuting perfect matchings (A-nu0, B-nu1) and (A-nu1, B-nu0), each exactly a weak-type Rx(theta) pair; the strong Gray mux cannot be opened (its stray CZ does not commute with ch(qj,m)).
"""
import math
FAMILY = "F4"
PARENT = "003"  # r03-F4-003: same tau frame, A2 flag, all-rccx weak frame, strong frame and Gray-code rotations
X0, X1, Y0, Y1, MP, M, QJ = range(7)
INV = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}
FLIP = {"t": "tdg", "tdg": "t"}


def _inv(ops):
    out = []
    for o in reversed(ops):
        k = o[0]
        if k in INV:
            out.append((INV[k],) + o[1:])
        elif k in ("rz", "p"):
            out.append((k, -o[1]) + o[2:])
        else:
            out.append(o)
    return out


def _mux(target, controls, fn, closing=True):
    """Gray-code uniformly controlled Rz on target; closing=False drops the last CX (open-ended)."""
    k = len(controls)
    n = 2 ** k
    phi = [fn(tuple((i >> j) & 1 for j in range(k))) for i in range(n)]
    a = [sum(phi[i] * (-1) ** bin(i & s).count("1") for i in range(n)) / n for s in range(n)]
    ops = [("rz", a[0], target)]
    cur = 0
    seq = [i ^ (i >> 1) for i in range(1, n)] + ([0] if closing else [])
    for s in seq:
        j = (s ^ cur).bit_length() - 1
        ops.append(("cx", controls[j], target))
        cur = s
        if s:
            ops.append(("rz", a[s], target))
    return ops


def _neg(seq, negs, t):
    """Negate the controls `negs` of a T/CX relative-phase Toffoli on target t without X gates on the controls:
    X_c CX(c,t) X_c = CX(c,t) X_t, and the X_t are pushed to the end (T <-> Tdg, through CX targets); a final
    X_t H_t leaves a Z_t that is a pure phase on a classical wire and is absorbed by the Z/8 slots."""
    out, pend = [], 0
    for g in seq:
        if pend and g[0] in FLIP and g[1] == t:
            g = (FLIP[g[0]], t)
        elif pend and g[0] == "h" and g[1] == t:
            pend = 0  # X H = H Z: the Z is dropped (absorbed by the phase slots)
        out.append(g)
        if g[0] == "cx" and g[2] == t and g[1] in negs:
            pend ^= 1
    assert not pend
    return out


def _rccx(c1, c2, t, n1=0, n2=0):
    """rccx (Margolus, 3 CX) with optional negated controls"""
    seq = [("h", t), ("t", t), ("cx", c2, t), ("tdg", t), ("cx", c1, t), ("t", t), ("cx", c2, t), ("tdg", t), ("h", t)]
    return _neg(seq, [c for c, n in ((c1, n1), (c2, n2)) if n], t)


def _rc3x(q0, q1, q2, t, n0=0, n1=0):
    """relative-phase 3-control Toffoli (6 CX, 8 T), optional negated q0, q1"""
    seq = [("h", t), ("t", t), ("cx", q2, t), ("tdg", t), ("h", t), ("cx", q0, t), ("t", t), ("cx", q1, t),
           ("tdg", t), ("cx", q0, t), ("t", t), ("cx", q1, t), ("tdg", t), ("h", t), ("t", t), ("cx", q2, t),
           ("tdg", t), ("h", t)]
    return _neg(seq, [c for c, n in ((q0, n0), (q1, n1)) if n], t)


CZ1 = ("cz", 1, 6)
CZ2 = ('cz', 2, 6)
LOWER_SMUX = True
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
WFRAME = ([("s", 0), ("s", 5), CZ1, ("cx", 4, 0), ("rccx", 0, 6, 5), ("s", 5), ("rccx", 1, 5, 0), ("cx", 2, 0)]
          + _rccx(6, 0, 4, 1, 1) + _rc3x(X1, Y0, QJ, X0, 1, 1) + _rccx(3, 5, 4, 1, 0) + [("cx", 0, 4)])
GSTRONG = [("h", X0), ("cx", M, MP), ("sdg", M), ("x", M), ("ch", QJ, M), ("x", M), ("rccx", MP, M, QJ)]
SCONJ = [("s", M), ("h", M)]
SLOTS = [(0, 4, 6), (0, 6, 6), (1, 2, 2), (8, 2, 2), (9, 2, 4), (22, 0, 2), (35, 4, 4), (53, 0, 4), (62, 4, 4), (170, 4, 6), (172, 0, 2), (175, 0, 4), (188, 2, 2), (189, 2, 2)]
PHASE = {1: ["t"], 2: ["s"], 3: ["s", "t"], 4: ["z"], 5: ["z", "t"], 6: ["sdg"], 7: ["tdg"]}


def _raw(th, phi, A2):
    flags = _rccx(X1, Y1, A2, 1, 1)
    sfn = lambda c: 2 * th if c == (1, 0, 1) else 0.0
    smux = []
    for g in _mux(M, [X0, QJ, "A3"], sfn):
        if g == ("cx", "A3", M):
            smux += _rccx(Y0, A2, M) if LOWER_SMUX else [("rccx", Y0, A2, M)]
        else:
            smux.append(g)
    strong = GSTRONG + [CZ2] + SCONJ + smux + _inv(SCONJ) + _inv(GSTRONG)
    wfn = lambda c: th if c == (0, 0, 1) else 0.0
    rot = [("h", QJ)] + _mux(QJ, [M, A2, MP], wfn, closing=False) + [("h", QJ)]
    wf = list(WFRAME)
    pre = TAU + flags
    core = pre + wf + strong + [("ch", QJ, M)] + rot + _inv(wf + [("ch", QJ, M)]) + _inv(pre)
    return [("p", -phi, X0), ("p", -phi, X1)] + core + [("p", phi, X0), ("p", phi, X1)]


def _ops(th, phi, A2, slots=SLOTS):
    ops = _raw(th, phi, A2)
    ins = {}
    for pos, w, k in slots:
        ins.setdefault(pos, []).extend((g, w) for g in PHASE[k % 8])
    out = []
    for i, o in enumerate(ops):
        out += ins.get(i, [])
        out.append(o)
    return _peep(_lower(out + ins.get(len(ops), [])))


POW = {"t": 1, "s": 2, "z": 4, "sdg": 6, "tdg": 7}
GATE = {1: "t", 2: "s", 4: "z", 6: "sdg", 7: "tdg"}


def _lower(ops):
    """the builder's own lowering of rccx, cz, ch (so that the peephole sees inside them)"""
    out = []
    for g in ops:
        if g[0] == "rccx":
            out += _rccx(*g[1:])
        elif g[0] == "cz":
            out += [("h", g[2]), ("cx", g[1], g[2]), ("h", g[2])]
        elif g[0] == "ch":
            c, t = g[1:]
            out += [("s", t), ("h", t), ("t", t), ("cx", c, t), ("tdg", t), ("h", t), ("sdg", t)]
        else:
            out.append(g)
    return out


def _peep(ops):
    """exact rewrite: cancel h-h / x-x neighbours on a wire; merge diagonal T-powers on a wire through CX
    controls and into the angle-dependent rz gates (a fixed phase folded into an rz costs no T)."""
    out, hist = [], {}
    for g in ops:
        k = g[0]
        if k in ("rz", "p"):
            qs = [g[2]]
        else:
            qs = list(g[1:])
        if k in ("h", "x"):
            w = qs[0]
            st = hist.get(w, [])
            if st and out[st[-1]] is not None and out[st[-1]][0] == k:
                out[st[-1]] = None
                st.pop()
                continue
        if k in POW:
            w = qs[0]
            merged = False
            for idx in reversed(hist.get(w, [])):
                o = out[idx]
                if o is None:
                    continue
                if o[0] == "cx" and o[1] == w:
                    continue
                if o[0] in POW:
                    tot = (POW[o[0]] + POW[k]) % 8
                    if tot == 0:
                        out[idx] = None
                        merged = True
                    elif tot in GATE:
                        out[idx] = (GATE[tot], w)
                        merged = True
                    break
                if o[0] == "rz":
                    out[idx] = ("rz", o[1] + POW[k] * math.pi / 4, w)
                    merged = True
                    break
                break
            if merged:
                continue
        out.append(g)
        for q in qs:
            hist.setdefault(q, []).append(len(out) - 1)
        for q in qs:
            hist[q] = [i for i in hist[q] if out[i] is not None]
    return [g for g in out if g is not None]


def build(ctx):
    b = ctx.new_builder()
    (A2,) = b.alloc(1)
    phi = math.atan2(ctx.eta.imag, ctx.eta.real)
    for o in _ops(float(ctx.theta), phi, A2):
        k = o[0]
        if k in ("rz", "p"):
            getattr(b, k)(o[1], o[2])
        else:
            getattr(b, k)(*o[1:])
    b.free([A2])
    return b

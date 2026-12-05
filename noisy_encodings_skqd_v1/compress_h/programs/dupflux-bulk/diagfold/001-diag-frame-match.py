"""F2 diagfold, first move: split the diagonal group into per-vertex diagonal blocks, slide each block to the term
whose frame already holds its parity, and fold it there.

SUMMARY: the diag factor becomes one diagonal block per vertex (corner: phase on the parity of its two flux bits; interior: phases on the flux parity P, on P*iw and on iw) plus single-wire phases, all solved once from the diag generator on the valid codes of both sectors; a block may leave the diag across every whole term whose generator commutes with it on both sectors and then enter the tail (head) gates of the next term that commute with it on the whole register; a corner block is one rzz or a cx-p-cx and an interior block a two-CX fold onto any duplicated-flux copy of its wires; position and form of every block are chosen by coordinate descent on the pp2-finished key at fixed reference angles, and the plain H3 circuit is kept unless beaten.
WHY: every block is a diagonal operator equal on each valid code to its part of exp(-i theta H_diag) (linear identity in the features checked to 1e-10, duplicated-flux wires are equal on valid codes, folds are undone), it crosses only whole terms whose generator commutes with it on both sectors (their exact unitaries commute with it on the valid subspace, which every term circuit preserves) and inside a term only gates that commute with it on the whole register, so the segment equals the ordered product on the valid states up to one global phase, and the choice reads gate counts at fixed angles only (one skeleton, angles -theta w affine).
DISCOVERY: the valid codes of duplicated flux span a 13-dim affine space at 2x3 whose only linear constraints are the 7 duplicated-flux equalities; even with don't-cares an interior vertex needs both P and P^iw (P*iw is 1 only on flux 111 with iw=1), so an isolated interior block stays at 5 two-qubit gates, while a corner drops from cx-p-cx (2) to one rzz.
DISCOVERY: the mass block of a vertex (corner parity; interior P, P*iw and iw phases together, but not without the iw phase) commutes on both sectors with every plaquette and every hop that does not end at that vertex, so it can sit inside the last hop at the vertex and reuse that hop's fold (2x3: hop5's tail holds P of vertex 3, the block costs one cp there).
DISCOVERY: at 2x3 the diag now costs net 2 two-qubit gates in an HPD layer (855 against 853 for the layer without diag, was 859) and 5 in an HD layer (674 against 669, was 687); a fixed-angle pp2 key search over block placement is enough to find this.
"""
FAMILY = "diagfold"
PARENT = None
KIND = "segment"
SEGMENTS = ["term:diag", "pair:*", "layer:*", "layer2:*"]
RULES = ["rzz_as_cx_rz_cx", "exp_sum_commuting", "perm_conj_diagonal", "zz_on_parity_wire", "diag_cx_invariant",
         "cx_involutive", "kron_disjoint_comm", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target",
         "perm_eq_of_fun_eq"]

import itertools

import numpy as np

# vertices of the duplicated-flux register (src/h_circuits.py layout, the H3 diag's own grouping)
CORNERS = {3: [(0, 1), (3, 4), (14, 15), (17, 18)], 4: [(0, 1), (3, 4), (22, 23), (25, 26)]}
INTERIOR = {3: [((6, 7, 8), 9), ((10, 11, 12), 13)],
            4: [((6, 7, 8), 9), ((10, 11, 12), 13), ((14, 15, 16), 17), ((18, 19, 20), 21)]}
REF_THETA = 0.731                 # fixed reference angle for the gate-count search (never the case's angles)
FIT_TOL = 1e-10
W_TOL = 1e-13
_CACHE = {}

_ONE_Q = {"x", "h", "s", "sdg", "p", "rz", "ry", "rx", "unitary"}
_TWO_Q = {"cx", "cz", "cp", "rzz"}


def _key(ir):
    level, d2, n1, n2 = {}, 0, 0, 0
    for nm, qs, _ in ir:
        if nm in _TWO_Q:
            n2 += 1
            lv = max(level.get(qs[0], 0), level.get(qs[1], 0)) + 1
            level[qs[0]] = level[qs[1]] = lv
            d2 = max(d2, lv)
        elif nm in _ONE_Q:
            n1 += 1
    return (n2, d2, n1)


# ------------------------------------------------------------------ the diag generator as a phase polynomial
def _model(ctx):
    """Duplicate classes of the wires on the valid codes and the least-squares coefficients of the diag generator."""
    key = ("model", ctx.Lx)
    if key in _CACHE:
        return _CACHE[key]
    codes, hs = [], []
    for twoB in (0, 2):
        M = ctx.term_matrix("diag", twoB).tocoo()
        if np.any(M.row != M.col):
            raise ValueError("diag generator is not diagonal")
        d = np.zeros(M.shape[0])
        d[M.row] = M.data.real
        codes.append(np.asarray(ctx.valid_codes(twoB), np.int64))
        hs.append(d)
    V = np.concatenate(codes)
    h = np.concatenate(hs)
    n = int(ctx.n_data)
    X = ((V[:, None] >> np.arange(n)[None, :]) & 1).astype(float)
    cls = {}
    for i in range(n):
        cls[i] = [j for j in range(n) if np.array_equal(X[:, i], X[:, j])]
    rep = sorted({min(c) for c in cls.values()})
    cols, names = [np.ones(len(V))], [("const",)]
    for w in rep:
        cols.append(X[:, w])
        names.append(("z", w))
    for vi, (a, b) in enumerate(CORNERS[ctx.Lx]):
        cols.append((X[:, a] + X[:, b]) % 2)
        names.append(("corner", vi))
    for vi, (fl, iw) in enumerate(INTERIOR[ctx.Lx]):
        P = X[:, list(fl)].sum(1) % 2
        cols.append(P)
        names.append(("P", vi))
        cols.append(P * X[:, iw])
        names.append(("PI", vi))
    A = np.stack(cols, 1)
    c, *_ = np.linalg.lstsq(A, h, rcond=None)
    res = float(np.abs(A @ c - h).max())
    if res > FIT_TOL:
        raise ValueError(f"diag generator not represented by the vertex features (residual {res:.2e})")
    coef = {nm: float(v) for nm, v in zip(names, c)}
    out = {"cls": cls, "coef": coef, "V": V, "h": h}
    _CACHE[key] = out
    return out


def _options(ctx):
    """Per vertex: the list of implementation options (index 0 = the H3 diag's own layout)."""
    key = ("opts", ctx.Lx)
    if key in _CACHE:
        return _CACHE[key]
    cls = _model(ctx)["cls"]
    corner = []
    for a, b in CORNERS[ctx.Lx]:
        o = [("cxp", a, b)]
        for x in cls[a]:
            for y in cls[b]:
                o.append(("rzz", x, y))
                if ("cxp", x, y) not in o:
                    o.append(("cxp", x, y))
                o.append(("cxp", y, x))
        corner.append(o)
    inter = []
    for fl, iw in INTERIOR[ctx.Lx]:
        o = [("fold", fl[2], fl[0], fl[1], iw)]
        for ws in itertools.product(*[cls[f] for f in fl]):
            for t in range(3):
                others = [ws[k] for k in range(3) if k != t]
                for oo in (others, others[::-1]):
                    e = ("fold", ws[t], oo[0], oo[1], iw)
                    if e not in o:
                        o.append(e)
        inter.append(o)
    _CACHE[key] = (corner, inter)
    return corner, inter


def _blocks(ctx):
    return [("c", vi) for vi in range(len(CORNERS[ctx.Lx]))] + [("v", vi) for vi in range(len(INTERIOR[ctx.Lx]))]


def _diag_singles(ctx):
    """Single-wire phases that stay at the diag factor (the intertwiner phases travel with their interior block)."""
    coef = _model(ctx)["coef"]
    iws = {iw for _, iw in INTERIOR[ctx.Lx]}
    return [(nm[1], w) for nm, w in coef.items() if nm[0] == "z" and abs(w) >= W_TOL and nm[1] not in iws]


def _feature(ctx, blk, X):
    coef = _model(ctx)["coef"]
    kind, vi = blk
    if kind == "c":
        a, b = CORNERS[ctx.Lx][vi]
        return coef[("corner", vi)] * ((X[:, a] + X[:, b]) % 2)
    fl, iw = INTERIOR[ctx.Lx][vi]
    P = X[:, list(fl)].sum(1) % 2
    return coef[("P", vi)] * P + coef[("PI", vi)] * P * X[:, iw] + coef.get(("z", iw), 0.0) * X[:, iw]


def _commutes(ctx, blk, name):
    """Does the block's diagonal operator commute with the generator of term `name` on both sectors (exactly)?"""
    key = ("comm", ctx.Lx, blk, name)
    if key in _CACHE:
        return _CACHE[key]
    ok = True
    if name != "diag":
        for twoB in (0, 2):
            V = np.asarray(ctx.valid_codes(twoB), np.int64)
            X = ((V[:, None] >> np.arange(int(ctx.n_data))[None, :]) & 1).astype(float)
            f = _feature(ctx, blk, X)
            H = ctx.term_matrix(name, twoB).tocoo()
            nz = np.abs(H.data) > 1e-14
            if nz.any() and np.abs(f[H.row[nz]] - f[H.col[nz]]).max() > 1e-12:
                ok = False
                break
    _CACHE[key] = ok
    return ok


def _emit_block(ctx, theta, blk, opt):
    coef = _model(ctx)["coef"]
    kind, vi = blk
    if kind == "c":
        w = coef[("corner", vi)]
        if abs(w) < W_TOL:
            return []
        lam = -theta * w
        if opt[0] == "rzz":
            return [("rzz", [opt[1], opt[2]], lam), ("gphase", [], lam / 2)]      # e^{i lam (x^y)} = e^{i lam/2} rzz
        _, a, b = opt
        return [("cx", [a, b], None), ("p", [b], lam), ("cx", [a, b], None)]
    _, t, o1, o2, iw = opt
    wP, wA, wI = coef[("P", vi)], coef[("PI", vi)], coef.get(("z", iw), 0.0)
    out = [("p", [iw], -theta * wI)] if abs(wI) >= W_TOL else []
    mid = []
    if abs(wP) >= W_TOL:
        mid.append(("p", [t], -theta * wP))
    if abs(wA) >= W_TOL:
        mid.append(("cp", [t, iw], -theta * wA))
    if mid:
        out += [("cx", [o1, t], None), ("cx", [o2, t], None)] + mid + [("cx", [o2, t], None), ("cx", [o1, t], None)]
    return out


def _emit_singles(ctx, theta):
    coef = _model(ctx)["coef"]
    return [("p", [w], -theta * c) for w, c in _diag_singles(ctx)] + [("gphase", [], -theta * coef[("const",)])]


def _check(ctx, opts):
    """Classical phase simulation of all pieces of one diag occurrence (blocks + singles; all diagonal) on every valid
    code of both sectors at two fixed angles: must be exp(-i theta H_diag) up to one constant."""
    m = _model(ctx)
    V, h = m["V"], m["h"]
    for th in (REF_THETA, -1.37):
        ir = _emit_singles(ctx, th)
        for blk, o in zip(_blocks(ctx), opts):
            ir += _emit_block(ctx, th, blk, o)
        x = V.copy()
        ph = np.zeros(len(V))
        for nm, qs, p in ir:
            if nm == "gphase":
                ph += p
            elif nm == "cx":
                a, b = qs
                x = x ^ (((x >> a) & 1) << b)
            elif nm == "p":
                ph += p * ((x >> qs[0]) & 1)
            elif nm == "cp":
                ph += p * ((x >> qs[0]) & 1) * ((x >> qs[1]) & 1)
            elif nm == "rzz":
                par = ((x >> qs[0]) ^ (x >> qs[1])) & 1
                ph += np.where(par == 1, p / 2, -p / 2)
            else:
                raise ValueError(nm)
        if np.any(x != V):
            raise ValueError("diag synthesis does not restore the codes")
        d = np.angle(np.exp(1j * (ph + th * h)))
        if np.abs(np.angle(np.exp(1j * (d - d[0])))).max() > 1e-11:
            raise ValueError("diag synthesis is not exp(-i theta H_diag) on the valid codes")


# ------------------------------------------------------------------ segment
def _finish(ctx, ir):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(list(ir))
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g


_DIAG_GATES = {"p", "rz", "cp", "cz", "rzz", "gphase"}


def _support(blk, opt):
    if blk[0] == "c":
        return {opt[1], opt[2]}
    return {opt[1], opt[2], opt[3], opt[4]}


def _crosses(g, S):
    """Does gate g commute with every diagonal operator whose phase function depends only on the wires S?"""
    nm, qs = g[0], [int(q) for q in g[1]]
    if not (set(qs) & S) or nm in _DIAG_GATES:
        return True
    return nm == "cx" and qs[1] not in S          # a CX whose target the phase function does not read


def _offset(gates, S, mode):
    """Insertion index inside a term circuit: 'tail' = as early as the trailing gates allow, 'head' = as late as the
    leading gates allow (every crossed gate commutes with the block on the whole register)."""
    if mode == "tail":
        i = len(gates)
        while i > 0 and _crosses(gates[i - 1], S):
            i -= 1
        return i
    i = 0
    while i < len(gates) and _crosses(gates[i], S):
        i += 1
    return i


def _assemble(ctx, thetas, state, terms=None):
    """state: None (every diag as the H3 circuit) or {diag factor index: [((boundary, mode), option) per block]}.  A
    block at boundary b sits between factor b-1 and factor b: mode 'at' exactly there, 'tail' moved back into the
    trailing gates of factor b-1, 'head' moved forward into the leading gates of factor b, in both cases only across
    gates that commute with it on the whole register."""
    nf = len(ctx.factors)
    at, ins = {}, {}
    if state is not None:
        for j, lst in sorted(state.items()):
            for blk, ((b, mode), o) in zip(_blocks(ctx), lst):
                g = _emit_block(ctx, thetas[j], blk, o)
                if mode == "tail" and b - 1 >= 0 and ctx.factors[b - 1]["name"] != "diag":
                    ins.setdefault(b - 1, []).append(("tail", _support(blk, o), g))
                elif mode == "head" and b < nf and ctx.factors[b]["name"] != "diag":
                    ins.setdefault(b, []).append(("head", _support(blk, o), g))
                else:
                    at.setdefault(b, []).append(g)
    ir = []
    for b in range(nf + 1):
        for g in at.get(b, []):
            ir += g
        if b == nf:
            break
        f = ctx.factors[b]
        if f["name"] == "diag" and state is not None:
            ir += _emit_singles(ctx, thetas[b])
            continue
        tg = list(terms[b]) if terms is not None else ctx.term_ir(f["name"], thetas[b])
        if b not in ins:
            ir += tg
            continue
        cuts = {}
        for mode, S, g in ins[b]:
            cuts.setdefault(_offset(tg, S, mode), []).append(g)
        for i in range(len(tg) + 1):
            for g in cuts.get(i, []):
                ir += g
            if i < len(tg):
                ir.append(tg[i])
    return ir


def _ranges(ctx):
    """Allowed boundaries of every block of every diag factor: it may cross only terms whose generator commutes with
    the block on both sectors."""
    nf = len(ctx.factors)
    out = {}
    for j, f in enumerate(ctx.factors):
        if f["name"] != "diag":
            continue
        rs = []
        for blk in _blocks(ctx):
            lo = j
            while lo > 0 and _commutes(ctx, blk, ctx.factors[lo - 1]["name"]):
                lo -= 1
            hi = j + 1
            while hi < nf and _commutes(ctx, blk, ctx.factors[hi]["name"]):
                hi += 1
            rs.append(list(range(lo, hi + 1)))
        out[j] = rs
    return out


def _select(ctx):
    key = ("sel", ctx.Lx, ctx.segment)
    if key in _CACHE:
        return _CACHE[key]
    labels, thetas = {}, []
    for f in ctx.factors:                         # fixed reference angles, distinct per label (never the case's)
        lab = (f["layer"], f["kind"])
        if lab not in labels:
            labels[lab] = REF_THETA + 0.113 * len(labels)
        thetas.append(labels[lab])
    djs = [j for j, f in enumerate(ctx.factors) if f["name"] == "diag"]
    if not djs:
        _CACHE[key] = None
        return None
    corner, inter = _options(ctx)
    blks = _blocks(ctx)
    olists = [corner[vi] if k == "c" else inter[vi] for k, vi in blks]
    rng = _ranges(ctx)
    terms = [ctx.term_ir(f["name"], th) for f, th in zip(ctx.factors, thetas)]

    def cost(st):
        return _key(_finish(ctx, _assemble(ctx, thetas, st, terms)))
    base = cost(None)
    touch = {}                                     # tail/head modes only into terms that act on the vertex's wires
    for j in djs:
        touch[j] = []
        for k, blk in enumerate(blks):
            W = set()
            for o in olists[k]:
                W |= _support(blk, o)
            d = {}
            for b in rng[j][k]:
                if b >= 1 and ctx.factors[b - 1]["name"] != "diag":
                    d[(b, "tail")] = any(set(int(q) for q in g[1]) & W for g in terms[b - 1])
                if b < len(ctx.factors) and ctx.factors[b]["name"] != "diag":
                    d[(b, "head")] = any(set(int(q) for q in g[1]) & W for g in terms[b])
            touch[j].append(d)
    overall = None
    for ci in (1, 0):                              # start: rzz corners / H3 cx-p-cx corners; H3 folds; at the diag
        for side in (0,):
            cur = {j: [((j + side, "at"), olists[k][ci if blks[k][0] == "c" else 0]) for k in range(len(blks))]
                   for j in djs}
            best = cost(cur)
            for _ in range(4):
                improved = False
                for j in djs:
                    for k in range(len(blks)):
                        for b in rng[j][k]:                       # move the block
                            for mode in ("at", "tail", "head"):
                                if mode != "at" and not touch[j][k].get((b, mode)):
                                    continue
                                if (b, mode) == cur[j][k][0]:
                                    continue
                                trial = {jj: list(v) for jj, v in cur.items()}
                                trial[j][k] = ((b, mode), cur[j][k][1])
                                c = cost(trial)
                                if c < best:
                                    best, cur, improved = c, trial, True
                        for o in olists[k]:                       # re-implement it in place
                            if o == cur[j][k][1]:
                                continue
                            trial = {jj: list(v) for jj, v in cur.items()}
                            trial[j][k] = (cur[j][k][0], o)
                            c = cost(trial)
                            if c < best:
                                best, cur, improved = c, trial, True
                if not improved:
                    break
            if overall is None or best < overall[0]:
                overall = (best, cur)
    best, cur = overall
    for j in djs:
        _check(ctx, [o for _, o in cur[j]])
    sel = cur if best < base else None
    _CACHE[key] = sel
    return sel


def build(ctx):
    sel = _select(ctx)
    thetas = [f["theta"] for f in ctx.factors]
    return _finish(ctx, _assemble(ctx, thetas, sel))

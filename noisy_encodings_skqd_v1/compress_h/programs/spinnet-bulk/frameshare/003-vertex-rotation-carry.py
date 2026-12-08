"""F3 frameshare, third move: carry a hop's closing vertex rotation across the hops that do not touch the vertex.

SUMMARY: in every run of consecutive spin-network hops, the closing cone of hop a at vertex bit v (the gates at its end that act on v and on its flag ancilla and use the links of v's site only as controls; exact reordering, found by a per-wire commutation scan) is carried forward across the following hops that do not flip v (each checked to be block-diagonal in the links of v as a full unitary; flag ancillas reassigned by interval colouring so the carried flag wire is never touched) to the next hop b at v, where it meets b's opening cone; the pair is replaced by one block: the two relative-phase Toffolis on the flag wire telescoped by cancellation, one uniformly controlled Rz walk on v conditioned on (one link) AND (the new flag), fixed one-qubit frames on v, and p gates on the links for the link-only phases, solved from the 2x2 blocks of the pair and kept only when cheaper and when it reproduces the pair on every valid link configuration (2x3: v9 hop0->hop3, v10 hop2->hop4, hop run 281 -> 269; 2x4: v12 hop0->hop3, v13 hop2->hop4, v14 hop3->hop6, v15 hop5->hop7, 466 -> 442); all other gates are the continued H3 hop circuits.
WHY: a cone acts only on v and its flag wire and is diagonal in the link wires, and the hops in between never touch v or that wire and are block-diagonal in the links of v as full unitaries, so the cone commutes with them as an operator identity; at the meeting point the links hold valid configurations and the flag holds f_a(links) (the cone maps that flag value to 0 unitarily on every valid configuration), and the new block equals the two cones there up to one constant phase (checked block by block at build time), so the run equals the product of the H3 hop circuits on the valid states.
DISCOVERY: the closing rotation of hop0 at v9 and the opening rotation of hop3 at v9 (2x3; same pattern at 2x3 v10 and 2x4 v12, v13, v14, v15) multiply to Rz(-pi/2) on v times p(-pi/2) on one link times the two rccx phases i^(f_b) (-i)^(f_a) on every link configuration except the 3-AND, where one extra Ry(-4pi/3) remains: the two 7-gate cones become 4 CX (telescoped flag transition f_a -> f_b on a shared outer control) + one 4-CX walk on (link, flag).
DISCOVERY: every spin-network hop circuit is block-diagonal, as a full unitary on all inputs, in every wire it does not flip (all links and vertex bits other than its own link and two vertex bits, and its flag ancilla), so vertex-local frame pieces commute through whole hops exactly, not only on the valid states.
"""
FAMILY = "frameshare"
PARENT = None
KIND = "segment"
SEGMENTS = ["group:hops"]
RULES = ["kron_disjoint_comm", "commute_proj_of_block", "comm_on_invariant", "compose_exact_on_invariant",
         "relphase_cancel", "exact_on_span"]

import numpy as np

REF_THETA = 0.37          # fixed reference angle: every structural decision is taken on term_ir(name, REF_THETA)
REF_THETA2 = 1.37         # second reference angle, to tell constant gates from angle-dependent ones
TOL = 1e-10
DIAG1 = ("p", "rz", "s", "sdg", "z", "gphase")


# ------------------------------------------------------------------------------------------------ gate algebra
def _m1(n, p):
    if n == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if n == "h":
        return np.array([[1, 1], [1, -1]], complex) / np.sqrt(2.0)
    if n == "s":
        return np.diag([1, 1j])
    if n == "sdg":
        return np.diag([1, -1j])
    if n == "p":
        return np.diag([1, np.exp(1j * p)])
    if n == "rz":
        return np.diag([np.exp(-0.5j * p), np.exp(0.5j * p)])
    if n == "ry":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -s], [s, c]], complex)
    if n == "rx":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -1j * s], [-1j * s, c]], complex)
    if n == "unitary":
        return np.asarray(p, complex)
    raise ValueError(f"gate {n}")


def _apply(psi, g, pos):
    """psi: array of shape (2,)*nq + (m,), axis k = local wire k."""
    n, qs, p = g
    if n == "gphase":
        return psi * np.exp(1j * p)
    if len(qs) == 1:
        q = pos[qs[0]]
        out = np.tensordot(_m1(n, p), psi, axes=([1], [q]))
        return np.moveaxis(out, 0, q)
    a, b = pos[qs[0]], pos[qs[1]]
    psi = psi.copy()
    if n == "cx":
        sl = [slice(None)] * psi.ndim
        sl[a] = 1
        sub = psi[tuple(sl)]
        psi[tuple(sl)] = np.flip(sub, axis=b if b < a else b - 1)
        return psi
    for va in (0, 1):
        for vb in (0, 1):
            sl = [slice(None)] * psi.ndim
            sl[a], sl[b] = va, vb
            if n == "cz":
                ph = -1.0 if va & vb else 1.0
            elif n == "cp":
                ph = np.exp(1j * p) if va & vb else 1.0
            elif n == "rzz":
                ph = np.exp(-0.5j * p * (1 if va == vb else -1))
            else:
                raise ValueError(f"gate {n}")
            psi[tuple(sl)] *= ph
    return psi


def _unitary(ir, wires):
    """Full unitary of ir on `wires` (index bit k = wires[k]); out[row, col]."""
    n = len(wires)
    pos = {w: i for i, w in enumerate(wires)}
    psi = np.zeros((2,) * n + (2 ** n,), complex)
    for i in range(2 ** n):
        psi[tuple((i >> k) & 1 for k in range(n)) + (i,)] = 1
    for g in ir:
        psi = _apply(psi, g, pos)
    out = np.zeros((2 ** n, 2 ** n), complex)
    for i in range(2 ** n):
        out[i, :] = psi[tuple((i >> k) & 1 for k in range(n))]
    return out


def _usage(g):
    n, qs, _ = g
    if n == "cx":
        return {qs[0]: "d", qs[1]: "x"}
    if n in ("cz", "cp", "rzz"):
        return {q: "d" for q in qs}
    if n in DIAG1:
        return {qs[0]: "d"}
    if n in ("x", "rx"):
        return {qs[0]: "x"}
    return {qs[0]: "f"}


def _head_cone(ir, Wt, Wc, frozen):
    """Indices of the maximal head cone: gates on Wt u Wc that use Wc only diagonally, are constant (not in `frozen`)
    and commute (per shared wire, both Z-diagonal or both X-diagonal) with every earlier gate left outside."""
    outside, cone = {}, []
    for i, g in enumerate(ir):
        u = _usage(g)
        ok = i not in frozen and all(w in Wt or (w in Wc and us == "d") for w, us in u.items())
        if ok:
            for w, us in u.items():
                for o in outside.get(w, ()):
                    if not (o == us and us in ("d", "x")):
                        ok = False
        if ok:
            cone.append(i)
        else:
            for w, us in u.items():
                outside.setdefault(w, set()).add(us)
    return cone


def _tail_cone(ir, Wt, Wc, frozen):
    m = len(ir)
    r = _head_cone(ir[::-1], Wt, Wc, {m - 1 - i for i in frozen})
    return sorted(m - 1 - i for i in r)


def _n2(ir):
    return sum(1 for g in ir if len(g[1]) == 2)


def _wrap(x):
    return float((x + np.pi) % (2 * np.pi) - np.pi)


def _zyz(W):
    """W = e^{i a} Rz(phi) Ry(theta) Rz(lam); returns time-ordered gates on a placeholder wire -1."""
    d = np.linalg.det(W)
    V = W / np.sqrt(d)
    theta = 2 * np.arctan2(abs(V[1, 0]), abs(V[0, 0]))
    s = np.angle(V[1, 1]) if abs(V[1, 1]) > 1e-12 else 0.0
    t = np.angle(V[1, 0]) if abs(V[1, 0]) > 1e-12 else 0.0
    if abs(V[1, 1]) > 1e-12 and abs(V[1, 0]) > 1e-12:
        phi, lam = s + t, s - t
    elif abs(V[1, 0]) <= 1e-12:
        phi, lam = 2 * s, 0.0
    else:
        phi, lam = 2 * t, 0.0
    return [("rz", [-1], float(lam)), ("ry", [-1], float(theta)), ("rz", [-1], float(phi))]


def _cancel(ir):
    """Peephole on a short list: drop h.h, cx.cx on one pair and merge p.p on one wire when adjacent on their wires."""
    out = list(ir)
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            g = out[i]
            j = next((k for k in range(i + 1, len(out)) if set(out[k][1]) & set(g[1])), None)
            if j is None:
                continue
            h = out[j]
            if g[0] == h[0] == "h" and g[1] == h[1]:
                out = out[:i] + out[i + 1:j] + out[j + 1:]
                changed = True
                break
            if g[0] == h[0] == "cx" and g[1] == h[1]:
                out = out[:i] + out[i + 1:j] + out[j + 1:]
                changed = True
                break
            if g[0] == h[0] == "p" and g[1] == h[1]:
                a = _wrap(float(g[2]) + float(h[2]))
                rest = [] if abs(a) < 1e-12 else [("p", list(g[1]), a)]
                out = out[:i] + rest + out[i + 1:j] + out[j + 1:]
                changed = True
                break
    return out


# ------------------------------------------------------------------------------------------------ merge synthesis
def _idx(vb, ab, l):
    return vb | (ab << 1) | sum(bit << (2 + k) for k, bit in enumerate(l))


def _blk(Um, l, ain, aout):
    return Um[np.ix_([_idx(0, aout, l), _idx(1, aout, l)], [_idx(0, ain, l), _idx(1, ain, l)])]


def _is_unitary(B):
    return np.allclose(B.conj().T @ B, np.eye(2), atol=1e-9)


def _synth(T, Hc, v, A, ctrl, vls):
    """One block for H_b . T_a on span{|l, v, A = f_a(l)>: l in vls}; returns (gates, info) or None."""
    wires = [v, A] + list(ctrl)
    UT, UH = _unitary(T, wires), _unitary(Hc, wires)
    fa, fb, M = {}, {}, {}
    for l in vls:
        fa[l] = next((ai for ai in (0, 1) if _is_unitary(_blk(UT, l, ai, 0))), None)
        fb[l] = next((ao for ao in (0, 1) if _is_unitary(_blk(UH, l, 0, ao))), None)
        if fa[l] is None or fb[l] is None:
            return None
        M[l] = _blk(UH, l, 0, fb[l]) @ _blk(UT, l, fa[l], 0)
    tr = [g for g in T if (len(g[1]) == 1 and g[1][0] == A) or (g[0] == "cx" and g[1][1] == A)]
    tr += [g for g in Hc if (len(g[1]) == 1 and g[1][0] == A) or (g[0] == "cx" and g[1][1] == A)]
    tr = _cancel(tr)
    UF = _unitary(tr, wires)
    K = {}
    for l in vls:
        B = _blk(UF, l, fa[l], fb[l])
        if not np.allclose(B, B[0, 0] * np.eye(2), atol=1e-9) or abs(abs(B[0, 0]) - 1) > 1e-9:
            return None
        K[l] = M[l] / B[0, 0]
    nk = len(ctrl)
    zero = tuple([0] * nk)
    units = [tuple(1 if j == k else 0 for j in range(nk)) for k in range(nk)]
    best = None
    for c in [None] + list(ctrl):
        cond = {l: (fb[l] == 1) and (c is None or l[ctrl.index(c)] == 1) for l in vls}
        R = [l for l in vls if cond[l]]
        N = [l for l in vls if not cond[l]]
        if not N:
            continue
        Kr = K[N[0]]
        ok = True
        for l in N:
            r = Kr.conj().T @ K[l]
            if not np.allclose(r, r[0, 0] * np.eye(2), atol=1e-9):
                ok = False
                break
        if not ok:
            continue
        if R:
            G = Kr.conj().T @ K[R[0]]
            G = G / np.sqrt(np.linalg.det(G))
            for l in R:
                r = Kr.conj().T @ K[l] @ G.conj().T
                if not np.allclose(r, r[0, 0] * np.eye(2), atol=1e-9):
                    ok = False
                    break
            if not ok:
                continue
            w, V = np.linalg.eig(G)
            V = V / np.linalg.norm(V, axis=0)
            q, _ = np.linalg.qr(V)          # eigenvectors of a normal matrix: orthonormalise
            V = q
            D = V.conj().T @ G @ V
            if not np.allclose(D, np.diag(np.diag(D)), atol=1e-9):
                continue
            beta0 = float(-2 * np.angle(D[0, 0]))
            betas = [beta0, beta0 + 2 * np.pi]
        else:
            V, betas = np.eye(2, dtype=complex), [0.0]
        for beta in betas:
            Rz = np.diag([np.exp(-0.5j * beta), np.exp(0.5j * beta)])
            psi = {}
            for l in vls:
                Wl = Kr @ V @ (Rz if cond[l] else np.eye(2)) @ V.conj().T
                r = Wl.conj().T @ K[l]
                if not np.allclose(r, r[0, 0] * np.eye(2), atol=1e-9):
                    psi = None
                    break
                psi[l] = float(np.angle(r[0, 0]))
            if psi is None or zero not in psi or any(u not in psi for u in units):
                continue
            coef = [_wrap(psi[u] - psi[zero]) for u in units]
            quad = {}
            fit = True
            for l in vls:
                pred = psi[zero] + sum(coef[k] * l[k] for k in range(nk))
                res = _wrap(psi[l] - pred)
                if abs(res) > 1e-9:
                    fit = False
            if not fit:
                for j in range(nk):
                    for k in range(j + 1, nk):
                        e = tuple(1 if t in (j, k) else 0 for t in range(nk))
                        if e not in psi:
                            continue
                        quad[(j, k)] = _wrap(psi[e] - psi[zero] - coef[j] - coef[k])
                fit = True
                for l in vls:
                    pred = psi[zero] + sum(coef[k] * l[k] for k in range(nk))
                    pred += sum(a * l[j] * l[k] for (j, k), a in quad.items())
                    if abs(_wrap(psi[l] - pred)) > 1e-9:
                        fit = False
                if not fit:
                    continue
            nquad = sum(1 for a in quad.values() if abs(a) > 1e-12)
            cost = _n2(tr) + (0 if not R else (2 if c is None else 4)) + nquad
            if best is None or cost < best[0]:
                best = (cost, c, R, Kr, V, beta, coef, quad)
    if best is None:
        return None
    cost, c, R, Kr, V, beta, coef, quad = best
    g = list(tr)
    U0 = V.conj().T
    U4 = Kr @ V
    for nm, _, p in _zyz(U0):
        g.append((nm, [v], p))
    if R:
        if c is None:
            g += [("rz", [v], beta / 2), ("cx", [A, v], None), ("rz", [v], -beta / 2), ("cx", [A, v], None)]
        else:
            q = beta / 4
            g += [("rz", [v], q), ("cx", [c, v], None), ("rz", [v], -q), ("cx", [A, v], None),
                  ("rz", [v], q), ("cx", [c, v], None), ("rz", [v], -q), ("cx", [A, v], None)]
    for nm, _, p in _zyz(U4):
        g.append((nm, [v], p))
    for k, a in enumerate(coef):
        if abs(a) > 1e-12:
            g.append(("p", [ctrl[k]], a))
    for (j, k), a in quad.items():
        if abs(a) > 1e-12:
            g.append(("cp", [ctrl[j], ctrl[k]], a))
    g = [(nm, qs, (None if p is None else float(p))) for nm, qs, p in g]
    # build-time check: the block equals H_b . T_a on every valid link configuration, one common phase
    UG = _unitary(g, wires)
    ref, new = [], []
    for l in vls:
        ref.append(_blk(UH, l, 0, fb[l]) @ _blk(UT, l, fa[l], 0))
        new.append(_blk(UG, l, fa[l], fb[l]))
    ref, new = np.concatenate(ref, 1), np.concatenate(new, 1)
    ov = np.vdot(new.ravel(), ref.ravel())
    if abs(ov) < 1e-12:
        return None
    if np.abs(ref - (ov / abs(ov)) * new).max() > TOL:
        return None
    return g, {"cost": _n2(g)}


# ------------------------------------------------------------------------------------------------ structure
_CACHE = {}


def _structure(ctx, names):
    key = (ctx.Lx, tuple(names))
    if key in _CACHE:
        return _CACHE[key]
    nd = int(ctx.n_data)
    valid = np.unique(np.concatenate([np.asarray(ctx.valid_codes(t), np.int64) for t in (0, 2)]))
    hops = sorted({nm for nm in names if nm.startswith("hop")})
    flips = {}
    for h in hops:
        f = 0
        for t in (0, 2):
            cs = np.asarray(ctx.valid_codes(t), np.int64)
            M = ctx.term_matrix(h, t).tocoo()
            for i, j, x in zip(M.row, M.col, M.data):
                if i != j and abs(x) > 1e-13:
                    f |= int(cs[i]) ^ int(cs[j])
        flips[h] = {q for q in range(nd) if (f >> q) & 1}
    cnt = {}
    for h in hops:
        for q in flips[h]:
            cnt[q] = cnt.get(q, 0) + 1
    verts = sorted(q for q, k in cnt.items() if k > 1)
    links = {v: sorted({q for h in hops if v in flips[h] for q in flips[h] if q not in verts}) for v in verts}
    ref = {h: [(n, list(q), p) for n, q, p in ctx.term_ir(h, REF_THETA)] for h in hops}
    ref2 = {h: [(n, list(q), p) for n, q, p in ctx.term_ir(h, REF_THETA2)] for h in hops}
    frozen = {}
    for h in hops:
        fz = set()
        for i, (g1, g2) in enumerate(zip(ref[h], ref2[h])):
            if g1[2] is not None and not isinstance(g1[2], (list, np.ndarray)):
                if abs(float(g1[2]) - float(g2[2])) > 1e-12:
                    fz.add(i)
        frozen[h] = fz
    rng = np.random.default_rng(12345)
    zdiag = {}
    for h in hops:
        ws = sorted({q for g in ref[h] for q in g[1]})
        pos = {w: i for i, w in enumerate(ws)}
        n = len(ws)
        psi = rng.normal(size=(2,) * n + (2,)) + 1j * rng.normal(size=(2,) * n + (2,))
        out = psi
        for g in ref[h]:
            out = _apply(out, g, pos)
        dz = set()
        for w in ws:
            sgn = np.ones((2,) * n + (1,))
            sl = [slice(None)] * (n + 1)
            sl[pos[w]] = 1
            sgn[tuple(sl)] = -1
            o2 = sgn * psi
            for g in ref[h]:
                o2 = _apply(o2, g, pos)
            if np.abs(o2 - sgn * out).max() < 1e-9:
                dz.add(w)
        zdiag[h] = (set(ws), dz)
    vl = {v: sorted({tuple((int(c) >> w) & 1 for w in links[v]) for c in valid}) for v in verts}
    st = {"nd": nd, "flips": flips, "verts": verts, "links": links, "ref": ref, "frozen": frozen, "zdiag": zdiag,
          "vl": vl}
    _CACHE[key] = st
    return st


def _plan(ctx, names):
    """Merges (a_pos, b_pos, v, anc_a, anc_b, T_idx, H_idx, block) for a factor list; decided at the reference angle."""
    key = ("plan", ctx.Lx, tuple(names))
    if key in _CACHE:
        return _CACHE[key]
    st = _structure(ctx, names)
    nd, ref = st["nd"], st["ref"]
    cands = []
    for v in st["verts"]:
        Wc = set(st["links"][v])
        pos_v = [i for i, nm in enumerate(names) if nm.startswith("hop") and v in st["flips"][nm]]
        for ia, ib in zip(pos_v, pos_v[1:]):
            if any(not names[k].startswith("hop") for k in range(ia + 1, ib)):
                continue
            between_ok = True
            for k in range(ia + 1, ib):
                ws, dz = st["zdiag"][names[k]]
                if v in ws or any(w in ws and w not in dz for w in Wc):
                    between_ok = False
            if not between_ok:
                continue
            a, b = names[ia], names[ib]
            ancs_a = sorted({q for g in ref[a] for q in g[1] if q >= nd})
            ancs_b = sorted({q for g in ref[b] for q in g[1] if q >= nd})
            found = None
            for A in ancs_a:
                for B in ancs_b:
                    T_idx = _tail_cone(ref[a], {v, A}, Wc, st["frozen"][a])
                    H_idx = _head_cone(ref[b], {v, B}, Wc, st["frozen"][b])
                    if not T_idx or not H_idx:
                        continue
                    T = [ref[a][i] for i in T_idx]
                    Hc = [tuple((g[0], [A if q == B else q for q in g[1]], g[2])) for g in (ref[b][i] for i in H_idx)]
                    if any(q == A for g in (ref[b][i] for i in H_idx) for q in g[1]) and A != B:
                        continue
                    old = _n2(T) + _n2(Hc)
                    res = _synth(T, Hc, v, A, st["links"][v], st["vl"][v])
                    if res is None or res[1]["cost"] >= old:
                        continue
                    gain = old - res[1]["cost"]
                    if found is None or gain > found[0]:
                        found = (gain, A, B, T_idx, H_idx, res[0])
            if found is not None:
                cands.append((found[0], ia, ib, v, found[1], found[2], found[3], found[4], found[5]))
    cands.sort(key=lambda x: (-x[0], x[1], x[2]))
    used_tail, used_head, merges = set(), set(), []
    for c in cands:
        _, ia, ib, v, A, B, T_idx, H_idx, blk = c
        if ia in used_tail or ib in used_head:
            continue
        # cones of one hop must be disjoint (head cone of an earlier merge vs tail cone of a later one)
        clash = False
        for m in merges:
            if m[1] == ia and set(m[6]) & set(T_idx):
                clash = True
            if m[0] == ib and set(m[5]) & set(H_idx):
                clash = True
        if clash:
            continue
        used_tail.add(ia)
        used_head.add(ib)
        merges.append((ia, ib, v, A, B, T_idx, H_idx, blk))
    _CACHE[key] = merges
    return merges


def _assign_ancillas(ctx, names, merges, nd):
    """Physical ancilla wire for every (factor position, local anc wire); chains (merges) share one wire."""
    st_anc = {}
    for i, nm in enumerate(names):
        st_anc[i] = sorted({q for g in ctx.term_ir(nm, REF_THETA) for q in g[1] if q >= nd})
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            x = parent[x]
        return x

    for i, ancs in st_anc.items():
        for q in ancs:
            find((i, q))
    for ia, ib, v, A, B, *_ in merges:
        parent[find((ib, B))] = find((ia, A))
    groups = {}
    for x in list(parent):
        groups.setdefault(find(x), []).append(x)
    ivals = sorted(((min(p for p, _ in mem), max(p for p, _ in mem)), r) for r, mem in groups.items())
    wires = list(range(nd, int(ctx.n_wires)))
    busy = []                     # (end position, wire)
    colour = {}
    for (lo, hi), r in ivals:
        free = [w for w in wires if all(not (e >= lo and w == ww) for e, ww in busy)]
        if not free:
            raise RuntimeError("frameshare 003: out of ancilla wires")
        w = free[0]
        busy.append((hi, w))
        colour[r] = w
    return {x: colour[find(x)] for x in parent}


def build(ctx):
    names = [f["name"] for f in ctx.factors]
    nd = int(ctx.n_data)
    merges = _plan(ctx, names)
    amap = _assign_ancillas(ctx, names, merges, nd)
    drop = {i: set() for i in range(len(names))}
    pre = {i: [] for i in range(len(names))}
    for ia, ib, v, A, B, T_idx, H_idx, blk in merges:
        drop[ia] |= set(T_idx)
        drop[ib] |= set(H_idx)
        w = amap[(ia, A)]
        pre[ib] += [(nm, [w if q == A else q for q in qs], p) for nm, qs, p in blk]
    ir = []
    for i, f in enumerate(ctx.factors):
        g = [(n, list(q), p) for n, q, p in ctx.term_ir(f["name"], f["theta"])]
        ir += pre[i]
        for j, (n, qs, p) in enumerate(g):
            if j in drop[i]:
                continue
            ir.append((n, [amap.get((i, q), q) if q >= nd else q for q in qs], p))
    return ir

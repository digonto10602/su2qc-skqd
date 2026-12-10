"""F3 frameshare, fourth move: the 003 vertex-rotation carry, exact one-qubit diagonal merging, cx.p.cx -> rzz fusion, and a commutation-aware re-ordering that shortens the two-qubit depth; extended from the hop run to the HD layer and the two-layer HD segment.

SUMMARY: every hop run of the segment is built exactly as frameshare 003 builds it (continued H3 hop circuits; each hop's closing vertex cone carried across the hops that do not touch the vertex and fused with the next hop's opening cone there; merges never cross the diag), the diag is the continued H3 term; then, in lock-step on the list at the case angles and at two fixed reference angle sets of the same skeleton, (i) consecutive one-qubit Z-diagonal gates on one wire (p, rz, s, sdg, z with nothing else on that wire in between) become one p, dropped when its angle is 0 mod 2 pi at all three sets, (ii) cx(a,b) . p(phi)_b . cx(a,b) with nothing else on b and only Z-diagonal gates on a in between becomes rzz(phi) at the second cx (the diag: 20 -> 14 at 2x3, 32 -> 24 at 2x4), and (iii) the list is re-ordered by list scheduling on its commutation DAG (two gates keep their order iff they share a wire on which their actions are not both Z-diagonal or both X-diagonal), two-qubit gates chosen by ASAP level and longest remaining two-qubit chain, one-qubit gates re-inserted at their original list time as far as the DAG allows, the order of least two-qubit depth kept (2x3 hop run (269, 181, 465) -> (269, 167, 439), HD layer 294 -> 283, two-layer HD 588 -> 566; 2x4 hop run (442, 292, 757) -> (442, 258, 708), HD layer 489 -> 466, two-layer HD 978 -> 932).
WHY: the 003 list equals the product of the H3 terms on the valid states (003's argument, with the diag appended unchanged), and each later step is an operator identity on all inputs up to a global phase: adjacent Z-diagonal one-qubit gates multiply to one phase gate, cx.p(phi).cx = e^{i phi (a xor b)} = e^{i phi/2} rzz(phi) commutes with the Z-diagonal gates on a it crosses, and swapping two gates whose actions on every shared wire are diagonal in the same (Z or X) basis leaves the product unchanged.
DISCOVERY: the continued H3 hop circuits plus the 003 carried blocks hold 14 (2x3) and 34 (2x4) levels of removable two-qubit depth in a hop run (two-layer HD: 2x3 392 -> 345, 2x4 618 -> 506 together with the diag fusion) that pure commutation re-ordering of CX gates sharing a control or a target removes, with no gate changed; the 2x3 X1 simulation support stays within 1.07x of 003 at the median prune alignment (max over 8 alignments 1.25x).
DISCOVERY: the hop circuits contain no cx.p.cx run on one pair after 003 (the fusion only acts on the diag), so the HD-layer two-qubit counts here are the 003 hop run plus the fused diag, 1-2 above the round-3 assembled units, whose seams the finish pass shortens further.
"""
FAMILY = "frameshare"
PARENT = None
KIND = "segment"
SEGMENTS = ["group:hops", "layer:HD", "layer2:HD"]
RULES = ["kron_disjoint_comm", "commute_proj_of_block", "comm_on_invariant", "compose_exact_on_invariant",
         "relphase_cancel", "exact_on_span", "cx_comm_cx", "diag_comm_xt", "xt_comm_zd", "rzz_as_cx_rz_cx",
         "RZZ_comm"]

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


# ------------------------------------------------------------------------------------------------ 004: assembly
def _assemble(ctx, names, merges, amap, thetas, nd):
    drop = {i: set() for i in range(len(names))}
    pre = {i: [] for i in range(len(names))}
    for ia, ib, v, A, B, T_idx, H_idx, blk in merges:
        drop[ia] |= set(T_idx)
        drop[ib] |= set(H_idx)
        w = amap[(ia, A)]
        pre[ib] += [(nm, [w if q == A else q for q in qs], p) for nm, qs, p in blk]
    ir = []
    for i, nm0 in enumerate(names):
        g = [(n, list(q), p) for n, q, p in ctx.term_ir(nm0, thetas[i])]
        ir += pre[i]
        for j, (n, qs, p) in enumerate(g):
            if j in drop[i]:
                continue
            ir.append((n, [amap.get((i, q), q) if q >= nd else q for q in qs], p))
    return ir


_ZD = {"p": None, "rz": None, "s": np.pi / 2, "sdg": -np.pi / 2, "z": np.pi}
_GAP = 0


def _zangle(g):
    c = _ZD[g[0]]
    return float(g[2]) if c is None else float(c)


def _merge1q(lists):
    """One sweep over lock-step gate lists of identical skeleton; returns (new lists, changed)."""
    m = len(lists[0])
    out = [list(L) for L in lists]
    alive = [True] * m
    merged = set()
    stack = {}
    changed = False
    for j in range(m):
        n, qs, _ = lists[0][j]
        if len(qs) == 0:
            continue
        if len(qs) == 1:
            w = qs[0]
            st = stack.setdefault(w, [])
            if st:
                i = st[-1]
                ni = out[0][i][0]
                if n in _ZD and ni in _ZD:
                    for L in out:
                        L[i] = ("p", [w], _wrap(_zangle(L[i]) + _zangle(L[j])))
                    alive[j] = False
                    merged.add(i)
                    changed = True
                    continue
                if _GAP > 0 and n == ni and n in ("h", "x") and j - i <= _GAP:
                    alive[i] = alive[j] = False
                    st.pop()
                    changed = True
                    continue
            st.append(j)
        else:
            for w in qs:
                stack.setdefault(w, []).append(j)
    for i in merged:
        if alive[i] and all(abs(_wrap(float(L[i][2]))) < 1e-12 for L in out):
            alive[i] = False
    res = [[(n, list(q), p) for k, (n, q, p) in enumerate(L) if alive[k]] for L in out]
    return res, changed


def _fuse_rzz(lists):
    """cx(a,b) . p(phi)_b . cx(a,b), with nothing else on b and only Z-diagonal gates on a in between, is
    exp(i phi (a xor b)) = e^{i phi/2} rzz(phi): one rzz at the place of the second cx (global phase dropped)."""
    L0 = lists[0]
    m = len(L0)
    seq = {}
    for j, (n, qs, _) in enumerate(L0):
        for w in qs:
            seq.setdefault(w, []).append(j)
    nxt = {}
    for w, js in seq.items():
        for x, y in zip(js, js[1:]):
            nxt[(w, x)] = y
    alive = [True] * m
    repl = {}
    for j, (n, qs, _) in enumerate(L0):
        if n != "cx" or not alive[j] or j in repl:      # a cx already used as the closing cx of a fusion
            continue
        a, b = qs
        k = nxt.get((b, j))
        if k is None or not alive[k] or L0[k][0] != "p":
            continue
        mm = nxt.get((b, k))
        if mm is None or not alive[mm] or L0[mm][0] != "cx" or L0[mm][1] != [a, b]:
            continue
        x, ok = nxt.get((a, j)), True
        while x is not None and x != mm:
            u = _use(L0[x]).get(a)
            if u != "d" or not alive[x]:
                ok = False
                break
            x = nxt.get((a, x))
        if not ok or x != mm:
            continue
        alive[j] = alive[k] = False
        repl[mm] = k
    if not repl:
        return lists, False
    res = []
    for L in lists:
        o = []
        for i, g in enumerate(L):
            if i in repl:
                o.append(("rzz", [g[1][0], g[1][1]], float(L[repl[i]][2])))
            elif alive[i]:
                o.append((g[0], list(g[1]), g[2]))
        res.append(o)
    return res, True


def _use(g):
    n, qs, _ = g
    if not qs:
        return {}
    if n == "cx":
        return {qs[0]: "d", qs[1]: "x"}
    if n in ("cz", "cp", "rzz"):
        return {q: "d" for q in qs}
    if n in ("p", "rz", "s", "sdg", "z"):
        return {qs[0]: "d"}
    if n in ("x", "rx"):
        return {qs[0]: "x"}
    return {q: "f" for q in qs}


def _dag(ir):
    preds = [set() for _ in ir]
    groups = {}
    for j, g in enumerate(ir):
        for w, u in _use(g).items():
            st = groups.get(w)
            if st is None:
                groups[w] = (u, [j], [])
                continue
            cls, mem, prev = st
            if u == cls and u in ("d", "x"):
                preds[j].update(prev)
                mem.append(j)
            else:
                preds[j].update(mem)
                groups[w] = (u, [j], mem)
    return preds


def _depth(ir):
    lv, d = {}, 0
    for n, qs, _ in ir:
        if len(qs) == 2:
            x = max(lv.get(qs[0], 0), lv.get(qs[1], 0)) + 1
            lv[qs[0]] = lv[qs[1]] = x
            d = max(d, x)
    return d


def _schedule(ir, mode, eager=False):
    """Order (list of indices) of a linear extension of the commutation DAG; structure-only decisions."""
    n = len(ir)
    preds = _dag(ir)
    succ = [[] for _ in ir]
    for j, ps in enumerate(preds):
        for i in ps:
            succ[i].append(j)
    is2 = [len(g[1]) == 2 for g in ir]
    bl = [0] * n
    for j in range(n - 1, -1, -1):
        bl[j] = (1 if is2[j] else 0) + max((bl[k] for k in succ[j]), default=0)
    indeg = [len(p) for p in preds]
    r1 = [j for j in range(n) if indeg[j] == 0 and not is2[j]]
    r2 = [j for j in range(n) if indeg[j] == 0 and is2[j]]
    lv, order = {}, []

    def emit(j):
        order.append(j)
        if is2[j]:
            qs = ir[j][1]
            x = max(lv.get(qs[0], 0), lv.get(qs[1], 0)) + 1
            lv[qs[0]] = lv[qs[1]] = x
        for k in succ[j]:
            indeg[k] -= 1
            if indeg[k] == 0:
                (r2 if is2[k] else r1).append(k)

    while r1 or r2:
        if not r2 or (eager and r1):
            j = min(r1)
            r1.remove(j)
            emit(j)
            continue
        best = None
        for j in r2:
            qs = ir[j][1]
            r = max(lv.get(qs[0], 0), lv.get(qs[1], 0)) + 1
            if mode == 0:
                k = (-bl[j], r, j)
            elif mode == 1:
                k = (r, -bl[j], j)
            elif mode == 2:
                k = (r - bl[j], r, j)
            else:
                k = (j,)
            if best is None or k < best[0]:
                best = (k, j)
        js = best[1]
        while True:
            cand = [j for j in r1 if j < js or eager]
            if not cand:
                break
            j = min(cand)
            r1.remove(j)
            emit(j)
        r2.remove(js)
        emit(js)
    if len(order) != n:
        raise RuntimeError("frameshare 004: schedule incomplete")
    return order


def _relax(ir, order):
    """Keep the two-qubit order of `order`; re-insert every one-qubit gate as close to its original list time as the
    commutation DAG allows (stable topological sort keyed by original index, two-qubit gates chained in `order`)."""
    import heapq
    n = len(ir)
    preds = [set(p) for p in _dag(ir)]
    is2 = [len(g[1]) == 2 for g in ir]
    two = [j for j in order if is2[j]]
    key, run = {}, -1
    for a, b in zip(two, two[1:]):
        preds[b].add(a)
    for j in two:
        run = max(run, j)
        key[j] = run
    for j in range(n):
        if not is2[j]:
            key[j] = j
    succ = [[] for _ in ir]
    for j, ps in enumerate(preds):
        for i in ps:
            succ[i].append(j)
    indeg = [len(p) for p in preds]
    hp = [(key[j], j) for j in range(n) if indeg[j] == 0]
    heapq.heapify(hp)
    out = []
    while hp:
        _, j = heapq.heappop(hp)
        out.append(j)
        for k in succ[j]:
            indeg[k] -= 1
            if indeg[k] == 0:
                heapq.heappush(hp, (key[k], k))
    if len(out) != n:
        raise RuntimeError("frameshare 004: relax incomplete")
    return out


def build(ctx):
    names = [f["name"] for f in ctx.factors]
    nd = int(ctx.n_data)
    merges = _plan(ctx, names)
    amap = _assign_ancillas(ctx, names, merges, nd)
    th = [float(f["theta"]) for f in ctx.factors]
    refa = [REF_THETA + 0.29 * k for k in range(len(names))]
    refb = [REF_THETA2 - 0.41 * k for k in range(len(names))]
    lists = [_assemble(ctx, names, merges, amap, t, nd) for t in (th, refa, refb)]
    skel = [[(g[0], tuple(g[1])) for g in L] for L in lists]
    if skel[0] != skel[1] or skel[0] != skel[2]:
        return lists[0]                      # no common skeleton: leave the 003 list unchanged
    for _ in range(8):
        lists, ch = _merge1q(lists)
        lists, ch2 = _fuse_rzz(lists)
        if not (ch or ch2):
            break
    ir = lists[0]
    best = (_depth(ir), 9, list(range(len(ir))))
    for mode in (0, 1, 2):
        for eager in (True, False):
            o = _relax(ir, _schedule(ir, mode, eager))
            d = _depth([ir[k] for k in o])
            if d < best[0]:
                best = (d, mode, o)
    return [ir[k] for k in best[2]]

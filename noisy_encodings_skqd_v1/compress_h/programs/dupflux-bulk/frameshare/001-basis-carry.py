"""F3 frameshare, first move: carry the interior-vertex coupling basis from term to term.

SUMMARY: carry the interior-vertex coupling basis: the closing edge block of a term (constant single-label multiplexed Ry on the intertwiner wire, controlled by the vertex's three flux bits) is carried past every later term that commutes with it exactly and merged with the next opening block at that vertex into one block (8 CX; 5 two-qubit gates when the product is -1 on the label; nothing when it is +1); blocks are placed in the folded or the raw flux frame per term kind (4 placements), each finished with pp2, and the lowest (n_2q, 2q depth, n_1q) wins.
WHY: each term equals G_close T_stripped G_open exactly on the whole register (fold CNOTs only relabel the block's controls, the other gates beside it act on other wires), a carried G crosses only whole terms that commute with it on every state (checked by simulation at fixed reference angles, independent of the case angles), two single-label operators on one label multiply label by label, and the choice among placements uses gate counts only, which do not depend on the angles, so the gate list is one skeleton with constant block angles.
DISCOVERY: every interior-vertex edge block of duplicated flux acts on the raw all-flux label 111 only, as Ry(+-2pi/3) or Ry(-4pi/3); consecutive blocks at one vertex merge to Ry(k 2pi/3) with k in {0,1,2,3}, and k=3 is the sign -1 on label 111 (a CCZ on the three flux bits, 5 two-qubit gates), e.g. plaq1 close then the next layer's hop0 open at vertex 2.
DISCOVERY: diag, hop2 at vertex 2 and hop3 at vertex 3 (2x3; at 2x4 also hop3 at v3, hop5 at v4, hop6 at v5) commute exactly with every operator on the all-flux label of that vertex, so the carry crosses them; every other term touching a vertex without opening a block there (hop4 at v2, hop5 and plaq0 at v3, ...) does not commute and forces the basis back.
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "perm_conj_diagonal", "conj_merge", "conj_merge_through", "exp_comm_indep_angles",
         "ccz_phase", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "cx_involutive",
         "perm_eq_of_fun_eq"]

import numpy as np

# interior vertices: (flux wires, intertwiner wire) of the duplicated-flux register (src/h_circuits.py layout)
VERT = {3: [([6, 7, 8], 9), ([10, 11, 12], 13)],
        4: [([6, 7, 8], 9), ([10, 11, 12], 13), ([14, 15, 16], 17), ([18, 19, 20], 21)]}
REF_ANGLES = (0.37, 1.91)          # fixed reference angles for the structural commutation test (never the case's)
TOL = 1e-9
_CACHE = {}


# ------------------------------------------------------------------ small dense simulator on a sub-register
def _gmat(nm, p):
    if nm == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if nm == "h":
        return np.array([[1, 1], [1, -1]], complex) / np.sqrt(2)
    if nm == "s":
        return np.diag([1, 1j])
    if nm == "sdg":
        return np.diag([1, -1j])
    if nm == "p":
        return np.diag([1, np.exp(1j * p)])
    if nm == "rz":
        return np.diag([np.exp(-0.5j * p), np.exp(0.5j * p)])
    if nm == "ry":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -s], [s, c]], complex)
    if nm == "rx":
        c, s = np.cos(p / 2), np.sin(p / 2)
        return np.array([[c, -1j * s], [-1j * s, c]], complex)
    if nm == "unitary":
        return np.asarray(p, complex)
    raise KeyError(nm)


def _apply(psi, wires, gates):
    ax = {w: i for i, w in enumerate(wires)}
    for nm, qs, p in gates:
        if nm == "gphase":
            psi = psi * np.exp(1j * p)
            continue
        if len(qs) == 1:
            a = ax[int(qs[0])]
            psi = np.moveaxis(np.tensordot(_gmat(nm, p), psi, axes=([1], [a])), 0, a)
            continue
        a, b = ax[int(qs[0])], ax[int(qs[1])]
        if nm == "cx":
            idx = [slice(None)] * psi.ndim
            idx[a] = 1
            sub = psi[tuple(idx)]
            psi = psi.copy()
            psi[tuple(idx)] = np.flip(sub, axis=b if b < a else b - 1)
        elif nm in ("cp", "cz"):
            ang = np.pi if nm == "cz" else p
            idx = [slice(None)] * psi.ndim
            idx[a] = 1
            idx[b] = 1
            psi = psi.copy()
            psi[tuple(idx)] = psi[tuple(idx)] * np.exp(1j * ang)
        elif nm == "rzz":
            psi = psi.copy()
            for x in (0, 1):
                for y in (0, 1):
                    idx = [slice(None)] * psi.ndim
                    idx[a] = x
                    idx[b] = y
                    psi[tuple(idx)] = psi[tuple(idx)] * np.exp((-0.5j if x == y else 0.5j) * p)
        else:
            raise KeyError(nm)
    return psi


def _wires(g):
    return [int(q) for q in g[1]]


def _matrix(gates, wires):
    d = 2 ** len(wires)
    psi = np.eye(d, dtype=complex).reshape((2,) * len(wires) + (d,))
    return _apply(psi, wires, gates).reshape(d, d)


def _apply_local(psi, W, V, G):
    ax = [W.index(w) for w in V]
    t = np.moveaxis(psi, ax, list(range(len(V))))
    sh = t.shape
    t = (G @ t.reshape(2 ** len(V), -1)).reshape(sh)
    return np.moveaxis(t, list(range(len(V))), ax)


def _component(gates, V):
    """Gates of the wire-connected components that touch V (the other components commute with anything on V)."""
    par = {}

    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for g in gates:
        qs = _wires(g)
        for q in qs:
            f(q)
        for q in qs[1:]:
            a, b = f(qs[0]), f(q)
            if a != b:
                par[a] = b
    roots = {f(w) for w in V if w in par}
    sel = [g for g in gates if g[1] and f(int(g[1][0])) in roots]
    W = sorted({q for g in sel for q in _wires(g)} | set(V))
    return sel, W


# ------------------------------------------------------------------ edge blocks
def _find_edge_blocks(ir, flux, iw):
    """(so, eo, sc, ec): first and last block 'unitary iw, {ry iw | cx flux->iw}*, unitary iw', with only CX among the
    flux wires (folds) on flux+iw before the first / after the last one.  None if the term has no such pair."""
    V = set(flux) | {iw}

    def fold(g):
        return g[0] == "cx" and _wires(g)[0] in flux and _wires(g)[1] in flux

    def inner(g):
        q = _wires(g)
        if g[0] == "ry" and q == [iw]:
            return True
        if g[0] == "cx" and q[1] == iw and q[0] in flux:
            return True
        return not (set(q) & V)
    n = len(ir)
    i = 0
    while i < n:
        g = ir[i]
        if g[0] == "unitary" and _wires(g) == [iw]:
            break
        if set(_wires(g)) & V and not fold(g):
            return None
        i += 1
    if i >= n:
        return None
    j = i + 1
    while j < n and not (ir[j][0] == "unitary" and _wires(ir[j]) == [iw]):
        if not inner(ir[j]):
            return None
        j += 1
    if j >= n:
        return None
    k = n - 1
    while k >= 0:
        g = ir[k]
        if g[0] == "unitary" and _wires(g) == [iw]:
            break
        if set(_wires(g)) & V and not fold(g):
            return None
        k -= 1
    m = k - 1
    while m >= 0 and not (ir[m][0] == "unitary" and _wires(ir[m]) == [iw]):
        if not inner(ir[m]):
            return None
        m -= 1
    if m <= j:
        return None
    return i, j, m, k


def _single_label(G, nflux):
    """G (2^(nflux+1) square, wires flux..., iw big-endian) -> (label bits, 2x2) if G is the identity except on one
    label of the flux bits, ('id', None) if G is the identity, else None."""
    d = 2 ** nflux
    blocks = []
    for L in range(d):
        rows = [2 * L, 2 * L + 1]
        blocks.append(G[np.ix_(rows, rows)])
    off = G.copy()
    for L in range(d):
        off[2 * L:2 * L + 2, 2 * L:2 * L + 2] = 0
    if np.abs(off).max() > TOL:
        return None
    nz = [L for L in range(d) if np.abs(blocks[L] - np.eye(2)).max() > TOL]
    if not nz:
        return ("id", None)
    if len(nz) > 1:
        return None
    L = nz[0]
    bits = [(L >> (nflux - 1 - k)) & 1 for k in range(nflux)]   # big-endian: flux[0] is the most significant
    return (tuple(bits), blocks[L])


def _term_info(ctx, name):
    key = (ctx.Lx, name)
    if key in _CACHE:
        return _CACHE[key]
    ref = [ctx.term_ir(name, a) for a in REF_ANGLES]
    ir = ref[0]
    out = {}
    for vi, (flux, iw) in enumerate(VERT[ctx.Lx]):
        V = flux + [iw]
        touch = any(set(_wires(g)) & set(V) for g in ir)
        if not touch:
            continue
        eb = _find_edge_blocks(ir, flux, iw)
        rec = {"touch": True, "strip": None}
        if eb is not None:
            so, eo, sc, ec = eb
            on = [g for g in ir[:eo + 1] if set(_wires(g)) <= set(V)]
            fo = [g for g in ir[:so] if set(_wires(g)) <= set(V)]
            Go = _matrix(fo, V).conj().T @ _matrix(on, V)
            cl = [g for g in ir[sc:] if set(_wires(g)) <= set(V)]
            fc = [g for g in ir[ec + 1:] if set(_wires(g)) <= set(V)]
            Gc = _matrix(cl, V) @ _matrix(fc, V).conj().T
            so_, sc_ = _single_label(Go, len(flux)), _single_label(Gc, len(flux))
            if so_ is not None and sc_ is not None and so_[0] != "id" and sc_[0] != "id" and so_[0] == sc_[0]:
                oi = [i for i in range(so, eo + 1) if set(_wires(ir[i])) & set(V)]
                ci = [i for i in range(sc, ec + 1) if set(_wires(ir[i])) & set(V)]
                rec["strip"] = {"open_idx": oi, "close_idx": ci, "label": so_[0], "Go": so_[1], "Gc": sc_[1],
                                "Fo": _matrix(fo, V)}
        out[vi] = rec
    res = {"ref": ref, "v": out}
    _CACHE[key] = res
    return res


def _commutes(ctx, name, vi, bits, U2):
    """Does the whole term commute with the single-label operator (bits, U2) on vertex vi, on every state?  Checked by
    simulation at the fixed reference angles on the wire components that touch the vertex."""
    key = ("comm", ctx.Lx, name, vi, bits, tuple(np.round(U2, 12).ravel()))
    if key in _CACHE:
        return _CACHE[key]
    flux, iw = VERT[ctx.Lx][vi]
    V = flux + [iw]
    G = _label_op(bits, U2, len(flux))
    ok = True
    rng = np.random.default_rng(20261203)
    for ir in _term_info(ctx, name)["ref"]:
        sel, W = _component(ir, V)
        if len(W) > 22:
            ok = False
            break
        psi = rng.normal(size=(2,) * len(W) + (2,)) + 1j * rng.normal(size=(2,) * len(W) + (2,))
        a1 = _apply(_apply_local(psi, W, V, G), W, sel)
        a2 = _apply_local(_apply(psi, W, sel), W, V, G)
        if np.abs(a1 - a2).max() > 1e-9:
            ok = False
            break
    _CACHE[key] = ok
    return ok


def _label_op(bits, U2, nflux):
    G = np.eye(2 ** (nflux + 1), dtype=complex)
    L = 0
    for b in bits:
        L = 2 * L + b
    G[2 * L:2 * L + 2, 2 * L:2 * L + 2] = U2
    return G


# ------------------------------------------------------------------ synthesis of one single-label operator
def _ry(a):
    c, s = np.cos(a / 2), np.sin(a / 2)
    return np.array([[c, -s], [s, c]], complex)


def _synth(flux, iw, bits, U2):
    """Gate list for 'U2 on iw when the flux bits equal `bits`, identity otherwise' (constant gates only)."""
    if np.abs(U2 - np.eye(2)).max() < TOL:
        return []
    out = []
    flips = [("x", [w], None) for w, b in zip(flux, bits) if b == 0]
    out += flips
    det = np.linalg.det(U2)
    ph = np.angle(det) / 2
    R = U2 * np.exp(-1j * ph)                      # SU(2) part
    if abs(np.angle(det)) > TOL:
        raise ValueError("non-SU(2) label operator")
    if np.abs(R + np.eye(2)).max() < TOL:
        # -1 on the label: phase pi * x0 x1 x2 (exact CCZ with 3 cp + 2 cx, Lean ccz_phase)
        a, b, c = flux[0], flux[1], flux[2]
        out += [("cp", [b, c], np.pi / 2), ("cx", [a, b], None), ("cp", [b, c], -np.pi / 2),
                ("cx", [a, b], None), ("cp", [a, c], np.pi / 2)]
        return out + flips
    # R = Vm Ry(g) Vm^dag
    g = 2 * np.arctan2(R[1, 0].real, R[0, 0].real)
    Vm = None
    if np.abs(R - _ry(g)).max() < TOL:
        Vm = None
    else:
        w, Q = np.linalg.eig(R)
        o = np.argsort(np.angle(w))                # e^{-i g/2} first for g in (0, 2pi)
        Q = Q[:, o]
        g = -2 * np.angle(w[o[0]])
        S = np.array([[1, 1], [1j, -1j]], complex) / np.sqrt(2)
        Vm = Q @ S.conj().T
        if np.abs(Vm @ _ry(g) @ Vm.conj().T - R).max() > 1e-9:
            raise ValueError("conjugation failed")
    n = len(flux)
    th = {}
    Lsel = 0
    for b in [1] * n:
        Lsel = 2 * Lsel + b
    # multiplexed Ry, angle g on the all-ones label (after the X flips), 0 elsewhere; Walsh coefficients
    # alpha_m = (1/2^n) sum_L (-1)^{m.L} theta_L ; gray walk with one CX per step
    if Vm is not None:
        out.append(("unitary", [iw], Vm.conj().T))
    gray = [i ^ (i >> 1) for i in range(2 ** n)]
    for i, m in enumerate(gray):
        alpha = g * ((-1) ** bin(m & Lsel).count("1")) / 2 ** n
        out.append(("ry", [iw], float(alpha)))
        nxt = gray[(i + 1) % len(gray)]
        diff = m ^ nxt
        k = diff.bit_length() - 1                  # bit k of the mask, big-endian over flux
        out.append(("cx", [flux[n - 1 - k], iw], None))
    if Vm is not None:
        out.append(("unitary", [iw], Vm))
    return out + flips


def _check_synth(flux, iw, bits, U2, gl):
    V = flux + [iw]
    M = _matrix(gl, V)
    return np.abs(M - _label_op(bits, U2, len(flux))).max() < 1e-9


def _emit(flux, iw, bits, U2):
    gl = _synth(flux, iw, bits, U2)
    if not _check_synth(flux, iw, bits, U2, gl):
        raise ValueError("label-operator synthesis check failed")
    return gl


# ------------------------------------------------------------------ build
def _build(ctx, raw_kinds):
    """One placement.  For a term of kind in `raw_kinds` its edge blocks are re-emitted in the raw flux frame (the
    opening block just before the term, the closing block in its own chunk just after it); for the other kinds the
    blocks stay where the H3 circuit has them (folded frame).  A closing block's chunk is emptied when the next term
    at that vertex opens a block on the same label with only exactly commuting terms in between; that term's opening
    block then becomes one block for the product (raw: Go P before the term; folded: F (Go P) F^dag in place)."""
    verts = VERT[ctx.Lx]
    pend = [None] * len(verts)                     # (bits, 2x2 raw-frame Gc, chunk index) per vertex
    chunks = []
    for f in ctx.factors:
        name = f["name"]
        raw = f["kind"] in raw_kinds
        ir = ctx.term_ir(name, f["theta"])
        info = _term_info(ctx, name)
        role, newopen, before = {}, {}, []
        for vi, rec in info["v"].items():
            st = rec["strip"]
            if st is None:
                if pend[vi] is not None and not _commutes(ctx, name, vi, pend[vi][0], pend[vi][1]):
                    pend[vi] = None                # the closing block stays where it is
                continue
            flux, iw = verts[vi]
            for i in st["open_idx"]:
                role[i] = ("o", vi)
            for i in st["close_idx"]:
                role[i] = ("c", vi)
            P = None
            if pend[vi] is not None and pend[vi][0] == st["label"]:
                P = pend[vi][1]
                chunks[pend[vi][2]] = []
            pend[vi] = None
            if raw:
                before.extend(_emit(flux, iw, st["label"], st["Go"] if P is None else st["Go"] @ P))
                newopen[vi] = []
            elif P is not None:
                W = _label_op(st["label"], st["Go"] @ P, len(flux))
                Fm = st["Fo"]
                sl = _single_label(Fm @ W @ Fm.conj().T, len(flux))
                if sl is None:
                    raise ValueError("merged block is not single-label")
                newopen[vi] = [] if sl[0] == "id" else _emit(flux, iw, sl[0], sl[1])
        chunks.append(before)
        cur, done_o, cidx = [], set(), {}
        for i, g in enumerate(ir):
            r = role.get(i)
            if r is None:
                cur.append(g)
            elif r[0] == "o":
                vi = r[1]
                if vi in newopen:
                    if vi not in done_o:
                        cur.extend(newopen[vi])
                        done_o.add(vi)
                else:
                    cur.append(g)
            elif raw:
                cidx.setdefault(r[1], None)
            else:
                vi = r[1]
                if vi not in cidx:
                    chunks.append(cur)
                    chunks.append([])
                    cidx[vi] = len(chunks) - 1
                    cur = []
                chunks[cidx[vi]].append(g)
        chunks.append(cur)
        for vi in sorted(cidx):
            st = info["v"][vi]["strip"]
            if raw:
                flux, iw = verts[vi]
                chunks.append(_emit(flux, iw, st["label"], st["Gc"]))
                cidx[vi] = len(chunks) - 1
            pend[vi] = (st["label"], st["Gc"], cidx[vi])
    return [(nm, list(qs), p) for ch in chunks for nm, qs, p in ch]


VARIANTS = ((), ("hop",), ("plaq",), ("hop", "plaq"))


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


def build(ctx):
    """Both placements, each finished with pp2; the cheaper key wins (gate counts do not depend on the angles, so the
    choice and therefore the gate list are the same at every angle set)."""
    pp = ctx.c2x4.peephole
    best = None
    for raw_kinds in VARIANTS:
        g, _ = pp.optimise(_build(ctx, raw_kinds))
        g, _ = pp.resynth_cx_runs(g)
        g, _ = pp.optimise(g)
        k = _key(g)
        if best is None or k < best[0]:
            best = (k, g)
    return best[1]

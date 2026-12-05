"""F3 frameshare, second move: carry the coupling basis (001) and put the diagonal factor into the parity frames of
its neighbours.

SUMMARY: 001's coupling-basis carry, plus the diag moved into its neighbours' parity frames: every parity term of the H3 diag's phase polynomial (per wire-connected diag component, moved or kept by one coordinate-descent sweep) slides gate by gate backward and forward from the diag (CX relabels its mask, X flips its sign, diagonal gates and gates off its wires commute) to the reachable point where its mask is one wire (one p) or two wires (one rzz); the finish adds a pass that gathers CX gates across commuting gates into blocks of at most 4 wires and replaces each by an optimal CNOT circuit (breadth-first over GL(4,2)).
WHY: the carry is 001's (exact on every valid state); every diag move is an exact identity on the whole register (a phase on parity m after CX(c,t) is the phase on m with bit c toggled when m holds t before it, X turns [m.x] into 1-[m.x], diagonal and disjoint gates commute), so the circuit is 001's operator; a regrouped CX block crosses only gates that commute with it by pp2's rules and keeps its GF(2) map (checked on all labels); all choices read gate counts only, so the gate list is one skeleton.
DISCOVERY: with the edge blocks carried, the 2x3 HD layer diag costs 5 two-qubit gates net (652 against 647 for the hops alone, was 671 - 653 = 18): each interior vertex term on the flux parity P becomes one p on a wire that already holds P in the last hop's unfold (hop4 tail: wire 8 for vertex 2; hop5 tail: wire 12 for vertex 3) and its P xor iw term one rzz(P, iw); corner (3,4)'s parity is free on wire 4, corners (0,1), (14,15), (17,18) stay one rzz each; letting the mask add duplicated-flux copy relations at term seams moved no term further (and lost 2 at 2x4 HPD through ties), so it is not used.
DISCOVERY: pp2's gaussian CX-run resynthesis misses one CNOT per hop in the frame transitions between a hop's sub-rotations (hop1: cx(2,1) cx(2,3) cx(2,5) cx(1,2) cx(1,3) is the 4-CNOT cx(1,3) cx(2,1) cx(2,5) cx(1,2)); optimal 4-wire block synthesis across commuting gates removes 6 per 2x3 hop layer and 7 at 2x4.
DISCOVERY: the three don't-care local states of an interior vertex (one flux bit set, intertwiner 1) do not shorten the 8-CNOT single-label edge block to 4 CNOT into the intertwiner with free one-qubit gates (numerical search over all control-mask sequences, best residual 0.89); choosing a fold frame per carried block gains only 1 CNOT on the 2x3 hop layer.
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["term:*", "pair:*", "group:*", "layer:*", "layer2:*"]
RULES = ["kron_disjoint_comm", "perm_conj_diagonal", "conj_merge", "conj_merge_through", "exp_comm_indep_angles",
         "ccz_phase", "cx_comm_diagonal_of_indep", "cx_comm_cx", "cx_comm_flip_target", "cx_involutive",
         "perm_eq_of_fun_eq", "zz_on_parity_wire", "diag_cx_invariant", "rzz_as_cx_rz_cx", "exp_sum_commuting",
         "compose_exact_on_invariant"]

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
        if name == "diag":
            cur = [("dbeg", [], None)] + cur + [("dend", [], None)]
        chunks.append(cur)
        for vi in sorted(cidx):
            st = info["v"][vi]["strip"]
            if raw:
                flux, iw = verts[vi]
                chunks.append(_emit(flux, iw, st["label"], st["Gc"]))
                cidx[vi] = len(chunks) - 1
            pend[vi] = (st["label"], st["Gc"], cidx[vi])
    return [(nm, list(qs), p) for ch in chunks for nm, qs, p in ch]


# ------------------------------------------------------------------ diag terms placed in the neighbours' parity frames
_DIAGG = {"p", "rz", "cp", "cz", "rzz", "s", "sdg"}


def _is_diag(g):
    if g[0] in _DIAGG:
        return True
    if g[0] == "unitary":
        M = np.asarray(g[2])
        return abs(M[0, 1]) < 1e-14 and abs(M[1, 0]) < 1e-14
    return False


def _bits(m):
    return [i for i in range(m.bit_length()) if (m >> i) & 1]


def _diag_terms(gates):
    """Phase polynomial of a CX/X/diagonal gate list: ({mask: angle}, global phase) with
    U |x> = e^{i gph} prod_m e^{i angle_m [m.x]} |x>; None if the list is not diagonal overall."""
    mask, const = {}, {}
    terms, gph = {}, 0.0

    def wm(w):
        return mask.setdefault(w, 1 << w), const.setdefault(w, 0)

    def add(m, k, a):
        nonlocal gph
        if k:                                       # [m.x xor 1] = 1 - [m.x]
            gph += a
            a = -a
        terms[m] = terms.get(m, 0.0) + a
    for nm, qs, p in gates:
        qs = [int(q) for q in qs]
        if nm == "gphase":
            gph += p
        elif nm == "cx":
            (mc, kc), (mt, kt) = wm(qs[0]), wm(qs[1])
            mask[qs[1]], const[qs[1]] = mt ^ mc, kt ^ kc
        elif nm == "x":
            m, k = wm(qs[0])
            const[qs[0]] = k ^ 1
        elif nm == "p":
            m, k = wm(qs[0])
            add(m, k, p)
        elif nm == "rz":
            m, k = wm(qs[0])
            gph -= p / 2
            add(m, k, p)
        elif nm in ("cp", "cz"):
            a = np.pi if nm == "cz" else p
            (ma, ka), (mb, kb) = wm(qs[0]), wm(qs[1])
            add(ma, ka, a / 2)
            add(mb, kb, a / 2)
            add(ma ^ mb, ka ^ kb, -a / 2)
        elif nm == "rzz":
            (ma, ka), (mb, kb) = wm(qs[0]), wm(qs[1])
            gph -= p / 2
            add(ma ^ mb, ka ^ kb, p)
        else:
            return None
    for w in mask:
        if mask[w] != 1 << w or const[w]:
            return None
    return terms, gph


def _cross(g, m, k):
    """Move the phase e^{i a [m.x xor k]} across gate g (either direction): new (m, k), or None if it cannot."""
    nm, qs = g[0], [int(q) for q in g[1]]
    if not qs or nm == "gphase":
        return m, k
    if not any((m >> q) & 1 for q in qs):
        return m, k
    if nm == "cx":
        c, t = qs
        return (m ^ (1 << c), k) if (m >> t) & 1 else (m, k)
    if nm == "x":
        return m, k ^ 1
    if _is_diag(g):
        return m, k
    return None


def _term_cost(m):
    n = bin(m).count("1")
    return 0 if n == 1 else (1 if n == 2 else 2 * (n - 1))


def _term_gates(m, k, a):
    out = []
    if k:
        out.append(("gphase", [], a))
        a = -a
    ws = _bits(m)
    if len(ws) == 1:
        out.append(("p", [ws[0]], a))
    elif len(ws) == 2:
        out += [("rzz", [ws[0], ws[1]], a), ("gphase", [], a / 2)]      # e^{i a [x0 xor x1]} = e^{i a/2} rzz(a)
    else:
        t = ws[-1]
        fold = [("cx", [w, t], None) for w in ws[:-1]]
        out += fold + [("p", [t], a)] + fold[::-1]
    return out


def _scan(plain, pos, m, step):
    """Candidates (cost, distance, position, mask, const) reachable from `pos` in direction step (-1 / +1)."""
    out = []
    mm, kk = m, 0
    g = pos - 1 if step < 0 else pos
    while 0 <= g < len(plain):
        r = _cross(plain[g], mm, kk)
        if r is None:
            break
        mm, kk = r
        at = g if step < 0 else g + 1
        out.append((_term_cost(mm), abs(at - pos), at, mm, kk))
        g += step
    return out


def _place_diag(gl, use):
    """gl: gate list with ('dbeg'/'dend') markers around each diag factor.  For every diag factor, the terms of its
    phase polynomial whose component (wire-connected 2q part of the H3 diag) is in `use` are moved to the cheapest
    point reachable by exact crossings (CX relabels the mask, X flips its constant, diagonal gates and gates off the
    mask's wires commute), searching backward and forward from the diag's position; the other components keep their
    H3 gates.  Returns (new gate list, number of diag factors)."""
    plain, diags, i = [], [], 0
    while i < len(gl):
        if gl[i][0] == "dbeg":
            j = i + 1
            while gl[j][0] != "dend":
                j += 1
            diags.append((len(plain), gl[i + 1:j]))
            i = j + 1
            continue
        plain.append(gl[i])
        i += 1
    ins = {}
    for di, (pos, dg) in enumerate(diags):
        comps = _components2q(dg)
        keep = []
        moved = []
        for ci, cg in enumerate(comps):
            if (di, ci) in use:
                moved.append(cg)
            else:
                keep += cg
        res = _diag_terms([g for cg in moved for g in cg]) if moved else ({}, 0.0)
        if res is None:
            raise ValueError("diag component is not a phase polynomial")
        terms, gph = res
        here = list(keep) + [("gphase", [], gph)]
        for m in sorted(terms):
            a = terms[m]
            if bin(m).count("1") == 1:
                here += _term_gates(m, 0, a)
                continue
            cands = [(_term_cost(m), 0, pos, m, 0)] + _scan(plain, pos, m, -1) + _scan(plain, pos, m, 1)
            _, _, at, mm, kk = min(cands)
            if at == pos:
                here += _term_gates(mm, kk, a)
            else:
                ins.setdefault(at, []).extend(_term_gates(mm, kk, a))
        ins.setdefault(pos, []).extend(here)
    out = []
    for g in range(len(plain) + 1):
        out += ins.get(g, [])
        if g < len(plain):
            out.append(plain[g])
    return out, [len(_components2q(dg)) for _, dg in diags]


def _components2q(dg):
    """Wire-connected components of a diag gate list (one-qubit-only wires form their own components)."""
    par = {}

    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]
            x = par[x]
        return x
    for nm, qs, _ in dg:
        qs = [int(q) for q in qs]
        for q in qs:
            f(q)
        for q in qs[1:]:
            a, b = f(qs[0]), f(q)
            if a != b:
                par[a] = b
    groups, order = {}, []
    for g in dg:
        qs = [int(q) for q in g[1]]
        r = f(qs[0]) if qs else None
        if r not in groups:
            groups[r] = []
            order.append(r)
        groups[r].append(g)
    return [groups[r] for r in order]


# ------------------------------------------------------------------ CX blocks regrouped across commuting gates
_DIAG_CX = {"rz", "p", "cp", "cz", "rzz", "gphase", "s", "sdg"}


def _comm_cx(g, c, t):
    nm, qs = g[0], [int(q) for q in g[1]]
    if c not in qs and t not in qs:
        return True                                      # disjoint
    if nm in _DIAG_CX and t not in qs:
        return True                                      # diagonal off the target
    if nm == "cx":
        return qs[0] != t and qs[1] != c                 # shared control / shared target / disjoint
    if nm in ("x", "rx") and qs == [t]:
        return True                                      # X-type on the target
    return False


def _comm(g, h):
    if h[0] == "cx":
        return _comm_cx(g, int(h[1][0]), int(h[1][1]))
    if g[0] == "cx":
        return _comm_cx(h, int(g[1][0]), int(g[1][1]))
    if not {int(q) for q in g[1]} & {int(q) for q in h[1]}:
        return True
    return g[0] in _DIAG_CX and h[0] in _DIAG_CX


_GL = {}


def _gl_table(n):
    """Breadth-first table of GL(n, 2) under CX generators (optimal CNOT count), n <= 4."""
    if n in _GL:
        return _GL[n]
    start = tuple(1 << i for i in range(n))
    prev = {start: None}
    frontier = [start]
    while frontier:
        nxt = []
        for s in frontier:
            for c in range(n):
                for t in range(n):
                    if c != t:
                        r = list(s)
                        r[t] ^= r[c]
                        r = tuple(r)
                        if r not in prev:
                            prev[r] = (s, (c, t))
                            nxt.append(r)
        frontier = nxt
    _GL[n] = prev
    return prev


def _cx_opt(run, qs):
    n = len(qs)
    pos = {q: i for i, q in enumerate(qs)}
    s = [1 << i for i in range(n)]
    for _nm, (c, t), _p in run:
        s[pos[int(t)]] ^= s[pos[int(c)]]
    s = tuple(s)
    tab = _gl_table(n)
    ops = []
    while tab[s] is not None:
        s0, op = tab[s]
        ops.append(op)
        s = s0
    new = [("cx", [qs[c], qs[t]], None) for c, t in reversed(ops)]
    # exhaustive check that both lists are the same relabelling of the 2^n labels (perm_eq_of_fun_eq)
    for x in range(1 << n):
        a = b = x
        for _nm, (c, t), _p in run:
            a ^= ((a >> pos[int(c)]) & 1) << pos[int(t)]
        for _nm, (c, t), _p in new:
            b ^= ((b >> pos[c]) & 1) << pos[t]
        if a != b:
            raise AssertionError("CX block resynthesis changed the permutation")
    return new


def _regroup_cx(gates, maxw=4):
    """Collect CX gates into blocks of at most `maxw` wires, moving every other gate that commutes with the whole
    block (pp2's rules) in front of it and keeping the rest behind it; each block is replaced by an optimal CNOT
    circuit for its linear map when that is shorter."""
    out, B, before, after = [], [], [], []

    def flush():
        nonlocal B, before, after
        if len(B) >= 2:
            qs = sorted({int(q) for g in B for q in g[1]})
            nb = _cx_opt(B, qs)
            if len(nb) < len(B):
                B = nb
        out.extend(before)
        out.extend(B)
        out.extend(after)
        B, before, after = [], [], []
    for g in gates:
        if g[0] == "cx":
            wq = {int(q) for q in g[1]} | {int(q) for h in B for q in h[1]}
            if all(_comm(g, a) for a in after) and len(wq) <= maxw:
                B.append(g)
            else:
                flush()
                B = [g]
            continue
        if B and all(_comm(g, h) for h in B) and all(_comm(g, a) for a in after):
            before.append(g)
        elif B:
            after.append(g)
        else:
            out.append(g)
    flush()
    return out


# ------------------------------------------------------------------ finish and choice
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


def _finish(ctx, g):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(g)
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    for _ in range(3):
        h = _regroup_cx(g)
        h, _ = pp.optimise(h)
        h, _ = pp.resynth_cx_runs(h)
        h, _ = pp.optimise(h)
        if _key(h) >= _key(g):
            break
        g = h
    return g


def _strip(gl):
    return [g for g in gl if g[0] not in ("dbeg", "dend")]


def _comps_2q(gl):
    """(diag index, component index) of every diag component that holds a two-qubit gate."""
    out, di, i = [], 0, 0
    while i < len(gl):
        if gl[i][0] == "dbeg":
            j = i + 1
            while gl[j][0] != "dend":
                j += 1
            for ci, cg in enumerate(_components2q(gl[i + 1:j])):
                if any(g[0] in _TWO_Q for g in cg):
                    out.append((di, ci))
            di += 1
            i = j
        i += 1
    return out


def _pp2(ctx, g):
    pp = ctx.c2x4.peephole
    g, _ = pp.optimise(g)
    g, _ = pp.resynth_cx_runs(g)
    g, _ = pp.optimise(g)
    return g


def build(ctx):
    """Every carry placement of 001, each with the diag components moved into the neighbours' frames (all of them,
    then one coordinate-descent sweep per component on the pp2 key); the best few are finished with pp2 + CX-block
    regrouping and the lowest (n_2q, 2q depth, n_1q) wins.  Gate counts do not depend on the angles, so every choice
    and therefore the gate list are the same at every angle set."""
    cands = []
    for raw_kinds in VARIANTS:
        gl = _build(ctx, raw_kinds)
        cands.append((_key(_pp2(ctx, _strip(gl))), _strip(gl)))
        comps = _comps_2q(gl)
        if comps:
            use = set(comps)
            g = _place_diag(gl, use)[0]
            cur = (_key(_pp2(ctx, g)), g)
            for dc in comps:
                trial = use ^ {dc}
                g2 = _place_diag(gl, trial)[0]
                k2 = _key(_pp2(ctx, g2))
                if k2 < cur[0]:
                    cur, use = (k2, g2), trial
            cands.append(cur)
    cands.sort(key=lambda c: c[0])
    best = None
    for _k, g in cands[:3]:
        g = _finish(ctx, g)
        k = _key(g)
        if best is None or k < best[0]:
            best = (k, g)
    return best[1]

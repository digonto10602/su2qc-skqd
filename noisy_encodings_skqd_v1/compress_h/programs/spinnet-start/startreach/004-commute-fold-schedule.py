"""Round 4, family startreach (spin network): the round-3 best start circuit, then exact commutation-aware folds, merges and a two-qubit-depth schedule.

SUMMARY: a segment on the best circuit of each start case (ctx.parent_ir(), zero-qubit gphase gates dropped) that applies, to a fixed point, only exact identities chosen from gate names and wires: same-kind two-qubit gates across commuting gates (per-wire roles Z / X / Y / O, a two-qubit Pauli rotation having the role of its letter on each wire) cancel (cx, cz) or merge (rzz, cp, Pauli rotations); a pair cx(c,t) M cx(c,t) whose gates on c and t either commute with the CX (Z-role on c, X-role on t) or are Pauli rotations / x on {c, t} (p, rz, rx, ry, rzz, cp, cz, earlier folded rotations) is replaced by M with each such rotation conjugated by the CX (a Pauli rotation again, sign tracked), when that lowers the two-qubit count; weight-two rotations are emitted as one rzz between constant basis changes (h, or a constant rx(+-pi/2) unitary); one-qubit Z-role runs merge into one p / rz across Z-role gates, X-role runs into one rx / x across X-role gates, h h and h Z h within 6 list positions cancel / become rx, adjacent constant gates become one constant (dropped if a multiple of 1, a p if diagonal); then a commutation-respecting list scheduler (diagfold-004's) re-orders for two-qubit depth; the case keeps the parent when its key does not fall.
WHY: every step is an operator identity for all parameter values (CX conjugation maps Pauli rotations to Pauli rotations: cx_conj_zd_target, cx_conj_yt, exp_conj_cx_yt, cx_conj_xt_target, ht_diag_ht, zz_on_parity_wire, rzz_as_cx_rz_cx; gates with equal per-wire algebras commute: cx_comm_cx, cx_comm_diagonal_of_indep, cx_comm_flip_target, RZZ_comm, kron_disjoint_comm; pairs cancel or add: cx_involutive, CZ_mul_CZ, RZZ_mul_RZZ, ht_mul_ht, xt_mul_xt), new parameters are signed sums of the parent's affine parameters and the only dropped factors are global phases, so the state equals the parent's (exact by r03-startreach-003's argument) up to one global phase at every angle set, on one gate list.
DISCOVERY: the round-3 best start circuits still hold CX pairs around Pauli rotations that pp2 and 003's CNOT-phase regions (which stop at ry, rx and h) do not fold: cx(c,t) ry_t cx(c,t) is one Y-basis rzz, cx-diagonal-cx with cp / cz / rzz inside loses all its CX, and the restricted hops' 4-CX two-wire blocks cx p ry cx ry cx p cx become two rotations (Y X and X Y); 2x3 B0 / B1 HPD 277 / 291 -> 264 / 285, HD 162 / 175 -> 149 / 169; 2x4 HPD 469 / 507 -> 449 / 494, HD 252 / 290 -> 232 / 277 two-qubit gates.
DISCOVERY: the same circuits hold 12-20 % mergeable one-qubit gates (alternating rz / p runs on one wire that pp2's same-name merge misses) and two-qubit depth that the commuting-role scheduler recovers: 2x3 HPD depth 198 / 201 -> 174 / 177, 2x4 HPD 286 / 304 -> 227 / 246.
"""
FAMILY = "startreach"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["start", "start+layer:*"]
RULES = ["cx_conj_zd_target", "cx_conj_yt", "exp_conj_cx_yt", "cx_conj_xt_target", "ht_diag_ht", "ht_mul_ht", "xt_mul_xt",
         "zz_on_parity_wire", "rzz_as_cx_rz_cx", "perm_conj_diagonal", "cx_comm_cx", "cx_comm_diagonal_of_indep",
         "cx_comm_flip_target", "cx_comm_lincomb_flip_target", "RZZ_comm", "RZZ_mul_RZZ", "CZ_mul_CZ",
         "cx_involutive", "kron_disjoint_comm", "zd_mul_zd", "exp_comm_indep_angles", "compose_exact_on_invariant"]

import bisect
import heapq
import math

import numpy as np

TWOQ = ("cx", "cz", "cp", "rzz")


ZROLE1 = ("p", "rz", "s", "sdg")


XROLE1 = ("x", "rx")


DIAG = ("cz", "cp", "rzz")


def roles(g):
    nm, qs = g[0], g[1]
    if len(qs) == 0:
        return {}
    if nm == "cx":
        return {int(qs[0]): "Z", int(qs[1]): "X"}
    if nm == "pr":
        return {int(qs[0]): g[2][0][0], int(qs[1]): g[2][0][1]}
    if nm in DIAG:
        return {int(qs[0]): "Z", int(qs[1]): "Z"}
    if len(qs) == 1:
        if nm in ZROLE1:
            return {int(qs[0]): "Z"}
        if nm in XROLE1:
            return {int(qs[0]): "X"}
        if nm == "ry":
            return {int(qs[0]): "Y"}
    return {int(q): "O" for q in qs}


def commute(ra, rb):
    for w, r in ra.items():
        s = rb.get(w)
        if s is None:
            continue
        if r == "O" or s == "O" or r != s:
            return False
    return True


def depth2(ir):
    lv, d = {}, 0
    for g in ir:
        if g[0] in TWOQ and len(g[1]) == 2:
            a, b = int(g[1][0]), int(g[1][1])
            v = max(lv.get(a, 0), lv.get(b, 0)) + 1
            lv[a] = lv[b] = v
            d = max(d, v)
    return d


def n2q(ir):
    return sum(1 for g in ir if g[0] in TWOQ)


def pass_2q(ir):
    """One sweep: for each two-qubit gate find the next gate on its wires (through commuting gates) that is the
    same kind on the same wires and merge / cancel; and cx(c,t) D cx(c,t) folding.  Returns (ir, changed)."""
    ir = list(ir)
    n = len(ir)
    R = [roles(g) for g in ir]
    alive = [True] * n
    changed = 0
    repl = {}
    for i in range(n):
        if not alive[i]:
            continue
        g = ir[i]
        if g[0] not in TWOQ:
            continue
        a, b = int(g[1][0]), int(g[1][1])
        ri = R[i]
        for j in range(i + 1, n):
            if not alive[j]:
                continue
            h = ir[j]
            rj = R[j]
            if a not in rj and b not in rj:
                continue
            ha = [int(q) for q in h[1]]
            same = False
            if h[0] == g[0] and len(ha) == 2:
                if g[0] == "cx":
                    same = ha == [a, b]
                elif g[0] == "pr":
                    same = rj == ri
                else:
                    same = set(ha) == {a, b}
            if same:
                if g[0] in ("cx", "cz"):
                    alive[i] = alive[j] = False
                elif g[0] == "pr":
                    alive[i] = False
                    repl[j] = ("pr", list(h[1]), (h[2][0], h[2][1] + g[2][1]))
                else:
                    alive[i] = False
                    repl[j] = (g[0], list(h[1]), h[2] + g[2])
                    ir[j] = repl[j]
                changed += 1
                break
            if not commute(ri, rj):
                break
    out = [g for g, al in zip(ir, alive) if al]
    return out, changed


_SQ = 1.0 / math.sqrt(2.0)


CONST1 = ("x", "h", "s", "sdg", "unitary")


def cmat(g):
    nm = g[0]
    if nm == "x":
        return np.array([[0, 1], [1, 0]], complex)
    if nm == "h":
        return np.array([[_SQ, _SQ], [_SQ, -_SQ]], complex)
    if nm == "s":
        return np.diag([1, 1j]).astype(complex)
    if nm == "sdg":
        return np.diag([1, -1j]).astype(complex)
    return np.array(g[2], complex)


def zangle(g):
    """angle t with gate = phase * p(t) for a Z-role one-qubit gate."""
    nm = g[0]
    if nm in ("p", "rz"):
        return g[2]
    if nm == "s":
        return math.pi / 2
    if nm == "sdg":
        return -math.pi / 2
    raise ValueError(nm)


def norm_diag_unitary(ir):
    """constant diagonal `unitary` -> p(constant); s / sdg -> p(+-pi/2)."""
    out = []
    for g in ir:
        if g[0] == "unitary" and len(g[1]) == 1:
            M = np.array(g[2], complex)
            if abs(M[0, 1]) < 1e-14 and abs(M[1, 0]) < 1e-14:
                out.append(("p", list(g[1]), float(np.angle(M[1, 1] / M[0, 0]))))
                continue
        if g[0] in ("s", "sdg"):
            out.append(("p", list(g[1]), zangle(g)))
            continue
        out.append(g)
    return out


def merge_1q(ir, G=6):
    """one sweep of exact one-qubit merges; returns (ir, changed)."""
    ir = list(ir)
    n = len(ir)
    alive = [True] * n
    R = [roles(g) for g in ir]
    zopen = {}      # wire -> index of the open Z-role 1q gate (only Z-role gates on the wire since)
    xopen = {}      # wire -> index of the open X-role 1q gate (only X-role gates on the wire since)
    lastg = {}      # wire -> index of the last gate on the wire
    ch = 0
    for j in range(n):
        g = ir[j]
        qs = [int(q) for q in g[1]]
        r = R[j]
        if len(qs) == 1:
            w = qs[0]
            role = r[w]
            if role == "Z" and w in zopen:
                i = zopen[w]
                a, b = ir[i], g
                nm = "rz" if (a[0] == "rz" and b[0] == "rz") else "p"
                ir[i] = (nm, [w], zangle(a) + zangle(b))
                alive[j] = False
                ch += 1
                continue
            if role == "X" and w in xopen:
                i = xopen[w]
                a, b = ir[i], g
                alive[i] = False
                if a[0] == "x" and b[0] == "x":
                    alive[j] = False
                    del xopen[w]
                    ch += 1
                    # lastg: recompute below
                    lastg[w] = _prev_alive(ir, alive, j, w)
                    zopen.pop(w, None)
                    continue
                ta = math.pi if a[0] == "x" else a[2]
                tb = math.pi if b[0] == "x" else b[2]
                ir[j] = ("rx", [w], ta + tb)
                ch += 1
                xopen[w] = j
                zopen.pop(w, None)
                lastg[w] = j
                continue
            if g[0] == "h" and w in lastg:
                i = lastg[w]
                if alive[i] and ir[i][0] == "h" and j - i - 1 <= G:
                    alive[i] = alive[j] = False
                    ch += 1
                    lastg[w] = _prev_alive(ir, alive, j, w)
                    zopen.pop(w, None)
                    xopen.pop(w, None)
                    if lastg[w] is not None:
                        rr = R[lastg[w]].get(w)
                        if len(ir[lastg[w]][1]) == 1 and rr == "Z":
                            zopen[w] = lastg[w]
                        if len(ir[lastg[w]][1]) == 1 and rr == "X":
                            xopen[w] = lastg[w]
                    else:
                        lastg.pop(w, None)
                    continue
                # h Z h -> rx
                if alive[i] and len(ir[i][1]) == 1 and R[i][w] == "Z":
                    k = _prev_alive(ir, alive, i, w)
                    if k is not None and ir[k][0] == "h" and j - k - 1 <= G:
                        t = zangle(ir[i])
                        alive[k] = alive[i] = False
                        ir[j] = ("rx", [w], t)
                        ch += 1
                        zopen.pop(w, None)
                        xopen[w] = j
                        lastg[w] = j
                        continue
            # open groups
            zopen.pop(w, None)
            xopen.pop(w, None)
            if role == "Z":
                zopen[w] = j
            elif role == "X":
                xopen[w] = j
            lastg[w] = j
            continue
        for w in qs:
            role = r.get(w)
            if role != "Z":
                zopen.pop(w, None)
            if role != "X":
                xopen.pop(w, None)
            lastg[w] = j
    return [g for g, a in zip(ir, alive) if a], ch


def _prev_alive(ir, alive, j, w):
    for k in range(j - 1, -1, -1):
        if alive[k] and w in [int(q) for q in ir[k][1]]:
            return k
    return None


_PM = {"I": np.eye(2, dtype=complex), "X": np.array([[0, 1], [1, 0]], complex),
       "Y": np.array([[0, -1j], [1j, 0]], complex), "Z": np.diag([1.0, -1.0]).astype(complex)}


_CX4 = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], complex)


def _conj_pauli(s):
    """CX(c,t) (s_c (x) s_t) CX(c,t) = sign * (u_c (x) v_t); returns (sign, 'uv')."""
    M = _CX4 @ np.kron(_PM[s[0]], _PM[s[1]]) @ _CX4
    for a in "IXYZ":
        for b in "IXYZ":
            P = np.kron(_PM[a], _PM[b])
            v = np.trace(P.conj().T @ M) / 4.0
            if abs(abs(v) - 1.0) < 1e-12:
                return (1.0 if v.real > 0 else -1.0), a + b
    raise ValueError("not a Pauli")


_CONJ = {a + b: _conj_pauli(a + b) for a in "IXYZ" for b in "IXYZ"}


_RY_PRE = np.array([[1, -1j], [-1j, 1]], complex) / math.sqrt(2.0)


_RY_POST = np.array([[1, 1j], [1j, 1]], complex) / math.sqrt(2.0)


def _rotations(g, c, t):
    """gate on wires within {c, t} -> list of (pauli 'ab' (c first), theta) with gate = phase * prod exp(-i theta/2 P),
    or ('x', 'ab') for a Pauli gate; None when the gate is not of that form."""
    nm, qs, p = g[0], [int(q) for q in g[1]], g[2]
    if len(qs) == 1:
        w = "Z" if nm in ("p", "rz") else ("Y" if nm == "ry" else ("X" if nm in ("rx", "x") else None))
        if w is None:
            return None
        s = w + "I" if qs[0] == c else "I" + w
        if nm == "x":
            return [("x", s)]
        return [(s, p)]
    if nm == "rzz":
        return [("ZZ", p)]
    if nm == "pr":
        st, th = p
        return [(st if qs[0] == c else st[::-1], th)]
    if nm in ("cp", "cz"):
        a = math.pi if nm == "cz" else p
        return [("ZI", a / 2.0), ("IZ", a / 2.0), ("ZZ", -a / 2.0)]
    return None


def _lower(s, th, c, t):
    """exp(-i th/2 P_s) as named gates on (c, t)."""
    if s[0] == "I" or s[1] == "I":
        w, q = (s[1], t) if s[0] == "I" else (s[0], c)
        return [({"Z": "rz", "Y": "ry", "X": "rx"}[w], [q], th)]
    if s == "ZZ":
        return [("rzz", [c, t], th)]
    return [("pr", [c, t], (s, th))]


def lower_pr(ir):
    out = []
    for g in ir:
        if g[0] != "pr":
            out.append(g)
            continue
        s, th = g[2]
        c, t = int(g[1][0]), int(g[1][1])
        out += _lower_gates(s, th, c, t)
    return out


def _lower_gates(s, th, c, t):
    pre, post = [], []
    for ch, q in ((s[0], c), (s[1], t)):
        if ch == "X":
            pre.append(("h", [q], None))
            post.append(("h", [q], None))
        elif ch == "Y":
            pre.append(("unitary", [q], _RY_PRE))
            post.append(("unitary", [q], _RY_POST))
    return pre + [("rzz", [c, t], th)] + post


def fold_pauli(ir):
    """cx(c,t) M cx(c,t) -> prod CX g CX: gates of M that commute with the CX (Z-role on c, X-role on t) stay,
    Pauli rotations on {c, t} are conjugated in place; taken when the two-qubit count falls."""
    n = len(ir)
    R = [roles(g) for g in ir]
    for i in range(n):
        g = ir[i]
        if g[0] != "cx":
            continue
        c, t = int(g[1][0]), int(g[1][1])
        conj = {}
        ok = False
        j = None
        for j in range(i + 1, n):
            h = ir[j]
            rj = R[j]
            if c not in rj and t not in rj:
                continue
            ha = [int(q) for q in h[1]]
            if h[0] == "cx" and ha == [c, t]:
                ok = True
                break
            if rj.get(c, "Z") == "Z" and rj.get(t, "X") == "X":
                continue
            if not set(ha) <= {c, t}:
                break
            rot = _rotations(h, c, t)
            if rot is None:
                break
            conj[j] = rot
        if not ok or not conj:
            continue
        old = 2 + sum(1 for k in conj if len(ir[k][1]) == 2)
        new_lists = {}
        new = 0
        for k, rot in conj.items():
            lst = []
            for s, th in rot:
                if s == "x":
                    sg, u = _CONJ[th]
                    for ch, q in ((u[0], c), (u[1], t)):
                        if ch == "X":
                            lst.append(("x", [q], None))
                        elif ch != "I":
                            raise ValueError("x conjugates to a non-X Pauli")
                    continue
                sg, u = _CONJ[s]
                if u[0] != "I" and u[1] != "I":
                    new += 1
                lst += _lower(u, th if sg > 0 else -th, c, t)
            new_lists[k] = lst
        if new >= old:
            continue
        res = []
        for k in range(n):
            if k == i or k == j:
                continue
            if k in new_lists:
                res.extend(new_lists[k])
            else:
                res.append(ir[k])
        return res, 1
    return ir, 0


def merge_const2(ir, G=6):
    """adjacent constant one-qubit gates (x, h, unitary) within G list positions -> one gate: nothing if the product
    is a multiple of 1, p(const) if diagonal, else one unitary."""
    ir = list(ir)
    n = len(ir)
    alive = [True] * n
    lastg = {}
    ch = 0
    for j in range(n):
        g = ir[j]
        qs = [int(q) for q in g[1]]
        if len(qs) == 1 and g[0] in CONST1:
            w = qs[0]
            i = lastg.get(w)
            if i is not None and alive[i] and ir[i][0] in CONST1 and j - i - 1 <= G:
                M = cmat(g) @ cmat(ir[i])
                alive[i] = False
                ch += 1
                if abs(M[0, 1]) < 1e-13 and abs(M[1, 0]) < 1e-13:
                    ph = M[1, 1] / M[0, 0]
                    if abs(ph - 1.0) < 1e-13:
                        alive[j] = False
                        lastg[w] = _prev_alive(ir, alive, j, w)
                        if lastg[w] is None:
                            del lastg[w]
                        continue
                    ir[j] = ("p", [w], float(np.angle(ph)))
                else:
                    ir[j] = ("unitary", [w], M)
        for w in qs:
            lastg[w] = j
    return [g for g, a in zip(ir, alive) if a], ch


def optimise3(ir, G=6):
    ir = norm_diag_unitary([g for g in ir])
    for outer in range(100):
        if outer:
            ir = lower_pr(ir)
        for _ in range(100):
            tot = 0
            ir, c = pass_2q(ir)
            tot += c
            while True:
                ir, c = fold_pauli(ir)
                if not c:
                    break
                tot += 1
            ir, c = merge_1q(ir, G)
            tot += c
            if not tot:
                break
        ir = lower_pr(ir)
        ir, c = merge_const2(ir, G)
        if not c:
            break
    return lower_pr(ir)


# ------------------------------------------------------------------ depth schedule (diagfold-004's scheduler)
def _asap_keys(ir, R):
    """commutation-aware ASAP in list order: integer layers for 2q gates, half layers for 1q gates."""
    n = len(ir)
    T = [0.0] * n
    on_wire, used = {}, {}
    for i, g in enumerate(ir):
        r = R[i]
        if not r:
            T[i] = -1.0
            continue
        lb = 0.0
        for w in r:
            for j in on_wire.get(w, ()):
                if T[j] > lb and not commute(r, R[j]):
                    lb = T[j]
        if g[0] in TWOQ and len(r) == 2:
            L = int(lb) + 1
            while any(L in used.get(w, ()) for w in r):
                L += 1
            T[i] = float(L)
            for w in r:
                used.setdefault(w, set()).add(L)
        else:
            T[i] = lb + 0.5 if lb == int(lb) else lb
        for w in r:
            on_wire.setdefault(w, []).append(i)
    return [(T[i], i) for i in range(n)]


def _preds(ir, R):
    """earlier gates on a shared wire that do not commute with the gate (the scan stops at an O-role gate,
    which itself precedes every earlier gate of that wire)."""
    n = len(ir)
    preds = [set() for _ in range(n)]
    on_wire = {}
    for v in range(n):
        rv = R[v]
        for w in rv:
            lst = on_wire.setdefault(w, [])
            for j in range(len(lst) - 1, -1, -1):
                u = lst[j]
                if not commute(R[u], rv):
                    preds[v].add(u)
                    if R[u][w] == "O":
                        break
            lst.append(v)
    return preds


def _list_keys(ir, R):
    """critical-path list scheduling: layer by layer, ready two-qubit gates by longest remaining chain."""
    n = len(ir)
    preds = _preds(ir, R)
    succs = [[] for _ in range(n)]
    for v in range(n):
        for u in preds[v]:
            succs[u].append(v)
    is2 = [ir[v][0] in TWOQ and len(R[v]) == 2 for v in range(n)]
    tail = [0] * n
    for v in range(n - 1, -1, -1):
        t = 0
        for s in succs[v]:
            if tail[s] > t:
                t = tail[s]
        tail[v] = t + (1 if is2[v] else 0)
    npred = [len(p) for p in preds]
    avail = [1] * n
    key = [None] * n
    ready1, ready2 = [], []
    for v in range(n):
        if npred[v] == 0:
            (ready2 if is2[v] else ready1).append(v)
    seq, done, L = 0, 0, 1

    def finish(v):
        for s in succs[v]:
            if avail[v] > avail[s]:
                avail[s] = avail[v]
            npred[s] -= 1
            if npred[s] == 0:
                (ready2 if is2[s] else ready1).append(s)

    while done < n:
        while ready1:
            u = ready1.pop()
            key[u] = (avail[u] - 0.5, seq)
            seq += 1
            done += 1
            finish(u)
        if done >= n:
            break
        if not ready2:
            return None
        cand = [v for v in ready2 if avail[v] <= L]
        if not cand:
            L = max(L, min(avail[v] for v in ready2))
            continue
        cand.sort(key=lambda v: (-tail[v], v))
        busy, placed = set(), []
        for v in cand:
            ws = list(R[v])
            if ws[0] in busy or ws[1] in busy:
                continue
            busy.update(ws)
            placed.append(v)
        ps = set(placed)
        ready2[:] = [v for v in ready2 if v not in ps]
        for v in placed:
            key[v] = (float(L), seq)
            seq += 1
            avail[v] = L + 1
            done += 1
        for v in placed:
            finish(v)
        L += 1
    return key


def _wire_seqs(R, key):
    order = sorted(range(len(R)), key=lambda i: key[i])
    seq = {}
    for i in order:
        for w in R[i]:
            seq.setdefault(w, []).append(i)
    return seq


def _inversions_commute(R, seq):
    """every pair of gates whose order on a wire differs from the input order must commute."""
    for w, s in seq.items():
        seen = []
        for v in s:
            k = bisect.bisect_right(seen, v)
            for u in seen[k:]:
                if not commute(R[u], R[v]):
                    return False
            bisect.insort(seen, v)
    return True


def _emit(ir, seq):
    """topological order of the per-wire sequences, smallest input position first."""
    n = len(ir)
    succ = [[] for _ in range(n)]
    indeg = [0] * n
    for s in seq.values():
        for a, b in zip(s, s[1:]):
            succ[a].append(b)
            indeg[b] += 1
    h = [i for i in range(n) if indeg[i] == 0]
    heapq.heapify(h)
    out = []
    while h:
        i = heapq.heappop(h)
        out.append(i)
        for j in succ[i]:
            indeg[j] -= 1
            if indeg[j] == 0:
                heapq.heappush(h, j)
    if len(out) != n:
        return None
    return [ir[i] for i in out]


def _reorder(ir, which):
    R = [roles(g) for g in ir]
    key = _list_keys(ir, R) if which == "list" else _asap_keys(ir, R)
    if key is None:
        return None
    seq = _wire_seqs(R, key)
    if not _inversions_commute(R, seq):
        return None
    return _emit(ir, seq)


def _same_multiset(a, b):
    def sig(g):
        return (g[0], tuple(int(q) for q in g[1]))
    if len(a) != len(b):
        return False
    ca, cb = {}, {}
    for g in a:
        ca[sig(g)] = ca.get(sig(g), 0) + 1
    for g in b:
        cb[sig(g)] = cb.get(sig(g), 0) + 1
    return ca == cb


def schedule(ir):
    ir = list(ir)
    best, bd = ir, depth2(ir)
    for which in ("list", "asap"):
        cur = ir
        for _ in range(2):
            a = _reorder(cur, which)
            if a is None:
                break
            rb = _reorder(a[::-1], which)
            if rb is None:
                break
            b = rb[::-1]
            for c in (a, b):
                d = depth2(c)
                if d < bd and _same_multiset(c, ir):
                    best, bd = c, d
            cur = b
    return best


def _key(ir):
    return (n2q(ir), depth2(ir), sum(1 for g in ir if len(g[1]) == 1))


def build(ctx):
    par = [(g[0], [int(q) for q in g[1]], g[2]) for g in ctx.parent_ir()]
    ir = [g for g in par if len(g[1]) > 0]
    ir = schedule(optimise3(ir))
    if _key(ir) < _key(par):
        return ir
    return par

"""F3 frameshare, first move: merge the recoupling frames of consecutive plaquettes at their shared corners.

SUMMARY: between two consecutive spin-network plaquettes P, Q the wrapper tail V_P^dag and head V_Q are fused: at every interior corner s that both plaquettes share (same three links a, b, c, same vertex bit v), the two 17-CX corner blocks (3-AND flag, corner-bit uncompute/compute, recoupling cry) become one 10-CX block S_v Z_w . CX(v,w) . UCRy_{abc->v}(r_Q^T r_P) . CX(v,w) . S_v^dag Z_w, with Q's corner-bit wires relabelled so that both plaquettes use the same corner wire w; unshared corners, gauge CZs and the inner circuits are the continued H3 gates unchanged.
WHY: on states with the scratch flags t1 = t2 = 0 each corner block equals ctrl_{abc}[Y (v,w)] ctrl_{abc}[r on v] with Y = CX(v->w).S_v Z_w the rccx(t2, v, cb) at t2 = 1 (identity at t2 = 0), so the P-tail/Q-head product at s is ctrl_{abc}[Y Rm Y] = S_v Z_w CX ctrl_{abc}(Rm) CX S_v^dag Z_w (the outer factors cancel at abc != 111), blocks on different corners act on disjoint targets with links only as controls and commute, and a reflection part Z_v of Rm equals Z_w on the input because Y must clear w there (w = abc AND v, the exactness of P's term circuit); a permutation of ancilla wires that are |0> at a term's start does not change the term.
DISCOVERY: rccx(t2, v, cb) is the identity at t2 = 0 and CX(v->cb).S_v Z_cb at t2 = 1, so a corner-bit uncompute, recoupling and recompute on the same wire needs no flag at all: two uncontrolled CX around a 3-controlled Ry (8 CX as a Gray-code UCRy on the three corner links) replace 34 CX per shared corner.
"""
FAMILY = "frameshare"
PARENT = "best"
KIND = "segment"
SEGMENTS = ["pair:plaq0,plaq1", "group:plaqs", "pair:*", "layer:HPD", "layer2:HPD"]
RULES = ["relphase_cancel", "compose_exact_on_invariant", "kron_disjoint_comm", "agree_on_reachable", "z_ry_z",
         "exp_conj_cx_yt", "walk_factors_comm", "exp_sum_commuting"]

import math

import numpy as np

PI = math.pi


# ------------------------------------------------------------------------------------------------ parsing
def _is_rccx(ir, i):
    """rccx macro of the H3 IR at position i: h t, p, cx(q1,t), p, cx(q0,t), p, cx(q1,t), p, h t -> (q0, q1, t)."""
    if i + 9 > len(ir):
        return None
    g = ir[i:i + 9]
    names = [x[0] for x in g]
    if names != ["h", "p", "cx", "p", "cx", "p", "cx", "p", "h"]:
        return None
    t = g[0][1][0]
    if g[8][1][0] != t or any(x[1][-1] != t for x in g):
        return None
    q1, q0 = g[2][1][0], g[4][1][0]
    if g[6][1][0] != q1:
        return None
    pv = [float(g[k][2]) for k in (1, 3, 5, 7)]
    if max(abs(pv[0] - PI / 4), abs(pv[1] + PI / 4), abs(pv[2] - PI / 4), abs(pv[3] + PI / 4)) > 1e-9:
        return None
    return (q0, q1, t)


def _parse_corner(ir, i):
    """One forward corner block starting at i: rccx(a,b,t1) rccx(t1,c,t2) [cz(t2,v)] [cry(t2,v)] rccx(t2,v,cb)
    rccx(t1,c,t2) rccx(a,b,t1).  Returns (dict, next index)."""
    r0 = _is_rccx(ir, i)
    r1 = _is_rccx(ir, i + 9)
    if r0 is None or r1 is None:
        raise ValueError(f"corner block not found at {i}")
    a, b, t1 = r0
    if r1[0] != t1:
        raise ValueError("corner block: second rccx does not read t1")
    c, t2 = r1[1], r1[2]
    j = i + 18
    kz = 0
    if ir[j][0] == "cz":
        kz = 1
        v = ir[j][1][1]
        if ir[j][1][0] != t2:
            raise ValueError("corner block: cz not on t2")
        j += 1
    alpha = 0.0
    if ir[j][0] == "ry":
        v = ir[j][1][0]
        g = ir[j:j + 4]
        if [x[0] for x in g] != ["ry", "cx", "ry", "cx"] or g[1][1] != [t2, v] or g[3][1] != [t2, v] or \
                abs(float(g[0][2]) + float(g[2][2])) > 1e-9:
            raise ValueError("corner block: cry pattern")
        alpha = float(g[0][2])
        j += 4
    r2 = _is_rccx(ir, j)
    if r2 is None or r2[0] != t2:
        raise ValueError("corner block: corner-bit rccx")
    v2, cb = r2[1], r2[2]
    if (kz or alpha) and v2 != v:
        raise ValueError("corner block: vertex wire")
    v = v2
    j += 9
    if _is_rccx(ir, j) != r1 or _is_rccx(ir, j + 9) != r0:
        raise ValueError("corner block: uncompute")
    j += 18
    # forward frame on v (controlled on abc):  Ry(2 alpha) . Z^kz   (cz first, then cry)
    return {"a": a, "b": b, "c": c, "v": v, "cb": cb, "t1": t1, "t2": t2, "kz": kz, "phi": 2.0 * alpha,
            "start": i, "stop": j}, j


def _check_tail_corner(ir, i, f):
    """The inverse of the forward block f at position i: rccx rccx rccx(cb) [cry(-phi)] [cz] rccx rccx."""
    r0, r1 = (f["a"], f["b"], f["t1"]), (f["t1"], f["c"], f["t2"])
    if _is_rccx(ir, i) != r0 or _is_rccx(ir, i + 9) != r1 or _is_rccx(ir, i + 18) != (f["t2"], f["v"], f["cb"]):
        raise ValueError(f"tail corner at {i}: compute part")
    j = i + 27
    if f["phi"] != 0.0:
        g = ir[j:j + 4]
        if [x[0] for x in g] != ["ry", "cx", "ry", "cx"] or g[1][1] != [f["t2"], f["v"]] or \
                abs(float(g[0][2]) - f["phi"] / 2) > 1e-9 and abs(float(g[0][2]) + f["phi"] / 2) > 1e-9:
            raise ValueError(f"tail corner at {i}: cry")
        j += 4
    if f["kz"]:
        if ir[j][0] != "cz" or ir[j][1] != [f["t2"], f["v"]]:
            raise ValueError(f"tail corner at {i}: cz")
        j += 1
    if _is_rccx(ir, j) != r1 or _is_rccx(ir, j + 9) != r0 or j + 18 != i + f["stop"] - f["start"]:
        raise ValueError(f"tail corner at {i}: uncompute part")


def _ry(phi):
    c, s = math.cos(phi / 2), math.sin(phi / 2)
    return np.array([[c, -s], [s, c]])


def _frame(blk):
    return _ry(blk["phi"]) @ np.diag([1.0, -1.0 if blk["kz"] else 1.0])


def _parse_plaq(ctx, name, ir):
    """Split a continued plaquette term IR into forward corner blocks, gauge, inner, mirrored tail."""
    P = int(name[4:])
    w = ctx.fenc_terms.spinnet_wrap.solve(ctx.Lx, P)
    blocks, i = [], 0
    for _s in w["interior"]:
        blk, i = _parse_corner(ir, i)
        blocks.append(blk)
    n_gauge = len(w["links"]) + int(w["const"])
    gauge = ir[i:i + n_gauge]
    if any(g[0] not in ("cz", "z", "p") for g in gauge):
        raise ValueError(f"{name}: gauge part not diagonal")
    head = i + n_gauge
    n = len(ir)
    # the tail is V_P^dag: the gauge gates reversed, then every corner block inverted, in reversed corner order
    tail = ir[n - head:]
    for k in range(n_gauge):
        if list(tail[k][1]) != list(gauge[n_gauge - 1 - k][1]) or tail[k][0] != gauge[n_gauge - 1 - k][0]:
            raise ValueError(f"{name}: tail gauge")
    for blk in blocks:
        _check_tail_corner(ir, n - blk["stop"], blk)
    sites = list(w["interior"])
    return {"name": name, "P": P, "sites": sites, "blocks": dict(zip(sites, blocks)), "head": head,
            "n": n, "ir": ir, "gauge_n": n_gauge, "w": w}


# ------------------------------------------------------------------------------------------------ emission
def _ucry3(ctrls, tgt, phi):
    """Ry(phi) on tgt iff all three ctrls are 1: Gray-code multiplexor, 8 cx + 8 ry."""
    gray = [k ^ (k >> 1) for k in range(8)]
    out = []
    for k in range(8):
        S = gray[k]
        th = phi / 8.0 * (-1) ** bin(S).count("1")
        out.append(("ry", [tgt], th))
        nxt = gray[(k + 1) % 8]
        bit = (S ^ nxt).bit_length() - 1
        out.append(("cx", [ctrls[bit], tgt], None))
    return out


def _merged(bp, bq):
    """Tail block of P at a shared corner followed by the head block of Q (same corner wire bp['cb'])."""
    v, w = bp["v"], bp["cb"]
    Rm = _frame(bq) @ _frame(bp).T                      # first undo P's frame, then Q's frame
    k = 1 if np.linalg.det(Rm) < 0 else 0
    M = Rm @ np.diag([1.0, -1.0]) if k else Rm
    phi = 2.0 * math.atan2(M[1, 0], M[0, 0])
    if np.abs(_ry(phi) - M).max() > 1e-12:
        raise ValueError("merged frame is not a rotation")
    out = [("p", [v], PI / 2)]
    if not k:
        out.append(("p", [w], PI))
    out.append(("cx", [v, w], None))
    out += _ucry3([bp["a"], bp["b"], bp["c"]], v, phi)
    out.append(("cx", [v, w], None))
    out.append(("p", [v], -PI / 2))
    out.append(("p", [w], PI))
    return out


def _relabel(ir, perm):
    return [(nm, [perm.get(q, q) for q in qs], p) for nm, qs, p in ir]


def build(ctx):
    nd = ctx.n_data
    cbw = [nd + k for k in range(4)]
    items = []
    for f in ctx.factors:
        ir = [(nm, list(qs), p) for nm, qs, p in ctx.term_ir(f["name"], f["theta"])]
        if f["kind"] == "plaq":
            items.append(("plaq", _parse_plaq(ctx, f["name"], ir)))
        else:
            items.append(("other", ir))
    out = []
    pending = None                                       # parsed plaquette whose tail is not emitted yet
    for kind, it in items:
        if kind != "plaq":
            if pending is not None:
                out += pending["ir"][pending["n"] - pending["head"]:]
                pending = None
            out += it
            continue
        Q = it
        shared = [] if pending is None else [s for s in Q["sites"] if s in pending["sites"]]
        if pending is not None and not shared:
            out += pending["ir"][pending["n"] - pending["head"]:]
            pending = None
        if pending is None:
            out += Q["ir"][:Q["n"] - Q["head"]]          # head + inner of Q
            pending = Q
            continue
        P = pending
        # relabel Q's corner-bit wires so that the shared corners use P's wires
        perm = {}
        for s in shared:
            perm[Q["blocks"][s]["cb"]] = P["blocks"][s]["cb"]
        src = [q for q in cbw if q not in perm]
        dst = [q for q in cbw if q not in perm.values()]
        if len(src) != len(dst):
            raise ValueError("corner wires")
        for a_, b_ in zip(src, dst):
            perm[a_] = b_
        if sorted(perm) != sorted(perm.values()) or any(q not in cbw for q in perm):
            raise ValueError("relabelling is not a permutation of the corner wires")
        qir = _relabel(Q["ir"], perm)
        Qp = dict(Q)
        Qp["ir"] = qir
        Qp["blocks"] = {s: dict(b, cb=perm.get(b["cb"], b["cb"])) for s, b in Q["blocks"].items()}
        for s in shared:
            bp, bq = P["blocks"][s], Qp["blocks"][s]
            if (bp["v"], frozenset((bp["a"], bp["b"], bp["c"]))) != (bq["v"], frozenset((bq["a"], bq["b"], bq["c"]))):
                raise ValueError(f"corner {s}: different links or vertex in {P['name']} and {Q['name']}")
        # middle: P's gauge^dag, P's unshared corner tails, merged shared corners, Q's unshared heads, Q's gauge
        pn, ph = P["n"], P["head"]
        ptail = P["ir"][pn - ph:]
        out += ptail[:P["gauge_n"]]
        for s in reversed(P["sites"]):
            if s in shared:
                continue
            b = P["blocks"][s]
            L = b["stop"] - b["start"]
            # the mirrored block occupies [pn - stop, pn - start) of P's ir
            out += P["ir"][pn - b["stop"]:pn - b["start"]]
            assert L > 0
        for s in shared:
            out += _merged(P["blocks"][s], Qp["blocks"][s])
        for s in Q["sites"]:
            if s in shared:
                continue
            b = Qp["blocks"][s]
            out += qir[b["start"]:b["stop"]]
        qh = Q["head"]
        out += qir[qh - Q["gauge_n"]:qh]
        out += qir[qh:Q["n"] - qh]                       # inner of Q
        pending = Qp
    if pending is not None:
        out += pending["ir"][pending["n"] - pending["head"]:]
    return out

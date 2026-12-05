"""Workstream HC, step HC3: trace checker of certificate level T (plan section 4).

A trace (`NNN-<slug>.trace.json` next to a program) lists rewrite steps that turn an adopted parent gate list into the
candidate.  `check(parent, candidate, steps)` replays them on the gate list, checks the side condition of every step
ON THE GATE LIST (no simulation), and requires the result to equal the candidate gate for gate (names and wires
equal, parameters to PARAM_TOL).  Each step is an instance of a rule proved in the vendored Lean files
(lean/Compress2x4/Peephole.lean in the bit model, for every register size and angle); the rule ids a step used are
returned so that the level file can cite them.  The checker shares no code with c2x4.peephole; `record_pp2` (the
recorder) does reuse c2x4's GF(2) synthesis to choose the CNOT runs, and its output is judged by `check` like any
proposer's trace.

Steps (indices refer to the gate list as it is when the step is applied, 0-based):
  {"op": "swap", "i": i}                 exchange gates i and i+1; they must commute by a rule below
  {"op": "cancel_cx", "i": i, "j": j}    remove the identical CX gates i < j; every gate strictly between them must
                                         commute with CX(c, t) by R1-R4 (rule C1 then removes the pair)
  {"op": "merge_1q", "i": i, "j": j}     gate j (rz, ry or p on one qubit) is merged into gate i (same name, same
                                         qubit, no gate strictly between touches that qubit); parameter i + parameter j
  {"op": "cx_resynth", "start": s, "stop": e, "new": [[c, t], ...]}
                                         gates s..e-1 are all CX; they are replaced by the listed CX gates on the same
                                         qubits; the two CNOT lists must be the same permutation of the 2^k basis labels
                                         of the k qubits involved (checked exhaustively; rule perm_eq_of_fun_eq)
Commutation rules (the peephole's, lean/Compress2x4/Peephole.lean; for two gates g, h):
  R1  disjoint wires;  R2  a diagonal gate (rz p cp cz rzz gphase) not acting on the target t of CX(c, t);
  R3  CX(c, t), CX(c', t') with c != t' and c' != t;  R4  x or rx on the target of CX(c, t);
  D   two diagonal gates (both diagonal in the computational basis).
"""
from __future__ import annotations

import json

import numpy as np

DIAG = frozenset({"rz", "p", "cp", "cz", "rzz", "gphase"})
XTYPE = frozenset({"x", "rx"})
MERGEABLE = frozenset({"rz", "ry", "p"})
PARAM_TOL = 1e-12
RULE_IDS = {"R1": "disjoint wires", "R2": "diagonal gate off the CX target", "R3": "CX / CX without conflict",
            "R4": "X-type gate on the CX target", "D": "two diagonal gates", "C1": "CX CX = 1",
            "M1": "same-axis one-qubit rotations add", "P1": "CNOT network determined by its permutation"}


class TraceError(Exception):
    """A step whose side condition fails, or a replay that does not end at the candidate."""


def _norm(ir) -> list:
    return [(str(g[0]), tuple(int(q) for q in g[1]), g[2] if len(g) > 2 else None) for g in ir]


def _cx_rule(g, c: int, t: int):
    """The rule by which gate g commutes with CX(c, t), or None."""
    nm, qs, _ = g
    if c not in qs and t not in qs:
        return "R1"
    if nm in DIAG and t not in qs:
        return "R2"
    if nm == "cx":
        c2, t2 = qs
        if c2 != t and t2 != c:
            return "R3"
        return None
    if nm in XTYPE and qs == (t,):
        return "R4"
    return None


def commute_rule(g, h):
    """The rule by which the two gates commute, or None (no rule applies; they may still commute, but not by proof)."""
    if not set(g[1]) & set(h[1]):
        return "R1"
    if g[0] in DIAG and h[0] in DIAG:
        return "D"
    if g[0] == "cx":
        return _cx_rule(h, *g[1])
    if h[0] == "cx":
        return _cx_rule(g, *h[1])
    return None


def _perm(run, qs) -> np.ndarray:
    pos = {q: i for i, q in enumerate(qs)}
    v = np.arange(1 << len(qs), dtype=np.int64)
    for c, t in run:
        v = v ^ (((v >> pos[c]) & 1) << pos[t])
    return v


def apply_step(cur: list, st: dict, k: int) -> list:
    """Apply step k to the gate list `cur` in place after checking its side condition; returns the rule ids used."""
    op = st.get("op")
    n = len(cur)
    if op == "swap":
        i = int(st["i"])
        if not 0 <= i < n - 1:
            raise TraceError(f"step {k} swap: index {i} outside 0..{n - 2}")
        r = commute_rule(cur[i], cur[i + 1])
        if r is None:
            raise TraceError(f"step {k} swap: gates {i} {cur[i][:2]} and {i + 1} {cur[i + 1][:2]} do not commute by "
                             "any rule")
        cur[i], cur[i + 1] = cur[i + 1], cur[i]
        return [r]
    if op == "cancel_cx":
        i, j = int(st["i"]), int(st["j"])
        if not 0 <= i < j < n:
            raise TraceError(f"step {k} cancel_cx: indices {i}, {j} not 0 <= i < j < {n}")
        if cur[i][0] != "cx" or cur[j][0] != "cx" or cur[i][1] != cur[j][1]:
            raise TraceError(f"step {k} cancel_cx: gates {i} {cur[i][:2]} and {j} {cur[j][:2]} are not the same CX")
        c, t = cur[i][1]
        used = {"C1"}
        for m in range(i + 1, j):
            r = _cx_rule(cur[m], c, t)
            if r is None:
                raise TraceError(f"step {k} cancel_cx: gate {m} {cur[m][:2]} between them does not commute with "
                                 f"CX({c}, {t})")
            used.add(r)
        del cur[j]
        del cur[i]
        return sorted(used)
    if op == "merge_1q":
        i, j = int(st["i"]), int(st["j"])
        if not 0 <= i < j < n:
            raise TraceError(f"step {k} merge_1q: indices {i}, {j} not 0 <= i < j < {n}")
        a, b = cur[i], cur[j]
        if a[0] != b[0] or a[0] not in MERGEABLE or len(a[1]) != 1 or a[1] != b[1]:
            raise TraceError(f"step {k} merge_1q: gates {a[:2]} and {b[:2]} are not the same one-qubit rotation axis "
                             "on the same qubit")
        q = a[1][0]
        for m in range(i + 1, j):
            if q in cur[m][1]:
                raise TraceError(f"step {k} merge_1q: gate {m} {cur[m][:2]} between them acts on qubit {q}")
        cur[i] = (a[0], a[1], float(a[2]) + float(b[2]))
        del cur[j]
        return ["M1"]
    if op == "cx_resynth":
        s, e = int(st["start"]), int(st["stop"])
        if not 0 <= s < e <= n:
            raise TraceError(f"step {k} cx_resynth: range {s}..{e} outside the list of {n} gates")
        old = cur[s:e]
        if any(g[0] != "cx" for g in old):
            raise TraceError(f"step {k} cx_resynth: gates {s}..{e - 1} are not all CX")
        new = [(int(c), int(t)) for c, t in st["new"]]
        qs = sorted({q for g in old for q in g[1]})
        if any(c == t or c not in qs or t not in qs for c, t in new):
            raise TraceError(f"step {k} cx_resynth: a new CX acts outside the qubits {qs} of the run or on one qubit")
        if len(qs) > 20:
            raise TraceError(f"step {k} cx_resynth: {len(qs)} qubits, too many for the exhaustive check")
        if not np.array_equal(_perm([g[1] for g in old], qs), _perm(new, qs)):
            raise TraceError(f"step {k} cx_resynth: the new CNOT list is another permutation of the basis labels")
        cur[s:e] = [("cx", ct, None) for ct in new]
        return ["P1"]
    raise TraceError(f"step {k}: unknown op {op!r}")


def check(parent, candidate, steps) -> dict:
    """Replay `steps` on `parent`; PASS iff every side condition holds and the result is `candidate` gate for gate."""
    cur = _norm(parent)
    cand = _norm(candidate)
    rules = {}
    try:
        for k, st in enumerate(steps):
            for r in apply_step(cur, st, k):
                rules[r] = rules.get(r, 0) + 1
    except TraceError as e:
        return {"accepted": False, "reason": str(e), "n_steps": len(steps), "rules_used": rules}
    if len(cur) != len(cand):
        return {"accepted": False, "reason": f"replay has {len(cur)} gates, candidate {len(cand)}",
                "n_steps": len(steps), "rules_used": rules}
    dmax = 0.0
    for m, (a, b) in enumerate(zip(cur, cand)):
        if a[0] != b[0] or a[1] != b[1] or ((a[2] is None) != (b[2] is None)):
            return {"accepted": False, "reason": f"gate {m}: replay {a[:2]} vs candidate {b[:2]}",
                    "n_steps": len(steps), "rules_used": rules}
        if a[2] is not None:
            pa, pb = np.asarray(a[2]), np.asarray(b[2])
            if pa.shape != pb.shape:
                return {"accepted": False, "reason": f"gate {m}: parameter shapes {pa.shape} vs {pb.shape}",
                        "n_steps": len(steps), "rules_used": rules}
            dmax = max(dmax, float(np.max(np.abs(pa - pb))) if pa.size else 0.0)
    if dmax > PARAM_TOL:
        return {"accepted": False, "reason": f"parameters differ by {dmax:.3e} > {PARAM_TOL}", "n_steps": len(steps),
                "rules_used": rules, "max_param_diff": dmax}
    return {"accepted": True, "reason": "ok", "n_steps": len(steps), "rules_used": rules, "max_param_diff": dmax,
            "n_gates_parent": len(_norm(parent)), "n_gates_candidate": len(cand)}


def load(path) -> list:
    with open(path) as fh:
        d = json.load(fh)
    return d["steps"] if isinstance(d, dict) else d


# ------------------------------------------------------------------------------------------------ recorder (pp2)
def _rec_optimise(cur: list, steps: list, rounds: int = 6):
    """Steps of c2x4.peephole.optimise (merge_1q, then one cancel_cx sweep, up to `rounds` times), on `cur` in place."""
    for _ in range(rounds):
        # merge_1q: a gate merges into the last gate on its qubit when both are the same mergeable one-qubit gate
        i = 0
        last = {}
        while i < len(cur):
            nm, qs, _p = cur[i]
            if nm in MERGEABLE and len(qs) == 1:
                k = last.get(qs[0])
                if k is not None and cur[k][0] == nm and cur[k][1] == qs:
                    st = {"op": "merge_1q", "i": k, "j": i}
                    apply_step(cur, st, len(steps))
                    steps.append(st)
                    continue                                  # cur[i] is now the next gate
            for q in qs:
                last[q] = i
            i += 1
        # cancel_cx: one left-to-right sweep with a window of 400 commuting gates (c2x4.peephole.cancel_cx)
        removed = 0
        ids = list(range(len(cur)))
        alive = [True] * len(cur)
        pairs = []
        snap = list(cur)
        for i, gi in enumerate(snap):
            if not alive[i] or gi[0] != "cx":
                continue
            c, t = gi[1]
            nsteps = 0
            for j in range(i + 1, len(snap)):
                if not alive[j]:
                    continue
                gj = snap[j]
                if gj[0] == "cx" and gj[1] == (c, t):
                    alive[i] = alive[j] = False
                    pairs.append((i, j))
                    break
                if _cx_rule(gj, c, t) is None:
                    break
                nsteps += 1
                if nsteps > 400:
                    break
        for i, j in pairs:
            pi, pj = ids.index(i), ids.index(j)
            st = {"op": "cancel_cx", "i": pi, "j": pj}
            apply_step(cur, st, len(steps))
            steps.append(st)
            del ids[pj]
            del ids[pi]
            removed += 1
        if removed == 0:
            break


def _rec_resynth(cur: list, steps: list, min_len: int = 3):
    """Steps of c2x4.peephole.resynth_cx_runs: every maximal CX run of length >= min_len replaced by the shorter of
    the two Gaussian-elimination circuits of c2x4 (used read-only to choose; the checker verifies)."""
    from c2x4 import peephole as PH                                # read-only (h_circuits._c2x4 sets the path)
    i = 0
    while i < len(cur):
        if cur[i][0] != "cx":
            i += 1
            continue
        j = i
        while j < len(cur) and cur[j][0] == "cx":
            j += 1
        run = [("cx", list(g[1]), None) for g in cur[i:j]]
        best = None
        if len(run) >= min_len:
            qs = sorted({q for _g, qq, _p in run for q in qq})
            A = PH._cx_matrix(run, qs)
            c1 = PH._synth_gauss(A, qs)
            if c1 is not None and len(c1) < len(run):
                best = c1
            c2 = PH._synth_gauss(A.T.copy(), qs)
            if c2 is not None:
                c2 = [("cx", [t, c], None) for _nm, (c, t), _p in reversed(c2)]
                if len(c2) < len(best if best is not None else run):
                    best = c2
        if best is not None:
            st = {"op": "cx_resynth", "start": i, "stop": j, "new": [list(g[1]) for g in best]}
            apply_step(cur, st, len(steps))
            steps.append(st)
            j = i + len(best)
        i = j


def record_pp2(ir) -> tuple:
    """(finished gate list, steps) of the finishing pass pp2 = optimise, resynth_cx_runs, optimise
    (c2x4.family.finish with peephole 'pp2')."""
    cur = _norm(ir)
    steps = []
    _rec_optimise(cur, steps)
    _rec_resynth(cur, steps)
    _rec_optimise(cur, steps)
    return cur, steps

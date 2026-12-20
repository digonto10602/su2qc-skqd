"""HC10: replay of the level-T trace results/hc/trace/pp2_dupflux_2x3_HPD.trace.json with the TESTER's own checker.

Own checker (no import of src/hc_trace.py): commutation rules R1-R4 / D re-implemented here and each rule class is
verified numerically on dense 3-4 qubit matrices first; steps cancel_cx and cx_resynth (the only ops in the file) are
replayed with their side conditions; the replay must equal the candidate gate for gate.  Then a PHYSICAL cross-check
(independent of the rules): parent and candidate are run by Aer on seeded random full-register states (20 qubits, no
codeword restriction) and must agree up to one global phase.  Planted faults: an illegal swap put in front of the steps,
and a dropped step, must both be rejected.
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p6_lib as P                                                  # noqa: E402

TRACE = os.path.join(P.STUDY, "results", "hc", "trace", "pp2_dupflux_2x3_HPD.trace.json")
SELF = os.path.join(P.STUDY, "results", "hc", "trace", "selfcheck.json")
DIAG = {"rz", "p", "cp", "cz", "rzz", "gphase"}


# ---------------------------------------------------------------- own rules
def by_rule_cx(g, c, t):
    nm, qs, _ = g
    if c not in qs and t not in qs:
        return "R1"
    if nm in DIAG and t not in qs:
        return "R2"
    if nm == "cx":
        if qs[0] != t and qs[1] != c:
            return "R3"
        return None
    if nm in ("x", "rx") and qs == (t,):
        return "R4"
    return None


def norm(ir):
    return [(n, tuple(int(q) for q in qs), (None if p is None else (np.asarray(p) if hasattr(p, "shape") else p)))
            for n, qs, p in ir]


def perm(run, qs):
    pos = {q: i for i, q in enumerate(qs)}
    out = []
    for v in range(1 << len(qs)):
        x = v
        for c, t in run:
            if (x >> pos[c]) & 1:
                x ^= 1 << pos[t]
        out.append(x)
    return out


def replay(parent, steps):
    cur = norm(parent)
    used = {}
    for k, st in enumerate(steps):
        op = st["op"]
        if op == "cancel_cx":
            i, j = st["i"], st["j"]
            assert 0 <= i < j < len(cur), (k, "index")
            gi, gj = cur[i], cur[j]
            if not (gi[0] == "cx" and gj[0] == "cx" and gi[1] == gj[1]):
                raise ValueError(f"step {k}: not the same CX")
            c, t = gi[1]
            for m in range(i + 1, j):
                r = by_rule_cx(cur[m], c, t)
                if r is None:
                    raise ValueError(f"step {k}: gate {m} {cur[m][:2]} blocks the cancellation")
                used[r] = used.get(r, 0) + 1
            del cur[j]
            del cur[i]
            used["C1"] = used.get("C1", 0) + 1
        elif op == "cx_resynth":
            s, e = st["start"], st["stop"]
            old = cur[s:e]
            if any(g[0] != "cx" for g in old):
                raise ValueError(f"step {k}: not all CX")
            qs = sorted({q for g in old for q in g[1]})
            new = [(int(c), int(t)) for c, t in st["new"]]
            if any(c == t or c not in qs or t not in qs for c, t in new):
                raise ValueError(f"step {k}: new gate outside the run's qubits")
            if perm([g[1] for g in old], qs) != perm(new, qs):
                raise ValueError(f"step {k}: different permutation of the 2^{len(qs)} labels")
            cur[s:e] = [("cx", ct, None) for ct in new]
            used["P1"] = used.get("P1", 0) + 1
        else:
            raise ValueError(f"step {k}: op {op!r} not implemented by the tester's checker")
    return cur, used


def equal(cur, cand, tol=1e-12):
    if len(cur) != len(cand):
        return False, f"{len(cur)} gates vs {len(cand)}"
    dmax = 0.0
    for m, (a, b) in enumerate(zip(cur, cand)):
        if a[0] != b[0] or a[1] != b[1] or ((a[2] is None) != (b[2] is None)):
            return False, f"gate {m}: {a[:2]} vs {b[:2]}"
        if a[2] is not None:
            dmax = max(dmax, float(np.max(np.abs(np.asarray(a[2]) - np.asarray(b[2])))))
    return dmax <= tol, f"max parameter difference {dmax:.2e}"


# ---------------------------------------------------------------- numeric validation of the rule classes
def mat(name, par=None):
    I = np.eye(2, dtype=complex)
    X = np.array([[0, 1], [1, 0]], complex)
    Z = np.diag([1, -1]).astype(complex)
    return {"x": X, "rx": np.cos(par / 2) * I - 1j * np.sin(par / 2) * X if par is not None else None,
            "rz": np.diag([np.exp(-0.5j * par), np.exp(0.5j * par)]) if par is not None else None,
            "p": np.diag([1, np.exp(1j * par)]) if par is not None else None}[name]


def embed(n, ops):
    """ops: list of (matrix, [qubits]) applied as a tensor product on n qubits (little-endian), 1q or 2q matrices."""
    dim = 1 << n
    U = np.eye(dim, dtype=complex)
    for M, qs in ops:
        full = np.zeros((dim, dim), complex)
        k = len(qs)
        for col in range(dim):
            sub = sum(((col >> q) & 1) << i for i, q in enumerate(qs))
            for r in range(1 << k):
                row = col
                for i, q in enumerate(qs):
                    row = (row & ~(1 << q)) | (((r >> i) & 1) << q)
                full[row, col] += M[r, sub]
        U = full @ U
    return U


CX2 = np.array([[1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 0, 1 - 1]], complex)   # control = low bit


def cxm(c, t, n):
    d = 1 << n
    U = np.zeros((d, d), complex)
    for v in range(d):
        U[v ^ (((v >> c) & 1) << t), v] = 1
    return U


def gate_matrix(g, n):
    nm, qs, par = g
    if nm == "cx":
        return cxm(qs[0], qs[1], n)
    if nm in ("rz", "p", "x", "rx"):
        return embed(n, [(mat(nm, par), [qs[0]])])
    if nm == "cz":
        d = np.diag([1, 1, 1, -1]).astype(complex)
        return embed(n, [(d, [qs[0], qs[1]])])
    if nm == "rzz":
        d = np.diag([np.exp(-0.5j * par), np.exp(0.5j * par), np.exp(0.5j * par), np.exp(-0.5j * par)])
        return embed(n, [(d, [qs[0], qs[1]])])
    if nm == "cp":
        d = np.diag([1, 1, 1, np.exp(1j * par)])
        return embed(n, [(d, [qs[0], qs[1]])])
    raise ValueError(nm)


def validate_rules(rng):
    """For every ordered gate-name pair appearing in the trace window and every qubit placement on 4 qubits: if the
    rule says 'commutes with CX(c,t)', the dense matrices commute (to 1e-14).  Returns counts."""
    names1 = ["rz", "p", "x", "rx"]
    gates = []
    for q in range(4):
        for nm in names1:
            gates.append((nm, (q,), float(rng.uniform(-3, 3))))
    for a, b in itertools.permutations(range(4), 2):
        gates.append(("cx", (a, b), None))
        gates.append(("cz", (a, b), None))
        gates.append(("rzz", (a, b), float(rng.uniform(-3, 3))))
        gates.append(("cp", (a, b), float(rng.uniform(-3, 3))))
    checked = bad = 0
    ruled_out_but_commute = 0
    for (c, t) in itertools.permutations(range(4), 2):
        CXm = cxm(c, t, 4)
        for g in gates:
            r = by_rule_cx(g, c, t)
            G = gate_matrix(g, 4)
            comm = np.abs(G @ CXm - CXm @ G).max() < 1e-13
            if r is not None:
                checked += 1
                bad += int(not comm)
            else:
                ruled_out_but_commute += int(comm)
    return {"rule_claims_checked": checked, "rule_claims_false": bad, "no_rule_but_commute_anyway": ruled_out_but_commute}


# ---------------------------------------------------------------- physical cross-check
def run_with_state(ir, n, psi0, threads):
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    qc = P.to_qiskit(ir, n)
    pre = QuantumCircuit(n)
    pre.set_statevector(psi0)
    pre.compose(qc, inplace=True)
    pre.save_statevector()
    sim = AerSimulator(method="statevector", precision="double", max_parallel_threads=threads)
    res = sim.run(pre, shots=1).result()
    return np.asarray(res.data(0)["statevector"].data)


def main():
    t0 = time.time()
    tr = json.load(open(TRACE))
    sc = json.load(open(SELF))
    steps = tr["steps"]
    rng = np.random.default_rng(61229000)
    rules = validate_rules(rng)
    # parent = H3 dupflux 2x3 HPD layer, unfinished, seed/angles from the HC3 record (read as data)
    import h_circuits as HC
    b = HC.get_builder("dupflux", 3)
    parent = []
    for nm, th in zip(sc["layer"], sc["angles"]):
        parent += b.term_ir(nm, float(th))
    candidate = b.finish(parent)
    cur, used = replay(parent, steps)
    ok_eq, msg = equal(cur, norm(candidate))
    # planted faults
    P0 = norm(parent)
    bad_pair = next(i for i in range(len(P0) - 1)
                    if P0[i][0] == P0[i + 1][0] == "cx" and (P0[i][1][0] == P0[i + 1][1][1] or P0[i][1][1] == P0[i + 1][1][0]))
    # the illegal swap: the checker's step set has no 'swap' op, so plant by exchanging the two gates in the PARENT
    # of the replay (the steps were recorded for the other order) -> either a side condition fails or the result differs
    swapped = list(P0)
    swapped[bad_pair], swapped[bad_pair + 1] = swapped[bad_pair + 1], swapped[bad_pair]
    try:
        cur2, _ = replay(swapped, steps)
        ok2, msg2 = equal(cur2, norm(candidate))
        planted1 = {"rejected": not ok2, "how": "replay ended elsewhere than the candidate: " + msg2}
    except ValueError as e:
        planted1 = {"rejected": True, "how": str(e)[:160]}
    try:
        cur3, _ = replay(parent, steps[:-1])
        ok3, msg3 = equal(cur3, norm(candidate))
        planted2 = {"rejected": not ok3, "how": "last step dropped: " + msg3}
    except ValueError as e:
        planted2 = {"rejected": True, "how": str(e)[:160]}
    # physical cross-check: parent vs candidate on random full-register states (all 2^20 strings, not only codewords)
    n = 20
    phys = []
    for k in range(2):
        r = np.random.default_rng(61229100 + k)
        psi0 = r.normal(size=2 ** n) + 1j * r.normal(size=2 ** n)
        psi0 /= np.linalg.norm(psi0)
        a = run_with_state(P.parse_ir(parent), n, psi0, 7)
        c = run_with_state(P.parse_ir(candidate), n, psi0, 7)
        ph = np.angle(np.vdot(c, a))
        phys.append({"seed": 61229100 + k, "l2_distance_after_one_global_phase": float(np.linalg.norm(a - c * np.exp(1j * ph))),
                     "phase": float(ph)})
    gh = lambda ir: {k: sum(1 for g in ir if g[0] == k) for k in sorted({g[0] for g in ir})}
    out = {"provenance": P.provenance(phase="trace", trace_file=os.path.relpath(TRACE, P.STUDY)),
           "trace": {"n_steps": len(steps), "ops": {o: sum(1 for s in steps if s["op"] == o) for o in {s["op"] for s in steps}},
                     "adopted_level_T_traces_found_in_compress_h": 0,
                     "note": "no adopted entry of the archive has certificate level T (53 of 53 are N) and no program has a .trace.json; "
                             "the only level-T trace on disk is the HC3 recording of the baseline finishing pass pp2 (dupflux 2x3 HPD layer)"},
           "own_checker": {"replay_accepted": bool(ok_eq), "equality": msg, "rules_used": used,
                           "parent_gates": len(parent), "candidate_gates": len(candidate), "replay_gates": len(cur),
                           "parent_n_2q": sum(1 for g in parent if len(g[1]) == 2),
                           "candidate_n_2q": sum(1 for g in candidate if len(g[1]) == 2),
                           "parent_hist": gh(parent), "candidate_hist": gh(candidate)},
           "rule_validation_dense_4_qubits": rules, "planted_illegal_swap_in_parent": planted1,
           "planted_dropped_step": planted2, "physical_crosscheck_random_full_register_20q": phys,
           "status": "PASS" if (ok_eq and rules["rule_claims_false"] == 0 and planted1["rejected"] and planted2["rejected"]
                                 and max(p["l2_distance_after_one_global_phase"] for p in phys) < 1e-10) else "FAIL",
           "wall_s": time.time() - t0}
    P.dump(out, os.path.join(HERE, "p6_trace.json"))
    print(json.dumps({k: out[k] for k in ("own_checker", "rule_validation_dense_4_qubits", "planted_illegal_swap_in_parent",
                                          "planted_dropped_step", "physical_crosscheck_random_full_register_20q", "status")}, indent=1, default=str)[:3000])


if __name__ == "__main__":
    main()

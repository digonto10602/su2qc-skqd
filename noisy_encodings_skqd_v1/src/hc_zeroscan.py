"""Workstream HC: where the raw H3 term circuits change their gate list (plan Amendment A1.0 finding 1, A1.1).

Two diagnostics of the raw builder output (h_circuits.get_builder(...).term_ir), read only:
  scan(enc, Lx)     the skeleton of every term at the special angles SCAN_ANGLES against an ordinary angle (0.37);
  windows(enc, Lx)  for every term whose skeleton differs at 0: the threshold theta* by bisection on a log scale
                    between 1e-14 and 1e-2 to a factor 1.05 (both signs), the windows just above pi and 2 pi (same
                    bisection, upper side only), and the gate counts at 0, just below theta*, at pi and at 2 pi.
The algorithm is the one of the planner probe results/hc/probe/p1_zero.py (bisection constants, angles and recorded
fields), so its numbers are reproduced, not copied: the self-test (done-check (i-b)) compares them with
results/hc/probe/p1_zero_2x3.json and p1_zero_2x4.json, and HC2's scripts/hc_structure.py reports them for every
builder.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import hc_units as U                                              # noqa: E402

ORDINARY = 0.37
SCAN_ANGLES = (0.0, 1e-14, 1e-12, 1e-10, -1e-10, 1e-8, 1e-5, 1e-3, 1e-2, np.pi, -np.pi, 2 * np.pi, 4 * np.pi)
BISECT_LO, BISECT_HI, BISECT_FACTOR = 1e-14, 1e-2, 1.05          # p1_zero.py
WINDOW_LO = 1e-16                                                # p1_zero.py (windows above pi and 2 pi)


def _skel(ir):
    return [(g[0], tuple(g[1])) for g in ir]


def _n2q(ir):
    import h_circuits as HC
    return HC.n2q(ir)


def _is_subseq(small, big):
    it = iter(range(len(big)))
    idx = []
    for s in small:
        for j in it:
            if big[j] == s:
                idx.append(j)
                break
        else:
            return None
    return idx


def scan(enc, Lx) -> list:
    import h_circuits as HC
    b = HC.get_builder(enc, Lx)
    rows = []
    for nm in U.term_names(Lx):
        ref = b.term_ir(nm, ORDINARY)
        diff = []
        for th in SCAN_ANGLES:
            ir = b.term_ir(nm, float(th))
            if _skel(ir) != _skel(ref):
                diff.append({"theta": float(th), "n_gates": len(ir), "n_2q": _n2q(ir)})
        rows.append({"encoding": enc, "lattice": f"2x{Lx}", "term": nm, "generic_theta": ORDINARY,
                     "generic_n_gates": len(ref), "generic_n_2q": _n2q(ref), "skeleton_differs_at": diff})
    return rows


def windows(enc, Lx) -> list:
    import h_circuits as HC
    b = HC.get_builder(enc, Lx)
    rows = []
    for nm in U.term_names(Lx):
        ref = b.term_ir(nm, ORDINARY)
        sref = _skel(ref)

        def same(th):
            return _skel(b.term_ir(nm, th)) == sref

        row = {"term": nm, "n_gates": len(ref), "n_2q": _n2q(ref)}
        if same(0.0):
            row["changes_at_zero"] = False
            rows.append(row)
            continue
        row["changes_at_zero"] = True
        for sgn in (1.0, -1.0):
            lo, hi = BISECT_LO, BISECT_HI
            if same(sgn * lo) or not same(sgn * hi):
                raise RuntimeError(f"{enc} 2x{Lx} {nm}: bisection bracket [{lo}, {hi}] does not straddle a change")
            while hi / lo > BISECT_FACTOR:
                mid = math.sqrt(lo * hi)
                if same(sgn * mid):
                    hi = mid
                else:
                    lo = mid
            row["theta_star_pos" if sgn > 0 else "theta_star_neg"] = [lo, hi]
        for name, c in (("pi", math.pi), ("2pi", 2 * math.pi)):
            if same(c):
                row[f"changes_at_{name}"] = False
                continue
            row[f"changes_at_{name}"] = True
            lo, hi = WINDOW_LO, BISECT_HI
            if same(c + lo):
                row[f"window_{name}"] = "only the exact float"
                continue
            while hi / lo > BISECT_FACTOR:
                mid = math.sqrt(lo * hi)
                if same(c + mid):
                    hi = mid
                else:
                    lo = mid
            row[f"window_{name}"] = [lo, hi]
        ts = row["theta_star_pos"][0]
        for tag, th in (("zero", 0.0), ("below_star", ts * 0.9), ("pi", math.pi), ("2pi", 2 * math.pi)):
            ir = b.term_ir(nm, th)
            idx = _is_subseq(_skel(ir), sref)
            row[f"at_{tag}"] = {"theta": th, "n_gates": len(ir), "n_2q": _n2q(ir),
                                "subsequence_of_generic": idx is not None}
        rows.append(row)
    return rows


COMPARED = ("n_gates", "n_2q", "changes_at_zero", "theta_star_pos", "theta_star_neg", "changes_at_pi", "window_pi",
            "changes_at_2pi", "window_2pi")
COMPARED_AT = ("theta", "n_gates", "n_2q", "subsequence_of_generic")


def compare(mine: list, probe: list) -> list:
    """Mismatches between windows() rows and the probe's rows (same term order and names, every COMPARED field
    equal; floats to a relative 1e-12)."""
    def eq(a, b):
        if isinstance(a, float) or isinstance(b, float):
            return isinstance(a, (int, float)) and isinstance(b, (int, float)) and \
                abs(a - b) <= 1e-12 * max(abs(a), abs(b), 1e-300)
        if isinstance(a, list) and isinstance(b, list):
            return len(a) == len(b) and all(eq(x, y) for x, y in zip(a, b))
        return a == b

    bad = []
    if [r["term"] for r in mine] != [r["term"] for r in probe]:
        return [{"what": "term list", "mine": [r["term"] for r in mine], "probe": [r["term"] for r in probe]}]
    for m, p in zip(mine, probe):
        for k in COMPARED:
            if (k in m) != (k in p) or (k in m and not eq(m[k], p[k])):
                bad.append({"term": m["term"], "field": k, "mine": m.get(k), "probe": p.get(k)})
        for tag in ("zero", "below_star", "pi", "2pi"):
            a, b = m.get(f"at_{tag}"), p.get(f"at_{tag}")
            if (a is None) != (b is None):
                bad.append({"term": m["term"], "field": f"at_{tag}", "mine": a, "probe": b})
            elif a is not None:
                for k in COMPARED_AT:
                    if not eq(a.get(k), b.get(k)):
                        bad.append({"term": m["term"], "field": f"at_{tag}.{k}", "mine": a.get(k), "probe": b.get(k)})
    return bad

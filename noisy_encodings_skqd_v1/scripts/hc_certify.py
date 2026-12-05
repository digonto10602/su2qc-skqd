"""Workstream HC, step HC2: minimum-support certificates of the baseline (H3) multiplexors (plan section 1 item 2,
section 7 row HC2).

  python scripts/hc_certify.py [--lattices 3 4] [--encodings dupflux spinnet] [--solve] [--time-limit T]

For every term circuit of the H3 baseline (h_circuits.get_builder(enc, Lx).term_ir at one ordinary angle; the
multiplexor tables of the angle-linear synthesis are theta-free, 2x4_compression_using_ai_v1/scripts/certify_family.py)
the walk-form multiplexors are collected with the same hooks certify_family.py uses (linsynth.lin_two_level,
linsynth.sw_two_level, sparsemux.sw_two_level called with a `stats` list), and for every one with a reduced angle
table the minimum Walsh support is read from c2x4.certify.cached_min_walsh_support (the mixed-integer program of the
genie study, manual section 3f; numerical, solver trusted, not Lean).

MILP results: by default only READ from the genie study's cache (the key formula of c2x4.certify.cached_min_walsh_support;
every read is confirmed by h_circuits' cache counters); a table not in that cache is reported as `not_in_study_cache`
and NOT solved.  --solve solves the misses (into h_circuits' private cache, never into the study).  The time limit of
the reference certificate file of the family's archive (data/cert_<label>_operator.json of the lattice) is used, so
that the keys are those of the genie study's run.

The rows are compared with that certificate file (term, proposal, multiplexor index, support used, lower bound).
Spin-network: the same hooks are installed while its terms are built; the number of multiplexors they capture is
reported (no number is assumed).

Writes results/hc/certify/baseline.json.  Run on one core: OMP_NUM_THREADS=1 taskset -c <core> python ...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_common as C                                             # noqa: E402
import hc_units as U                                              # noqa: E402

OUT = pathlib.Path(C.RESULTS) / "certify" / "baseline.json"
THETA = 0.37                                                     # an ordinary angle (tables are theta-free)


class Hooks:
    """certify_family.py's collection hooks, installed on the c2x4 module attributes and removed again."""

    def __init__(self):
        import h_circuits as HC
        c = HC._c2x4()                                           # imports c2x4 read-only, redirects its cache
        from c2x4 import linsynth, sparsemux
        self.targets = [(linsynth, "lin_two_level"), (linsynth, "sw_two_level"), (sparsemux, "sw_two_level")]
        self.orig = {}
        self.collect = []
        self.c = c

    def _wrap(self, fn):
        def g(*a, stats=None, **kw):
            st = [] if stats is None else stats
            n0 = len(st)
            out = fn(*a, stats=st, **kw)
            self.collect.extend(st[n0:])
            return out
        return g

    def __enter__(self):
        for mod, nm in self.targets:
            self.orig[(mod, nm)] = getattr(mod, nm)
            setattr(mod, nm, self._wrap(getattr(mod, nm)))
        return self

    def __exit__(self, *exc):
        for (mod, nm), f in self.orig.items():
            setattr(mod, nm, f)
        return False


def study_key(m, fidx, fval, time_limit, M_theta) -> str:
    """The cache key of c2x4.certify.cached_min_walsh_support (same bytes in the same order)."""
    fidx = np.asarray(fidx, dtype=np.int64)
    fval = np.asarray(fval, dtype=np.float64)
    return hashlib.sha256(np.int64(m).tobytes() + fidx.tobytes() + fval.tobytes() +
                          np.float64(time_limit).tobytes() + np.float64(M_theta).tobytes()).hexdigest()


def reference_file(c, Lx: int, label: str):
    p = os.path.join(c["env"].lattice_data(Lx), f"cert_{label}_operator.json")
    return p if os.path.exists(p) else None


def certify_dupflux(Lx: int, solve: bool, time_limit) -> dict:
    import h_circuits as HC
    b = HC.get_builder("dupflux", Lx)
    hooks = Hooks()
    c = hooks.c
    ref_path = reference_file(c, Lx, b.archive_label)
    ref = json.load(open(ref_path)) if ref_path else None
    tl = float(time_limit if time_limit is not None else (ref["parameters"]["time_limit"] if ref else 120.0))
    M_theta = c["certify"].M_THETA
    rows = []
    with hooks:
        for nm in U.term_names(Lx):
            if nm == "diag":
                continue
            hooks.collect.clear()
            b.term_ir(nm, THETA)
            for j, s in enumerate(list(hooks.collect)):
                rt = s.get("reduced_table")
                row = {"term": nm, "proposal": b.best[nm], "mux": j, "flip_pattern": s["flip_pattern"],
                       "n_controls": s["n_controls"], "walk_cnots": s["walk_cnots"],
                       "support_used": s.get("support_used"), "frame_cnots": s["frame_cnots"],
                       "flag_cnots": s.get("flag_cnots", 0)}
                if rt is None:
                    row["status"] = "no reduced table (package Gray chain fallback)"
                    rows.append(row)
                    continue
                key = study_key(rt["m"], rt["fixed_idx"], rt["fixed_val"], tl, M_theta)
                in_study = os.path.exists(os.path.join(c["orig_cache"], "milp", key + ".json"))
                row.update({"m": rt["m"], "milp_key": key, "in_study_cache": in_study})
                if not in_study and not solve:
                    row["status"] = "not_in_study_cache"
                    rows.append(row)
                    continue
                h0 = c["stats"]["milp_hits_study_cache"]
                r = c["certify"].cached_min_walsh_support(rt["m"], rt["fixed_idx"], rt["fixed_val"], time_limit=tl)
                if in_study and c["stats"]["milp_hits_study_cache"] != h0 + 1:
                    raise RuntimeError(f"{nm} mux {j}: study cache file exists but the reader did not count a hit "
                                       "(key formula differs from c2x4.certify)")
                lb = r["support_lb"]
                row.update({"status": "certificate", "n_fixed": r["n_fixed"], "n_free": r["n_free"],
                            "support_lb": lb, "support_ub_found": r["support_ub"], "milp_status": r["status"],
                            "M_theta": r["M_theta"],
                            "certified_optimal": bool(lb is not None and s.get("support_used") is not None
                                                      and lb == s["support_used"]),
                            "walk_lower_bound": (lb + 1) if lb else 0,
                            "walk_optimal": bool(lb is not None and lb == s.get("support_used")
                                                 and s["walk_cnots"] == lb + 1)})
                rows.append(row)
    cert = [r for r in rows if r.get("status") == "certificate"]
    summary = {"n_multiplexors": len(rows), "n_with_table": sum(1 for r in rows if "m" in r),
               "n_certificates": len(cert), "n_not_in_study_cache": sum(1 for r in rows
                                                                        if r.get("status") == "not_in_study_cache"),
               "n_certified_optimal_support": sum(1 for r in cert if r["certified_optimal"]),
               "n_walk_optimal": sum(1 for r in cert if r["walk_optimal"]),
               "n_milp_not_optimal_status": sum(1 for r in cert if "optimal" not in r["milp_status"]
                                                and "unique" not in r["milp_status"]),
               "support_used_total": sum(r["support_used"] or 0 for r in cert),
               "support_lb_total": sum(r["support_lb"] or 0 for r in cert),
               "walk_used_total": sum(r["walk_cnots"] for r in cert),
               "walk_lb_total": sum(r["walk_lower_bound"] for r in cert),
               "gap_support": [{k: r[k] for k in ("term", "proposal", "mux", "support_used", "support_lb",
                                                  "milp_status")} for r in cert if not r["certified_optimal"]]}
    comparison = None
    if ref is not None:
        fields = ("term", "proposal", "mux", "support_used", "walk_cnots", "support_lb", "certified_optimal")
        a = [tuple(r.get(f) for f in fields) for r in rows]
        bb = [tuple(r.get(f) for f in fields) for r in ref["rows"] if r.get("reference") is None]
        diff = [{"mine": list(x), "reference": list(y)} for x, y in zip(a, bb) if x != y]
        comparison = {"reference_file": os.path.relpath(ref_path, os.path.dirname(C.STUDY)),
                      "reference_parameters": ref["parameters"], "fields": list(fields),
                      "n_rows_mine": len(a), "n_rows_reference": len(bb), "n_rows_differing": len(diff),
                      "differing": diff[:50], "equal": len(a) == len(bb) and not diff,
                      "reference_summary": {k: v for k, v in ref["summary"].items() if k != "gap_support"}}
    return {"encoding": "dupflux", "lattice": f"2x{Lx}", "family": b.family_name, "archive_label": b.archive_label,
            "theta_built": THETA, "time_limit_s": tl, "M_theta": M_theta, "solve_misses": solve,
            "rows": rows, "summary": summary, "comparison_with_genie_certificate": comparison,
            "milp_reader": {k: v for k, v in c["stats"].items()}}


def certify_spinnet(Lx: int) -> dict:
    import h_circuits as HC
    b = HC.get_builder("spinnet", Lx)
    hooks = Hooks()
    per_term = {}
    with hooks:
        for nm in U.term_names(Lx):
            hooks.collect.clear()
            ir = b.term_ir(nm, THETA)
            per_term[nm] = {"n_2q": HC.n2q(ir), "multiplexors_captured": len(hooks.collect),
                            "with_reduced_table": sum(1 for s in hooks.collect if s.get("reduced_table") is not None)}
    n = sum(v["multiplexors_captured"] for v in per_term.values())
    return {"encoding": "spinnet", "lattice": f"2x{Lx}", "builder": b.describe() if hasattr(b, "describe") else None,
            "theta_built": THETA, "per_term": per_term, "multiplexors_captured_total": n,
            "certifiable_in_c2x4_class": n > 0,
            "note": ("the hooks of certify_family.py (c2x4 linsynth / sparsemux walk-form multiplexors) captured "
                     f"{n} multiplexors while the spin-network terms were built; a minimum-support certificate of "
                     "manual section 3f exists only for such multiplexors")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lattices", nargs="*", type=int, default=[3, 4])
    ap.add_argument("--encodings", nargs="*", default=["dupflux", "spinnet"])
    ap.add_argument("--solve", action="store_true")
    ap.add_argument("--time-limit", type=float, default=None)
    a = ap.parse_args(argv)
    t0 = time.time()
    prev = json.loads(OUT.read_text()) if OUT.exists() else {}
    out = {"parts": prev.get("parts", {})}
    for enc in a.encodings:
        for Lx in a.lattices:
            t1 = time.time()
            part = certify_dupflux(Lx, a.solve, a.time_limit) if enc == "dupflux" else certify_spinnet(Lx)
            part["wall_s"] = time.time() - t1
            out["parts"][f"{enc}_2x{Lx}"] = part
            s = part.get("summary") or {"multiplexors_captured": part.get("multiplexors_captured_total")}
            cmp_ = part.get("comparison_with_genie_certificate")
            print(f"{enc} 2x{Lx}: {json.dumps({k: v for k, v in s.items() if k != 'gap_support'})}"
                  + (f"  equal to the genie certificate file: {cmp_['equal']}" if cmp_ else ""), flush=True)
    out["wall_s"] = time.time() - t0
    out["provenance"] = C.provenance()
    C.dump(out, OUT)
    print(f"wrote {C.rel(OUT)} ({out['wall_s']:.1f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

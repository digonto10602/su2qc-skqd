"""Workstream H, step H1 done-check: the engine's best energy against the planner probes (tied HPD, L <= 3).

For every probe run with order HPD, tied angles, L <= 3 and a start the plan keeps (B=0 Dirac-sea vacuum; B=1
fixed-symmetry start, files *_B1fixed.json), the engine runs the plan's multistart (src/h_ansatz.run_layer, section 2:
8 random starts + warm start, L-BFGS-B ftol 1e-14 gtol 1e-9, at most 1000 iterations) on the same chain L = 1, 2, 3 and
its best energy must not be above the probe's by more than 1e-6.  Probe energies are read from
results/h/probe/*.json (absolute energy = E_minus_E0 + the probe's own E0); the B=1 sign pattern is decoded from the
probe's `start_pairs` string, not typed.

Run: OMP_NUM_THREADS=1 taskset -c 9 python scripts/h_probe_check.py [3|4 ...]  -> results/h/h1_probe_check.json
Exit code 0 only when every comparison passes.
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
import h_ansatz as HA                                          # noqa: E402

PROBE = os.path.join(STUDY, "results", "h", "probe")
OUT = os.path.join(STUDY, "results", "h", "h1_probe_check.json")
TOL = 1e-6
LMAX = 3


def _signs_from_pairs(pairs, sec):
    """Decode the probe's H_PAIRS string ('i,j:ab;k:c', indices into references(), signs per index) into the plan's
    (s, [s']) for the orbits of Sector.b1_pairs, checking that the probe's blocks are those orbits."""
    orbits = sec.b1_pairs()
    signs = []
    for blk in pairs.split(";"):
        ii, sg = blk.split(":")
        refs = tuple(sec.refs[int(q)] for q in ii.split(","))
        sgn = [1 if ch == "+" else -1 for ch in sg]
        if sorted(refs) not in [sorted(o) for o in orbits]:
            raise ValueError(f"probe block {blk} is not a symmetry orbit {orbits}")
        if len(refs) == 2:
            orb = [o for o in orbits if sorted(o) == sorted(refs)][0]
            if refs != tuple(orb):
                sgn = sgn[::-1]
            signs.append(sgn[1] * sgn[0])
    return tuple(signs)


def probe_targets(Lx):
    """[(sector twoB, start spec, {L: probe absolute energy}, source file)]"""
    out = []
    f = os.path.join(PROBE, f"p2_hva_orders_2x{Lx}.json")
    d = json.load(open(f))
    e0 = d["cases"]["B=0"]["E"][0]
    lv = {r["L"]: r["E_minus_E0"] + e0 for r in d["runs"]
          if r["case"] == "B0_vac" and r["order"] == "HPD" and r["tied"] and r["L"] <= LMAX}
    out.append((0, ("vac",), lv, os.path.relpath(f, STUDY)))
    f = os.path.join(PROBE, f"p2_hva_orders_2x{Lx}_B1fixed.json")
    d = json.load(open(f))
    e0 = d["cases"]["B=1"]["E"][0]
    lv = {r["L"]: r["E_minus_E0"] + e0 for r in d["runs"]
          if r["case"] == "B1_multi" and r["order"] == "HPD" and r["tied"] and r["L"] <= LMAX}
    out.append((2, ("pairs", d["start_pairs"]), lv, os.path.relpath(f, STUDY)))
    return out


def check(Lx, log=print):
    rows = []
    for twoB, spec, lv, src in probe_targets(Lx):
        sec = HA.Sector(Lx, twoB)
        if spec[0] == "vac":
            start = sec.basis_start(sec.refs[0])
        else:
            start = sec.sym_start(_signs_from_pairs(spec[1], sec))
        prev = None
        for L in range(1, LMAX + 1):
            ans = HA.Ansatz(sec, "HPD", "tied", L, start)
            rec = HA.run_layer(ans, Lx, twoB, prev_best=prev)
            prev = rec["best_x"]
            if L not in lv:
                continue
            ok = rec["E"] <= lv[L] + TOL
            rows.append({"lattice": f"2x{Lx}", "twoB": twoB, "start": start.describe(), "L": L,
                         "E_engine": rec["E"], "E_probe": lv[L], "engine_minus_probe": rec["E"] - lv[L],
                         "E_minus_E0_engine": rec["E_minus_E0"], "fidelity_E0": rec["fidelity_E0"],
                         "pass": bool(ok), "probe_file": src, "multistart_agreement": rec["multistart_agreement"],
                         "seeds": [s["seed"] for s in rec["starts"]], "wall_s": rec["wall_s"]})
            log(f"2x{Lx} 2B={twoB} L={L} engine {rec['E']:.10f} probe {lv[L]:.10f} diff {rec['E'] - lv[L]:+.3e} "
                f"{'PASS' if ok else 'FAIL'}")
    return rows


def main():
    t0 = time.time()
    lxs = [int(a) for a in sys.argv[1:]] or [3, 4]
    rows = []
    for Lx in lxs:
        rows += check(Lx)
    status = "PASS" if rows and all(r["pass"] for r in rows) else "FAIL"
    out = {"what": "H1 done-check: engine best energy vs planner probe (tied HPD, L <= 3)", "tolerance": TOL,
           "rule": "E_engine <= E_probe + tolerance", "status": status, "rows": rows,
           "optimizer": HA.OPT_OPTIONS, "seed_formula": "20261202 + 100000 Lx + 10000 twoB + 1000 variant + 100 L + start",
           "wall_s": time.time() - t0, "provenance": HA.provenance()}
    path = OUT if lxs == [3, 4] else OUT.replace(".json", "_2x" + "_".join(map(str, lxs)) + ".json")
    HA.dump(out, path)
    print(status, path)
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

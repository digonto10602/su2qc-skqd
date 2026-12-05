"""Workstream H, step H2: noiseless VQE (HVA) optimisation of every case of PLAN-H-vqe.md sections 2 and 3.

Cases (per lattice 2x3 and 2x4):
  B0                        start = Dirac-sea vacuum
  B1s<p|m>[<p|m>]           fixed-symmetry B=1 start, sign s (2x3) or (s, s') (2x4): every pattern is its own VQE
  B1ref<r>                  single-reference B=1 contrast (r = first diquark reference), tied HPD only
Variants x modes: HPD tied (the acceptance variant), HPD perterm, HD tied, PKG tied (package coarse-step order).
L = 1..6, warm-started chain; 8 random starts + warm start per L, 8 more random starts once if the two lowest energies
differ by more than 1e-5 (src/h_ansatz.run_layer).

Outputs: results/h/noiseless/<lattice>_<case>_<order>_<mode>.json (one per case, one record per L, written after every
L: a rerun resumes at the next L), results/h/noiseless/repro.json (V7), results/h/noiseless/summary.json (V3-V7 and the
reported quantities).  Exit code 0 only when summary status is PASS.  Stop flag: results/h/noiseless/STOP (checked
before every L).  If V4, V5 or V6 fails, results/h/BLOCKED.json is written (plan section 6, escalation).

Run (desktop rule): OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=1, cores 9-12, inside a capped user scope:
  systemd-run --user --scope --unit=skqd-h-noiseless -p MemoryMax=6G -p MemorySwapMax=0 -p OOMPolicy=continue \
      taskset -c 9-12 python -u scripts/h_noiseless.py all --workers 4
Sub-commands: all | cases (list) | case <file stem> | repro | summary
"""
from __future__ import annotations

import argparse
import glob
import json
import multiprocessing as mp
import os
import resource
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
import numpy as np                                             # noqa: E402

import h_ansatz as HA                                          # noqa: E402

OUTD = os.environ.get("H_NOISELESS_OUTD", os.path.join(STUDY, "results", "h", "noiseless"))   # override for smoke tests only
STOP = os.path.join(OUTD, "STOP")
REPRO = os.path.join(OUTD, "repro.json")
SUMMARY = os.path.join(OUTD, "summary.json")
BLOCKED = os.path.join(STUDY, "results", "h", "BLOCKED.json")
PHYS_E = os.path.join(STUDY, "results", "f", "physics_E.json")
LMAX = 6
BUDGET_CORE_H = 17.0

# acceptance tolerances, PLAN-H-vqe.md section 3 (changed only by the planner)
V3_TOL = 1e-9
V4_FRAC_MB = 0.005
V5_F0_MIN = 0.99
V5_PARTNER_MAX = 1e-3
V7_TOL = 1e-12

COMBOS = [("HPD", "tied"), ("HPD", "perterm"), ("HD", "tied"), ("PKG", "tied")]


def _pm(s):
    return "".join("p" if x > 0 else "m" for x in s)


PKG_2X4_SCOPE = ("Package order (PKG) is report-only (plan section 3, 'reported, not pass/fail') and is not in the "
                 "plan's cost table; to stay inside the 17 core-hour budget it runs at 2x4 for B=0 and for the one B=1 "
                 "sign pattern equal to the exact amplitudes' signs (Sector.exact_signs, computed at run time).  "
                 "At 2x3 PKG runs every pattern.")
_CASES = None


def case_list():
    """All planned cases in priority order (acceptance cases first)."""
    global _CASES
    if _CASES is not None:
        return _CASES
    out = []
    for tier, (order, mode) in enumerate(COMBOS):
        for Lx in (4, 3):
            basis = HA.model(Lx).basis
            from skqd.krylov import references
            n_pairs = 1 if (Lx - 1) % 2 == 0 else 2          # 2x3: (s,), 2x4: (s, s') -- checked in Sector.sym_start
            pats = [(1,), (-1,)] if n_pairs == 1 else [(1, 1), (1, -1), (-1, 1), (-1, -1)]
            if (order, Lx) == ("PKG", 4):
                pats = [sector(Lx, 2).exact_signs()[0]]       # see PKG_2X4_SCOPE
            specs = [("B0", 0, ("vac",))] + [("B1s" + _pm(p), 2, ("sym", p)) for p in pats]
            if (order, mode) == ("HPD", "tied"):
                specs.append(("B1ref%d" % references(basis, 2)[0], 2, ("ref", int(references(basis, 2)[0]))))
            for name, twoB, start in specs:
                stem = f"2x{Lx}_{name}_{order}_{mode}"
                out.append({"stem": stem, "lattice": f"2x{Lx}", "Lx": Lx, "twoB": twoB, "case": name, "order": order,
                            "mode": mode, "start": start, "tier": tier if name[:5] != "B1ref" else 0.5})
    out.sort(key=lambda c: (c["tier"], -c["Lx"], c["twoB"]))
    _CASES = out
    return out


_SECTORS = {}


def sector(Lx, twoB):
    if (Lx, twoB) not in _SECTORS:
        _SECTORS[(Lx, twoB)] = HA.Sector(Lx, twoB)
    return _SECTORS[(Lx, twoB)]


def start_of(sec, start):
    if start[0] == "vac":
        from skqd.krylov import dirac_sea
        return sec.basis_start(dirac_sea(sec.basis))
    if start[0] == "sym":
        return sec.sym_start(tuple(start[1]))
    if start[0] == "ref":
        return sec.basis_start(start[1])
    raise ValueError(start)


def path_of(stem):
    return os.path.join(OUTD, stem + ".json")


def core_hours_used():
    tot = 0.0
    for f in glob.glob(os.path.join(OUTD, "2x*.json")):
        try:
            d = json.load(open(f))
        except json.JSONDecodeError as exc:                     # a file being replaced is never partial (os.replace)
            raise RuntimeError(f"unreadable case file {f}: {exc}")
        tot += sum(r["wall_s"] for r in d["levels"].values()) + d.get("setup_s", 0.0)
    if os.path.exists(REPRO):
        tot += sum(r["wall_s"] for r in json.load(open(REPRO)).get("reruns", []))
    return tot / 3600.0


def log(msg):
    print(time.strftime("%H:%M:%S ") + f"[{os.getpid()}] " + msg, flush=True)


def run_case(c):
    """Run (or resume) one case; returns (stem, status)."""
    p = path_of(c["stem"])
    d = json.load(open(p)) if os.path.exists(p) else None
    if d and d["status"] == "complete":
        return c["stem"], "skipped (complete)"
    t0 = time.time()
    sec = sector(c["Lx"], c["twoB"])
    st = start_of(sec, c["start"])
    if d is None:
        d = {"what": "H2 noiseless HVA case (PLAN-H-vqe.md sections 2-3)", "spec": c, "stem": c["stem"],
             "lattice": c["lattice"], "Lx": c["Lx"], "twoB": c["twoB"], "case": c["case"], "order": c["order"],
             "mode": c["mode"], "g2": sec.g2, "m": sec.m, "start": st.describe(), "layer_gates": sec.layer(c["order"]),
             "exact": {"E": sec.E.tolist(), "method": sec.eig_method, "dim": sec.dim},
             "optimizer": {"method": "L-BFGS-B", "jac": "adjoint (exact)", **HA.OPT_OPTIONS,
                           "first_batch": HA.FIRST_BATCH, "second_batch": HA.SECOND_BATCH,
                           "agreement_tol": HA.AGREE_TOL, "random_range": [-0.5, 0.5], "warm_new_layer_range":
                           [-0.05, 0.05], "start_angle_a_initial": st.default_extra().tolist()},
             "seed_formula": "20261202 + 100000 Lx + 10000 twoB + 1000 variant + 100 L + start",
             "variant_code": HA.VARIANT_CODE[(c["order"], c["mode"])],
             "Lmax": LMAX, "levels": {}, "status": "partial", "setup_s": time.time() - t0, "runs": []}
    run = {"provenance": HA.provenance(), "levels_run": []}
    d["runs"].append(run)
    prev = None
    for L in range(1, LMAX + 1):
        if str(L) in d["levels"]:
            prev = d["levels"][str(L)]["best_x"]
            continue
        if os.path.exists(STOP):
            log(f"{c['stem']}: STOP flag, leaving at L={L}")
            HA.dump(d, p)
            return c["stem"], "stopped"
        used = core_hours_used()
        if used > BUDGET_CORE_H:
            log(f"{c['stem']}: core-hour budget reached ({used:.2f} h), leaving at L={L}")
            HA.dump(d, p)
            return c["stem"], "budget"
        ans = HA.Ansatz(sec, c["order"], c["mode"], L, st)
        log(f"{c['stem']} L={L} n_params={ans.n_params}")
        rec = HA.run_layer(ans, c["Lx"], c["twoB"], prev_best=prev)
        d["levels"][str(L)] = rec
        run["levels_run"].append(L)
        run["peak_rss_MiB"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        prev = rec["best_x"]
        HA.dump(d, p)
        log(f"{c['stem']} L={L} E-E0={rec['E_minus_E0']:.4e} F0={rec['fidelity_E0']:.6f} "
            f"w1={rec['weight_E1']:.2e} agree={rec['multistart_agreement']} 2nd={rec['second_batch_run']} "
            f"{rec['wall_s']:.0f}s")
    d["status"] = "complete"
    HA.dump(d, p)
    return c["stem"], f"complete ({time.time() - t0:.0f}s)"


# ------------------------------------------------------------------------------------------------ analysis
def load_cases():
    out = {}
    for c in case_list():
        p = path_of(c["stem"])
        out[c["stem"]] = json.load(open(p)) if os.path.exists(p) else None
    return out


def v4_selection(cases):
    """Per (lattice, sector) for tied HPD: E(L) (B=1: min over sign patterns), the smallest L with
    E - E0 <= 0.005 M_B (L*), and the B=1 winner at every L."""
    res = {}
    for Lx in (3, 4):
        lat = f"2x{Lx}"
        b0 = cases.get(f"{lat}_B0_HPD_tied")
        pats = {k: v for k, v in cases.items() if k.startswith(f"{lat}_B1s") and k.endswith("_HPD_tied")}
        if b0 is None or not pats or any(v is None for v in pats.values()):
            res[lat] = {"available": False}
            continue
        E0_0 = b0["exact"]["E"][0]
        E0_1 = list(pats.values())[0]["exact"]["E"][0]
        MB = E0_1 - E0_0
        tol = V4_FRAC_MB * MB
        r = {"available": True, "M_B_exact": MB, "V4_tolerance": tol, "sectors": {}}
        for sname in ("B=0", "B=1"):
            per_L = {}
            for L in range(1, LMAX + 1):
                if sname == "B=0":
                    lv = b0["levels"].get(str(L))
                    if lv is None:
                        continue
                    per_L[L] = {"stem": b0["stem"], "rec": lv, "E0": E0_0}
                else:
                    cand = [(v["levels"][str(L)]["E"], k) for k, v in pats.items() if str(L) in v["levels"]]
                    if len(cand) != len(pats):
                        continue
                    E, k = min(cand)
                    per_L[L] = {"stem": k, "rec": pats[k]["levels"][str(L)], "E0": E0_1,
                                "all_patterns": {kk: pats[kk]["levels"][str(L)]["E"] for kk in pats}}
            Ls = [L for L in sorted(per_L) if per_L[L]["rec"]["E"] - per_L[L]["E0"] <= tol]
            r["sectors"][sname] = {"per_L": per_L, "L_star": Ls[0] if Ls else None,
                                   "complete": len(per_L) == LMAX}
        res[lat] = r
    return res


def repro_targets(cases):
    sel = v4_selection(cases)
    out = []
    for lat, r in sel.items():
        if not r.get("available"):
            continue
        for sname, s in r["sectors"].items():
            if s["L_star"] is None:
                continue
            stem = s["per_L"][s["L_star"]]["stem"]
            Ls = list(range(1, s["L_star"] + 1)) if lat == "2x3" else [s["L_star"]]
            for L in Ls:
                out.append({"stem": stem, "L": L})
    return out


def rerun_level(t):
    """V7: rerun one stored level in a fresh worker with the same seeds and the stored previous-L angles."""
    d = json.load(open(path_of(t["stem"])))
    c = d["spec"]
    sec = sector(c["Lx"], c["twoB"])
    st = start_of(sec, c["start"])
    L = t["L"]
    prev = d["levels"][str(L - 1)]["best_x"] if L > 1 else None
    ans = HA.Ansatz(sec, c["order"], c["mode"], L, st)
    log(f"repro {t['stem']} L={L}")
    rec = HA.run_layer(ans, c["Lx"], c["twoB"], prev_best=prev)
    orig = d["levels"][str(L)]
    o = {s["start"]: s["E"] for s in orig["starts"]}
    n = {s["start"]: s["E"] for s in rec["starts"]}
    diffs = [abs(n[k] - o[k]) for k in o if k in n]
    return {"stem": t["stem"], "L": L, "starts_original": sorted(o), "starts_rerun": sorted(n),
            "same_start_set": sorted(o) == sorted(n), "max_abs_diff_start_energies": max(diffs) if diffs else None,
            "best_E_original": orig["E"], "best_E_rerun": rec["E"], "best_abs_diff": abs(rec["E"] - orig["E"]),
            "seeds": [s["seed"] for s in rec["starts"]], "wall_s": rec["wall_s"], "pid": os.getpid()}


def do_repro(pool):
    cases = load_cases()
    targets = repro_targets(cases)
    old = json.load(open(REPRO)) if os.path.exists(REPRO) else {"reruns": []}
    done = {(r["stem"], r["L"]) for r in old["reruns"]}
    todo = [t for t in targets if (t["stem"], t["L"]) not in done]
    reruns = old["reruns"] + (list(pool.imap_unordered(rerun_level, todo)) if todo else [])
    out = {"what": "V7 reproducibility: stored levels rerun with the same seeds in separate worker processes",
           "tolerance": V7_TOL, "targets": targets, "reruns": reruns, "provenance": HA.provenance()}
    HA.dump(out, REPRO)
    return out


def skqd_noiseless():
    d = json.load(open(PHYS_E))
    return {s: d["datasets"][f"noiseless|{s}"]["point"]["E_R_minus_E0"] for s in ("B=0", "B=1")}, \
        os.path.relpath(PHYS_E, STUDY)


def summary():
    cases = load_cases()
    planned = case_list()
    missing = [c["stem"] for c in planned if cases[c["stem"]] is None]
    incomplete = [c["stem"] for c in planned if cases[c["stem"]] is not None and cases[c["stem"]]["status"] != "complete"]
    checks = {}
    # V3
    worst, where, n = np.inf, None, 0
    for stem, d in cases.items():
        if d is None:
            continue
        E0 = d["exact"]["E"][0]
        for L, rec in d["levels"].items():
            for s in rec["starts"]:
                n += 1
                if s["E"] - E0 < worst:
                    worst, where = s["E"] - E0, f"{stem} L={L} start={s['start']}"
    checks["V3"] = {"rule": "every optimised energy E >= E0 - 1e-9", "n_energies": n, "min_E_minus_E0": worst,
                    "at": where, "status": "PASS" if n and worst >= -V3_TOL else "FAIL"}
    # V4, V5, V6
    sel = v4_selection(cases)
    v4, v5, v6 = {}, {}, {}
    for lat, r in sel.items():
        if not r.get("available"):
            v4[lat] = v5[lat] = v6[lat] = {"status": "MISSING"}
            continue
        for sname, s in r["sectors"].items():
            key = f"{lat} {sname}"
            Ls = s["L_star"]
            v4[key] = {"M_B_exact": r["M_B_exact"], "tolerance": r["V4_tolerance"], "L_star": Ls,
                       "E_minus_E0_per_L": {L: v["rec"]["E"] - v["E0"] for L, v in s["per_L"].items()},
                       "case_per_L": {L: v["stem"] for L, v in s["per_L"].items()},
                       "status": "PASS" if Ls is not None else ("FAIL" if s["complete"] else "INCOMPLETE")}
            if Ls is None:
                v5[key] = {"status": v4[key]["status"]}
            else:
                rec = s["per_L"][Ls]["rec"]
                ok = rec["fidelity_E0"] >= V5_F0_MIN and (sname == "B=0" or rec["weight_E1"] <= V5_PARTNER_MAX)
                v5[key] = {"L": Ls, "case": s["per_L"][Ls]["stem"], "fidelity_E0": rec["fidelity_E0"],
                           "partner_weight": rec["weight_E1"], "F0_min": V5_F0_MIN,
                           "partner_max": V5_PARTNER_MAX if sname == "B=1" else None,
                           "status": "PASS" if ok else "FAIL"}
            if sname == "B=1":
                sec = sector(int(lat[-1]), 2)
                exact_signs, info = sec.exact_signs()
                if Ls is None:
                    v6[lat] = {"status": v4[key]["status"], "exact_signs": list(exact_signs)}
                else:
                    win = s["per_L"][Ls]["stem"]
                    win_signs = cases[win]["start"]["signs"]
                    v6[lat] = {"L": Ls, "winner": win, "winner_signs": win_signs, "exact_signs": list(exact_signs),
                               "exact_amplitude_ratios": info, "pattern_energies_at_L": s["per_L"][Ls]["all_patterns"],
                               "winner_per_L": {L: v["stem"] for L, v in s["per_L"].items()},
                               "status": "PASS" if tuple(win_signs) == tuple(exact_signs) else "FAIL"}
    agg = lambda d: "PASS" if d and all(v["status"] == "PASS" for v in d.values()) else \
        ("FAIL" if any(v["status"] == "FAIL" for v in d.values()) else "INCOMPLETE")
    checks["V4"] = {"rule": "exists L <= 6 (tied HPD) with E_VQE - E0 <= 0.005 M_B (B=1: lowest sign pattern)",
                    "per_sector": v4, "status": agg(v4)}
    checks["V5"] = {"rule": "at L*: F0 >= 0.99; B=1 also partner weight <= 1e-3", "per_sector": v5, "status": agg(v5)}
    checks["V6"] = {"rule": "lowest-energy B=1 sign pattern at L* equals the exact amplitudes' signs",
                    "per_lattice": v6, "status": agg(v6)}
    # V7
    if os.path.exists(REPRO):
        rp = json.load(open(REPRO))
        tg = {(t["stem"], t["L"]) for t in repro_targets(cases)}
        got = {(r["stem"], r["L"]): r for r in rp["reruns"]}
        ok = tg and tg <= set(got) and all(got[k]["same_start_set"] and got[k]["max_abs_diff_start_energies"] <= V7_TOL
                                           and got[k]["best_abs_diff"] <= V7_TOL for k in tg)
        checks["V7"] = {"rule": "rerun with the same seeds: energies identical to 1e-12", "n_reruns": len(tg),
                        "max_abs_diff": max((got[k]["max_abs_diff_start_energies"] for k in tg if k in got),
                                            default=None),
                        "reruns": [got[k] for k in sorted(tg) if k in got], "status": "PASS" if ok else "FAIL"}
    else:
        checks["V7"] = {"status": "INCOMPLETE"}

    # reported quantities
    rep = {}
    skqd, skqd_src = skqd_noiseless()
    if sel.get("2x3", {}).get("available"):
        m = {}
        for sname, s in sel["2x3"]["sectors"].items():
            Ls = [L for L in sorted(s["per_L"]) if s["per_L"][L]["rec"]["E"] - s["per_L"][L]["E0"] <= skqd[sname]]
            m[sname] = {"skqd_noiseless_E_R_minus_E0": skqd[sname], "smallest_L_VQE_at_or_below": Ls[0] if Ls else None}
        rep["vqe_vs_noiseless_skqd_2x3"] = {"source": skqd_src, "per_sector": m}
    mb = {}
    for lat, r in sel.items():
        if not r.get("available"):
            continue
        s0, s1 = r["sectors"]["B=0"]["per_L"], r["sectors"]["B=1"]["per_L"]
        Lx = int(lat[-1])
        ex1 = sector(Lx, 2).E
        rows = {}
        for L in sorted(set(s0) & set(s1)):
            E1 = s1[L]["rec"]["E"]
            win = s1[L]["stem"]
            win_s = cases[win]["start"]["signs"][0]
            opp = [v["levels"][str(L)]["E"] for k, v in cases.items() if v and k.startswith(f"{lat}_B1s")
                   and k.endswith("_HPD_tied") and v["start"]["signs"][0] == -win_s and str(L) in v["levels"]]
            rows[L] = {"M_B_VQE": E1 - s0[L]["rec"]["E"], "M_B_VQE_minus_exact": E1 - s0[L]["rec"]["E"] - r["M_B_exact"],
                       "partner_E1_VQE": min(opp) if opp else None,
                       "partner_E1_VQE_minus_E1_exact": (min(opp) - float(ex1[1])) if opp else None}
        mb[lat] = {"M_B_exact": r["M_B_exact"], "per_L": rows}
    rep["baryon_mass_and_partner"] = mb
    tab = {}
    for stem, d in cases.items():
        if d is None:
            continue
        tab[stem] = {L: {"E_minus_E0": v["E_minus_E0"], "fidelity_E0": v["fidelity_E0"], "weight_E1": v["weight_E1"],
                         "n_params": v["n_params"], "agree": v["multistart_agreement"],
                         "second_batch": v["second_batch_run"]} for L, v in d["levels"].items()}
    rep["E_minus_E0_and_F0_vs_L"] = tab
    rep["multistart_disagreements"] = [f"{s} L={L}" for s, t in tab.items() for L, v in t.items() if not v["agree"]]

    blocking = [k for k in ("V4", "V5", "V6") if checks[k]["status"] == "FAIL"]
    all_done = not missing and not incomplete
    status = "PASS" if all_done and all(checks[k]["status"] == "PASS" for k in ("V3", "V4", "V5", "V6", "V7")) \
        else ("FAIL" if any(checks[k]["status"] == "FAIL" for k in checks) else "INCOMPLETE")
    out = {"what": "H2 noiseless VQE summary (PLAN-H-vqe.md section 3, checks V3-V7)", "status": status,
           "checks": checks, "reported": rep, "planned_cases": [c["stem"] for c in planned],
           "scope_notes": [PKG_2X4_SCOPE],
           "missing_cases": missing, "incomplete_cases": incomplete, "core_hours_used": core_hours_used(),
           "budget_core_hours": BUDGET_CORE_H, "provenance": HA.provenance()}
    HA.dump(out, SUMMARY)
    if blocking and all(sel[l].get("available") and all(s["complete"] for s in sel[l]["sectors"].values())
                        for l in sel):
        HA.dump({"what": "H2 escalation (plan section 6): V4, V5 or V6 failed after the second batch of starts",
                 "failed": blocking, "checks": {k: checks[k] for k in blocking}, "summary": os.path.relpath(SUMMARY, STUDY),
                 "provenance": HA.provenance()}, BLOCKED)
    return out


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["all", "cases", "case", "repro", "summary"])
    ap.add_argument("stem", nargs="?")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    os.makedirs(OUTD, exist_ok=True)
    if a.cmd == "cases":
        for c in case_list():
            print(c["tier"], c["stem"])
        return 0
    if a.cmd == "case":
        c = [c for c in case_list() if c["stem"] == a.stem][0]
        log(str(run_case(c)))
        return 0
    if a.cmd in ("all", "repro"):
        ctx = mp.get_context("fork")
        with ctx.Pool(a.workers) as pool:
            if a.cmd == "all":
                t0 = time.time()
                for stem, st in pool.imap_unordered(run_case, case_list(), chunksize=1):
                    log(f"case {stem}: {st}  (core-h used {core_hours_used():.2f})")
                log(f"cases done in {time.time() - t0:.0f}s wall")
                if os.path.exists(STOP):
                    return 1
            if os.path.exists(STOP):
                return 1
            cases = load_cases()
            if any(v is None or v["status"] != "complete" for v in cases.values()):
                log("cases incomplete; repro postponed")
            else:
                do_repro(pool)
    s = summary()
    log(f"summary status {s['status']}  " + "  ".join(f"{k}={v['status']}" for k, v in s["checks"].items()) +
        f"  core-h {s['core_hours_used']:.2f}")
    return 0 if s["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

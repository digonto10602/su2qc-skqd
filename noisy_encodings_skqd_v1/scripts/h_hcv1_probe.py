"""Workstream H x HC: probes for running the noisy VQE estimator on the frozen compressed circuits hc_v1
(src/h_hcv1.py; plan notes/PLAN-HC-vqe-compression.md section 6).  Two subcommands, each one JSON under
results/h/noisy_hc_v1/probe/ (atomic, provenance recorded):

  p0     P0 reconciliation for every H cell (encoding, lattice, sector, variant, L, device).  P0 = prod_e (1 - p_e) over
         the noise events of traj_sparse.ir_events, evaluated by hc_evaluate.minus_ln_p0 (the HC evaluator's own
         function) on:
           h3@H2      the H3 circuit at the H2 noiseless optimum (results/h/export IR)  -> must equal the H noisy cell
                      file's P0 (FastEngine.P0)
           h3@ref     the H3 circuit rebuilt at the HC reference angle set of the unit and sign pattern (the frozen
                      header's angles)  -> the worst over sign patterns must equal round-00's minus_ln_P0
           hc_v1@ref  the frozen reference circuit (header file)  -> must equal the header's per-pattern value and,
                      worst over patterns, round-05's
           hc_v1@H2   the hc_v1 export (results/h/export_hc_v1), when it exists
         and the breakdown of -ln P0 into the event kinds (gate_2q / gate_1q / memory) of ir_events' budget.
  runs   1q noise events by the merged unitary of their run (diagonal runs charged by floating-point roundoff).
  cell   one small cell: builds the h3 and hc_v1 circuits at the H2 angles; N1 (every fault probability zero) for every
         engine; the same fault lists run through FastEngine and BlockEngine (hc_v1 blocks at every --wmax) and their
         per-trajectory w, e, a, b compared; seconds per faulty trajectory per engine and device.

Run (desktop rule for this session: cores 5-6, one thread):
  systemd-run --user --scope -p MemoryMax=3G -p MemorySwapMax=8G -p OOMPolicy=continue -- \\
     taskset -c 6 python -u scripts/h_hcv1_probe.py cell spinnet 3 0 HPD 2 --trajectories 150 --wmax 8,10,12,14,16
  ... python -u scripts/h_hcv1_probe.py p0
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_v] = "1"

import argparse  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(STUDY, "src"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402

import h_hcv1 as HV  # noqa: E402

OUT = os.path.join(HV.NOISY, "probe")
DEVICES = ("quantinuum_h2_2", "quantinuum_helios_1")
LEVELS = os.path.join(STUDY, "compress_h", "levels")


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def rel(p):
    return os.path.relpath(p, STUDY)


def budget(ir, n_wires, dev):
    import traj_sparse as ts
    ev, bud = ts.ir_events(list(ir), int(n_wires), dev)
    return {k: -v for k, v in bud["log_clean"].items()}, len(ev)


def x_from_angles(b, ans, angles):
    """Parameter vector x of the h_ansatz.Ansatz whose hc_circuits.resolve gives the angle dict `angles` (inverse of
    resolve; round trip checked)."""
    import hc_circuits as HCC
    import hc_units as U
    r = HCC.resolve(b, ans, np.concatenate([np.zeros(ans.n_angles), ans.start.default_extra()]))
    case = r["case"]
    x = np.full(ans.n_angles, np.nan)
    for k, (off, nm) in enumerate(case.factors):
        t = float(angles[U.factor_label(off, nm)])
        p = int(ans.pm[k])
        if np.isnan(x[p]):
            x[p] = t
        elif x[p] != t:
            raise ValueError(f"tied parameter {p} gets two angles")
    if np.isnan(x).any():
        raise ValueError("a parameter received no angle")
    extra = np.array([float(angles["a"])]) if case.has_a() else np.zeros(0)
    x = np.concatenate([x, extra])
    back = HCC.resolve(b, ans, x)["angles"]
    if back != {k: float(v) for k, v in angles.items()}:
        raise AssertionError("x_from_angles round trip differs")
    return x


def h_cells():
    import h_noisy as HN
    out = []
    for (enc, Lx), d in HN.N_F.items():
        for L in sorted(d):
            for var in HN.VARIANTS:
                for twoB in (0, 2):
                    out.append((enc, Lx, twoB, var, L))
    return out


# ------------------------------------------------------------------------------------------------ p0
def cmd_p0(a):
    import h_ansatz as HA
    import h_chunk as HK
    import h_circuits as HC
    import h_noisy as HN
    import hc_circuits as HCC
    import hc_evaluate as E
    t0 = time.time()
    r0 = json.load(open(os.path.join(LEVELS, "round-00.json")))
    r5 = json.load(open(os.path.join(LEVELS, "round-05.json")))
    rows = []
    for enc, Lx, twoB, var, L in h_cells():
        if a.only and not any(f"{enc}_{Lx}_{twoB}_{var}_{L}".startswith(p) for p in a.only.split(",")):
            continue
        tc = time.time()
        B = twoB // 2
        uid = HCC.unit_id(var, L, f"B{B}", Lx)
        cell, cid = HK.cell_name(enc, Lx), HK.cid_name(twoB, var, L)
        X = HK.load_export(cell, cid)                                       # h3 @ H2 (sha256 checked)
        hdr = HCC.header(enc, Lx)["cases"][uid]
        b = HC.get_builder(enc, Lx)
        sec = HA.Sector(Lx, twoB, eig=False)
        pats = {}
        for sk, sp in hdr["sign_patterns"].items():
            signs = json.loads(sk)
            st = HN.start_of(sec, ["vac"] if twoB == 0 else ["sym", signs])
            ans = HA.Ansatz(sec, var, "tied", L, st)
            x = x_from_angles(b, ans, sp["angles"])
            ir_ref, _ = HC.ansatz_ir(b, ans, x, finish=True)                 # h3 @ reference angles
            ref_hc = HCC.reference_ir(enc, Lx, uid, signs)                    # hc_v1 @ reference angles
            h3ref = E.minus_ln_p0(ir_ref, b.n_wires)
            hcref = E.minus_ln_p0(ref_hc, b.n_wires)
            pats[sk] = {"h3_at_ref": {d: h3ref[d]["minus_ln_P0"] for d in DEVICES},
                        "hc_v1_at_ref": {d: hcref[d]["minus_ln_P0"] for d in DEVICES},
                        "hc_v1_header": dict(sp["minus_ln_P0"]),
                        "h3_at_ref_parts": {d: budget(ir_ref, b.n_wires, d)[0] for d in DEVICES},
                        "hc_v1_at_ref_parts": {d: budget(ref_hc, b.n_wires, d)[0] for d in DEVICES}}
        h3h2 = E.minus_ln_p0(X["ir"], X["n_wires"])
        start = X["meta"]["angles"]["start_spec"]
        used = "[]" if twoB == 0 else json.dumps([int(s) for s in start[1]])
        hcx = None
        hp = os.path.join(HV.EXPORT_ROOT, cell, cid, "export.json")
        if os.path.exists(hp):
            Xh = HK.load_export(cell, cid, HV.EXPORT_ROOT)
            hcx = E.minus_ln_p0(Xh["ir"], Xh["n_wires"])
        for dev in DEVICES:
            cp = os.path.join(STUDY, "results", "h", "noisy", "cells", enc, f"2x{Lx}", dev, f"B{B}_{var}_L{L}.json")
            cf = json.load(open(cp)) if os.path.exists(cp) else None
            worst = lambda key: max(p[key][dev] for p in pats.values())          # noqa: E731
            lv0 = r0["level"][enc][uid]["after"]["minus_ln_P0"][dev]
            lv5 = r5["level"][enc][uid]["after"]["minus_ln_P0"][dev]
            p_cell = None if cf is None else cf["P0"]
            row = {"encoding": enc, "lattice": f"2x{Lx}", "sector": f"B={B}", "variant": var, "L": L, "device": dev,
                   "unit": uid, "sign_pattern_used_by_H": used, "sign_patterns": sorted(pats),
                   "P0_H_cell_file": p_cell, "H_cell_file": rel(cp) if cf is not None else None,
                   "P0_h3_at_H2": math.exp(-h3h2[dev]["minus_ln_P0"]),
                   "P0_h3_at_ref_used_pattern": math.exp(-pats[used]["h3_at_ref"][dev]),
                   "P0_h3_at_ref_worst_pattern": math.exp(-worst("h3_at_ref")),
                   "P0_round00": math.exp(-lv0),
                   "P0_hc_v1_at_ref_used_pattern": math.exp(-pats[used]["hc_v1_at_ref"][dev]),
                   "P0_hc_v1_header_used_pattern": math.exp(-pats[used]["hc_v1_header"][dev]),
                   "P0_hc_v1_at_ref_worst_pattern": math.exp(-worst("hc_v1_at_ref")),
                   "P0_round05": math.exp(-lv5),
                   "P0_hc_v1_at_H2": None if hcx is None else math.exp(-hcx[dev]["minus_ln_P0"]),
                   "minus_ln_P0_parts": {"h3_at_H2": budget(X["ir"], X["n_wires"], dev)[0],
                                         "h3_at_ref_used_pattern": pats[used]["h3_at_ref_parts"][dev],
                                         "hc_v1_at_ref_used_pattern": pats[used]["hc_v1_at_ref_parts"][dev]}}
            row["checks"] = {
                "h3_at_H2_vs_cell_file_rel": None if p_cell is None else row["P0_h3_at_H2"] / p_cell - 1,
                "h3_ref_worst_vs_round00_rel": row["P0_h3_at_ref_worst_pattern"] / row["P0_round00"] - 1,
                "hc_ref_vs_header_rel": row["P0_hc_v1_at_ref_used_pattern"] / row["P0_hc_v1_header_used_pattern"] - 1,
                "hc_ref_worst_vs_round05_rel": row["P0_hc_v1_at_ref_worst_pattern"] / row["P0_round05"] - 1,
                "cell_file_vs_round00_rel": None if p_cell is None else p_cell / row["P0_round00"] - 1,
                "h3_H2_vs_h3_ref_same_pattern_rel": row["P0_h3_at_H2"] / row["P0_h3_at_ref_used_pattern"] - 1}
            rows.append(row)
        log(f"{enc} 2x{Lx} B={B} {var} L={L}: {time.time() - tc:.1f} s")
    tol = 1e-12
    mx = lambda k: max((abs(r["checks"][k]) for r in rows if r["checks"][k] is not None), default=None)  # noqa: E731
    summ = {k: mx(k) for k in rows[0]["checks"]} if rows else {}
    out = {"what": "P0 reconciliation: H noisy cell files vs the HC level files (round-00 / round-05) vs the frozen "
                   "header; P0 = exp(-minus_ln_P0), hc_evaluate.minus_ln_p0 on traj_sparse.ir_events",
           "rule_identity": f"identities h3@H2 == cell file, h3@ref (worst pattern) == round-00, hc_v1@ref == header, "
                            f"hc_v1@ref (worst pattern) == round-05: |relative difference| <= {tol}",
           "max_abs_rel": summ,
           "identities_hold": bool(rows) and all(summ[k] is not None and summ[k] <= tol for k in
                                                 ("h3_at_H2_vs_cell_file_rel", "h3_ref_worst_vs_round00_rel",
                                                  "hc_ref_vs_header_rel", "hc_ref_worst_vs_round05_rel")),
           "rows": rows, "wall_s": time.time() - t0, "provenance": _prov()}
    _dump(out, os.path.join(OUT, "p0_reconcile.json" if not a.only else "p0_reconcile_partial.json"))
    log(f"p0: {len(rows)} rows, max rel {json.dumps(summ)}")
    return 0


# ------------------------------------------------------------------------------------------------ cell
def _trajs(E, faults, P, HN):
    out = []
    for f in faults:
        i_, a_, b_, k_ = HN.trajectory(E, f)
        w, e, aa, bb = P.measure(i_, a_)
        out.append((w, e, aa, bb, b_))
    return out


def cmd_cell(a):
    import h_noisy as HN
    import hc_evaluate as E_
    enc, Lx, twoB, var, L = a.enc, int(a.Lx), int(a.twoB), a.var, int(a.L)
    t0 = time.time()
    ch = HN.angles_for(Lx, twoB, var, L)
    res = {"cell": {"encoding": enc, "lattice": f"2x{Lx}", "twoB": twoB, "variant": var, "L": L},
           "angles": ch, "trajectories_per_run": a.trajectories, "wmax_list": a.wmax, "circuits": {}}
    circs = {}
    for src in ("h3", "hc_v1"):
        tb = time.time()
        c = HN.Circuit(enc, Lx, twoB, var, L, ch, circuits=src, wmax=(a.wmax[0] if src == "hc_v1" else None))
        circs[src] = c
        P = HN.Projector(c)
        hist = {}
        for g in c.ir:
            hist[g[0]] = hist.get(g[0], 0) + 1
        r = {"build_s": time.time() - tb, "describe": c.describe(), "gate_hist": hist,
             "minus_ln_P0": {d: v["minus_ln_P0"] for d, v in E_.minus_ln_p0(c.ir, c.n_wires).items()},
             "minus_ln_P0_parts": {d: budget(c.ir, c.n_wires, d)[0] for d in DEVICES}, "engines": {}}
        log(f"{src}: built in {r['build_s']:.1f} s, {len(c.ir)} gates, n_2q {c.info['total_n_2q']}")
        eng_specs = [("fast", None)]
        if src == "h3" and c.blocks is not None:
            eng_specs.append(("block", None))
        if src == "hc_v1":
            eng_specs += [("block", w) for w in a.wmax]
        for dev in DEVICES:
            # one fault sample per (circuit, device), from the fast engine; every engine runs the same fault lists
            Ef = HN.make_engine("fast", c, dev)
            rng = np.random.default_rng(HN.seed_of("hcv1_probe", enc, Lx, twoB, var, L, src, dev))
            faults = [Ef.sample_faults_given_one(rng) for _ in range(a.trajectories)]
            ref = None
            for kind, w in eng_specs:
                lab = kind if w is None else f"block_w{w}"
                ti = time.time()
                if kind == "fast":
                    E = Ef
                else:
                    blocks = c.blocks if w is None else HV.blocks(c.ir, w)
                    import d_block as DB
                    E = DB.BlockEngine(c.ir, c.n_wires, dev, blocks)
                init_s = time.time() - ti          # fast: 0 (built before the fault sample)
                idx, amp, bnd = HN.engine_clean(E)
                mc = P.measure(idx, amp)
                ts_ = time.time()
                tr = _trajs(E, faults, P, HN)
                sim = time.time() - ts_
                w_ = np.array([t[0] for t in tr])
                e_ = np.array([t[1] for t in tr])
                A_ = np.array([t[2] for t in tr])
                B_ = np.array([t[3] for t in tr])
                row = {"engine": lab, "n_blocks": None if kind == "fast" else len(E.blocks), "init_s": init_s,
                       "P0": HN.engine_P0(E), "clean_w": mc[0], "clean_E": mc[1] / mc[0],
                       "clean_E_minus_E_ansatz": mc[1] / mc[0] - c.E_ansatz, "clean_prune_bound": bnd,
                       "s_per_trajectory": sim / max(len(faults), 1), "trajectories": len(faults),
                       "mean_w": float(w_.mean()), "mean_e": float(e_.mean()),
                       "prune_bound_max": float(max(t[4] for t in tr))}
                if ref is None:
                    ref = (w_, e_, A_, B_)
                else:
                    row["max_abs_diff_vs_fast"] = {"w": float(np.abs(w_ - ref[0]).max()),
                                                   "e": float(np.abs(e_ - ref[1]).max()),
                                                   "a": float(np.abs(A_ - ref[2]).max()),
                                                   "b": float(np.abs(B_ - ref[3]).max())}
                # N1: every fault probability zero
                HN.zero_noise(E)
                i0, a0, b0 = HN.engine_clean(E)
                m0 = P.measure(i0, a0)
                est = HN.stratified(HN.engine_P0(E), m0, [], [], np.zeros((0, len(m0[2]))),
                                    np.zeros((0, len(m0[3]))), nboot=0)
                row["N1"] = {"P0_after_zeroing": HN.engine_P0(E), "abs_Y_minus_1": abs(est["Y"] - 1),
                             "abs_E_PS_minus_noiseless": abs(est["E_PS"] - c.E_ansatz)}
                r["engines"].setdefault(dev, []).append(row)
                log(f"{src} {dev} {lab}: {row['s_per_trajectory']:.4f} s/traj, init {init_s:.2f} s, P0 "
                    f"{row['P0']:.6f}, N1 dE {row['N1']['abs_E_PS_minus_noiseless']:.2e}"
                    + (f", max|dw| {row['max_abs_diff_vs_fast']['w']:.1e} |de| {row['max_abs_diff_vs_fast']['e']:.1e}"
                       if "max_abs_diff_vs_fast" in row else ""))
                del E
            del Ef
        r["E_ansatz"] = c.E_ansatz
        res["circuits"][src] = r
    res["E_ansatz_hc_v1_minus_h3"] = circs["hc_v1"].E_ansatz - circs["h3"].E_ansatz
    res["wall_s"] = time.time() - t0
    res["provenance"] = _prov()
    _dump(res, os.path.join(OUT, f"cell_{enc}_2x{Lx}_B{twoB // 2}_{var}_L{L}.json"))
    return 0


# ------------------------------------------------------------------------------------------------ runs
def classify_runs(ir, dev):
    """Every 1q noise event of traj_sparse.ir_events (gate_1q kind) with the merged unitary of its run, replayed with
    the same run rule (cx target gets H on both sides; gphase / barrier skipped).  Classes of the CHARGED runs:
      nondiag        merged unitary not diagonal (|off-diagonal| > 1e-12): a real PhasedX
      diag_phase     merged unitary diagonal, every gate of the run diagonal by name (rz, p) or a diagonal constant
                     `unitary`: a virtual Rz in the device model's own words, charged only because the rounded
                     |U00| < 1 gives theta = 2 acos|U00| ~ 3e-8 > 1e-12
      diag_other     merged unitary diagonal but the run holds non-diagonal gates (e.g. H H, x x): same roundoff
    and the free runs (theta < 1e-12 or no non-diagonal name).  Returns counts and the -ln P0 share of each class."""
    import traj_sparse as ts
    ev, _ = ts.ir_events(list(ir), 64, dev)
    ev1 = {(e[0], e[1]): e for e in ev if e[2] == "gate_1q"}
    run, out = {}, {}

    def close(q):
        if q not in run:
            return
        U, nd, diagnames, pos = run.pop(q)
        if not nd:
            return
        e = ev1.get((pos, (q,)))
        if e is None:
            out.setdefault("free_by_theta", [0, 0.0])[0] += 1
            return
        off = max(abs(U[0, 1]), abs(U[1, 0]))
        cls = "nondiag" if off > 1e-12 else ("diag_phase" if diagnames else "diag_other")
        r = out.setdefault(cls, [0, 0.0])
        r[0] += 1
        r[1] += -math.log1p(-sum(p for _, p in e[3]))

    for pos, (name, qs, par) in enumerate(ir):
        if name in ("gphase", "barrier"):
            continue
        if len(qs) == 1:
            q = qs[0]
            U = ts._u1(name, par)
            dn = name in ts.DIAG_1Q or (name == "unitary" and max(abs(U[0, 1]), abs(U[1, 0])) <= 1e-12)
            if q in run:
                P = run[q]
                run[q] = (U @ P[0], P[1] or name not in ts.DIAG_1Q, P[2] and dn, pos)
            else:
                run[q] = (U, name not in ts.DIAG_1Q, dn, pos)
            continue
        if name == "cx":
            t = qs[1]
            P = run.get(t)
            run[t] = (ts._H @ P[0], True, False, P[3]) if P else (ts._H, True, False, pos - 0.5)
        for q in qs:
            close(q)
        if name == "cx":
            run[qs[1]] = (ts._H, True, False, pos)
    for q in list(run):
        close(q)
    if sum(v[0] for k, v in out.items() if k != "free_by_theta") != len(ev1):
        raise AssertionError("replayed runs do not match the gate_1q events of ir_events")
    return {k: {"count": v[0], "minus_ln_P0": v[1]} for k, v in sorted(out.items())}


def cmd_runs(a):
    import h_chunk as HK
    import h_noisy as HN  # noqa: F401  (noise paths)
    import hc_circuits as HCC
    import hc_evaluate as E
    t0 = time.time()
    rows = []
    for enc, Lx, twoB, var, L in h_cells():
        cell, cid = HK.cell_name(enc, Lx), HK.cid_name(twoB, var, L)
        X = HK.load_export(cell, cid)
        uid = HCC.unit_id(var, L, f"B{twoB // 2}", Lx)
        used = "[]" if twoB == 0 else json.dumps([int(s) for s in X["meta"]["angles"]["start_spec"][1]])
        ref = HCC.reference_ir(enc, Lx, uid, json.loads(used))
        for src, ir, nw in (("h3_at_H2", X["ir"], X["n_wires"]), ("hc_v1_at_ref", ref, X["n_wires"])):
            nU = sum(1 for g in ir if g[0] == "unitary")
            for dev in DEVICES:
                tot = E.minus_ln_p0(ir, nw)[dev]["minus_ln_P0"]
                rows.append({"encoding": enc, "lattice": f"2x{Lx}", "sector": f"B={twoB // 2}", "variant": var,
                             "L": L, "circuit": src, "device": dev, "n_unitary": nU, "minus_ln_P0_total": tot,
                             "classes": classify_runs(ir, dev)})
    agg = {}
    for r in rows:
        k = f"{r['circuit']} {r['encoding']} {r['device']}"
        for c, v in r["classes"].items():
            a_ = agg.setdefault(k, {}).setdefault(c, {"count": 0, "max_share_of_minus_ln_P0": 0.0})
            a_["count"] += v["count"]
            a_["max_share_of_minus_ln_P0"] = max(a_["max_share_of_minus_ln_P0"], v["minus_ln_P0"] / r["minus_ln_P0_total"])
    out = {"what": "1q noise events of traj_sparse.ir_events by the merged unitary of their run (classify_runs)",
           "rows": rows, "aggregate": agg, "wall_s": time.time() - t0, "provenance": _prov()}
    _dump(out, os.path.join(OUT, "runs_1q.json"))
    for k, v in agg.items():
        log(f"{k}: " + ", ".join(f"{c} {d['count']} (max share {d['max_share_of_minus_ln_P0']:.3%})"
                                 for c, d in v.items()))
    return 0


# ------------------------------------------------------------------------------------------------ io
def _prov():
    import h_ansatz as HA
    return HA.provenance()


def _dump(obj, path):
    import h_ansatz as HA
    os.makedirs(os.path.dirname(path), exist_ok=True)
    HA.dump(obj, path)
    log(f"wrote {rel(path)}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("p0")
    p.add_argument("--only", default=None, help="comma-separated prefixes of enc_Lx_twoB_var_L")
    sp.add_parser("runs")
    c = sp.add_parser("cell")
    for k in ("enc", "Lx", "twoB", "var", "L"):
        c.add_argument(k)
    c.add_argument("--trajectories", type=int, default=100)
    c.add_argument("--wmax", default="12", help="comma-separated block widths for the hc_v1 BlockEngine")
    a = ap.parse_args()
    if a.cmd == "cell":
        a.wmax = [int(v) for v in a.wmax.split(",")]
        return cmd_cell(a)
    if a.cmd == "runs":
        return cmd_runs(a)
    return cmd_p0(a)


if __name__ == "__main__":
    sys.exit(main())

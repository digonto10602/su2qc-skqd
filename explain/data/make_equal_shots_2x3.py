#!/usr/bin/env python
"""SKQD at equal shots at 2x3 (dupflux class A): noiseless vs Quantinuum H2-2 vs Helios-1.

Writes explain/data/equal_shots_2x3.json and .js (window.EQS).  Every number on
explain/skqd_tests_2x3_results_v2.html (section "SKQD at equal shots") is read from that file.

Why this exists: report noisy_encodings_skqd_v1/reports/009-skqd-tests-2x3-class-a.md (A1) shows the noisy runs with a
SMALLER E_R - E_0 than the noiseless run, because the noisy shot plan is N_c / f (3.4-6.8x more shots).  Here every
device gets the same number of TOTAL shots per circuit as the noiseless plan, and then a shot scan.

Physics and decoding are NOT reimplemented: helpers of noisy_encodings_skqd_v1/scripts/f_common.py (decode, references,
exact, ritz_point, coarse_state, load_noisy, noiseless_sequences) are used read-only.  Nothing under
noisy_encodings_skqd_v1/results/ is written.

Sampling design (all fixed seeds, see META.seeds):
  per device, sector, repetition r = 0..R-1: every plan circuit's pool of shots is put in a uniformly random order
  (a permutation: sampling WITHOUT replacement); a budget takes the first n_c shots of each circuit; budgets are nested
  inside one repetition (the kept set only grows), independent across repetitions.  n_c = round(m * N_c) where N_c is
  the noiseless plan (results/plan/shot_plan_e.json, N_noiseless) and m the multiplier; the total is sum n_c.
  Panel "total": the first n_c shots of the permuted pool (accepted or not).
  Panel "accepted": the first n_c ACCEPTED shots (those that decode to a codeword of the sector) of the permuted pool.

Run (from the repo root):
  systemd-run --user --scope -p MemoryMax=8G -p MemorySwapMax=0 taskset -c 15-17 nice -n 10 \
    ~/miniforge3/envs/coding/bin/python explain/data/make_equal_shots_2x3.py [--reps 50]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

os.environ["F_NOISY_SOURCE"] = "E"          # workstream E's fresh class A 2x3 samples (explicit switch of f_common)

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
STUDY = os.path.join(REPO, "noisy_encodings_skqd_v1")
sys.path.insert(0, os.path.join(STUDY, "scripts"))

import numpy as np  # noqa: E402

import f_common as F  # noqa: E402

SEED = 20261202                 # base seed; rng for (device d, sector s, panel p, rep r) = default_rng([SEED, d, s, p, r])
DEV = ["noiseless", "quantinuum_h2_2", "quantinuum_helios_1"]
SECT = [("B=0", 0), ("B=1", 2)]
MULTS = [0.1, 0.15, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0]
IMPLAUSIBLE_P = 1e-8            # a decoded state is "implausible" for a circuit if the circuit's exact (noiseless) output
                                # probability of it is below this: the ideal run would essentially never produce it
PLAN_E = os.path.join(STUDY, "results", "plan", "shot_plan_e.json")
QLOG = os.path.join(STUDY, "results", "e", "logs", "queue_e.log")
OUT_JSON = os.path.join(HERE, "equal_shots_2x3.json")
OUT_JS = os.path.join(HERE, "equal_shots_2x3.js")


def rel(p):
    return os.path.relpath(p, REPO)


def sha16(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def stats(v):
    a = np.asarray(v, dtype=float)
    return {"mean": float(a.mean()), "sd": float(a.std(ddof=1)) if len(a) > 1 else 0.0, "median": float(np.median(a)),
            "min": float(a.min()), "max": float(a.max()), "n": int(len(a))}


# ----------------------------------------------------------------------------------------------- inputs
def load_plan():
    d = json.load(open(PLAN_E))
    rows = [r for r in d["rows"] if r["cell"] == "dupflux_classA_2x3" and r["role"] == "plan"]
    plan = {sec: {} for sec, _ in SECT}
    own = {dv: {sec: {} for sec, _ in SECT} for dv in DEV[1:]}
    for r in rows:
        sec = r["sector"]
        if r["device"] == "quantinuum_h2_2":
            plan[sec][r["circuit"]] = int(r["N_noiseless"])
        if r["device"] in own:
            own[r["device"]][sec][r["circuit"]] = int(r["N_noisy"])
    for dv in DEV[1:]:                     # N_noiseless must not depend on the device
        for r in rows:
            if r["device"] == dv:
                assert plan[r["sector"]][r["circuit"]] == int(r["N_noiseless"]), (dv, r["circuit"])
    return plan, own


def load_pools(plan):
    """pool[device][sector][cid] = dict(lab=decoded labels (>=0 accepted), nf=faults per shot or None)."""
    pools = {dv: {sec: {} for sec, _ in SECT} for dv in DEV}
    seqs = F.noiseless_sequences()
    for sec, tb in SECT:
        for cid in plan[sec]:
            pools["noiseless"][sec][cid] = {"lab": F.decode(seqs[cid], tb), "nf": None}
            for dv in DEV[1:]:
                src = F.noisy_source(dv)
                assert src[0] == "E", src
                arr, metas = F.load_noisy(dv, cid, source=src)
                assert all(not m["truncated_by_time_limit"] for m in metas), (dv, cid)
                pools[dv][sec][cid] = {"lab": F.decode(arr["post"], tb), "nf": arr["nf"].astype(np.int64)}
    return pools


def ideal_probs(plan):
    """Exact noiseless output probability of every basis state, per circuit (class A is operator-exact, so the exact
    product formula f_common.coarse_state is its noiseless output; verified to 3e-14 in reports 001/008/009)."""
    out = {}
    for sec, tb in SECT:
        out[sec] = {}
        for cid in plan[sec]:
            _, ref, k = F.parse(cid)
            out[sec][cid] = np.abs(F.coarse_state(tb, ref, k)) ** 2
    return out


# ----------------------------------------------------------------------------------------------- one repetition
def _err(Bset, tb):
    r = F.ritz_point(sorted(Bset), tb, n_levels=1)
    return r


def ritz_row(Ball, Bff, Bpl, tb):
    """Ritz point on the kept set B_all, and on two reduced sets used as controls: B_ff (states seen in fault-free
    shots only) and B_pl (states seen in at least one shot that is not 'implausible')."""
    r = _err(Ball, tb)
    e_ff = r["E_R_minus_E0"] if Bff == Ball else _err(Bff, tb)["E_R_minus_E0"]
    e_pl = r["E_R_minus_E0"] if Bpl == Ball else _err(Bpl, tb)["E_R_minus_E0"]
    return {"err": r["E_R_minus_E0"], "size": r["size"], "r_H": r["r_H"], "w_lo": r["weinstein"][0],
            "inside": bool(r["E0_inside_weinstein"]), "err_ff": e_ff, "size_ff": len(Bff),
            "err_plaus": e_pl, "n_implausible": len(Ball) - len(Bpl), "n_faulty_only": len(Ball) - len(Bff)}


def one_rep(pool, budgets, tb, probs, refs, accepted_only, rng):
    """Nested budgets inside one repetition; budgets = list of {cid: n_c}, each >= the previous one per circuit.
    Returns one dict per budget."""
    cids = list(budgets[0])
    order = {}
    for cid in cids:
        lab = pool[cid]["lab"]
        perm = rng.permutation(len(lab))
        l = lab[perm]
        nf = pool[cid]["nf"]
        nfp = nf[perm] if nf is not None else np.zeros(len(lab), dtype=np.int64)
        raw_pos = None
        if accepted_only:
            keep = l >= 0
            raw_pos = np.nonzero(keep)[0] + 1          # raw shots consumed when the j-th accepted shot has been drawn
            l, nfp = l[keep], nfp[keep]
        pr = np.where(l >= 0, probs[cid][np.clip(l, 0, None)], 1.0)
        order[cid] = (l, nfp, pr >= IMPLAUSIBLE_P, raw_pos, len(lab))
    Ball, Bff, Bpl = set(refs), set(refs), set(refs)
    done = {cid: 0 for cid in cids}
    out = []
    for bud in budgets:
        tot = acc = ff = raw = 0
        pf = 0.0
        for cid in cids:
            n = int(bud[cid])
            l, nfp, plaus, raw_pos, npool = order[cid]
            if n > len(l):
                raise ValueError(f"pool of {cid} too small: need {n}, have {len(l)}")
            if n < done[cid]:
                raise ValueError("budgets must be nested (non-decreasing per circuit)")
            a, b = done[cid], n
            seg, sff, spl = l[a:b], nfp[a:b] == 0, plaus[a:b]
            ok = seg >= 0
            Ball.update(int(x) for x in seg[ok])
            Bff.update(int(x) for x in seg[ok & sff])
            Bpl.update(int(x) for x in seg[ok & spl])
            done[cid] = n
            tot += n
            raw += int(raw_pos[n - 1]) if (raw_pos is not None and n > 0) else n
            pf = max(pf, n / len(l))
            acc += int((l[:n] >= 0).sum())
            ff += int((nfp[:n] == 0).sum())
        row = ritz_row(Ball, Bff, Bpl, tb)
        row.update({"total": tot, "accepted": acc, "fault_free": ff, "raw_shots": raw, "pool_frac_max": pf})
        out.append(row)
    return out


def max_mult(pool, plan_sec, accepted_only):
    caps = []
    for cid, n in plan_sec.items():
        lab = pool[cid]["lab"]
        caps.append((int((lab >= 0).sum()) if accepted_only else len(lab)) / n)
    return min(caps)


def usable_mults(pool, plan_sec, accepted_only):
    mmax = max_mult(pool, plan_sec, accepted_only)
    ms = []
    for m in MULTS:
        if all(int(round(m * n)) <= (int((pool[c]["lab"] >= 0).sum()) if accepted_only else len(pool[c]["lab"]))
               for c, n in plan_sec.items()):
            ms.append(m)
    return ms, mmax


def summarize(reps, mults, plan_sec):
    rows = []
    for j, m in enumerate(mults):
        col = [r[j] for r in reps]
        tot = col[0]["total"]
        assert all(c["total"] == tot for c in col)
        rows.append({
            "m": m, "total": tot,
            "err": stats([c["err"] for c in col]),
            "err_ff": stats([c["err_ff"] for c in col]),
            "err_plaus": stats([c["err_plaus"] for c in col]),
            "size": stats([c["size"] for c in col]),
            "size_ff": stats([c["size_ff"] for c in col]),
            "n_implausible": stats([c["n_implausible"] for c in col]),
            "n_faulty_only": stats([c["n_faulty_only"] for c in col]),
            "acc_frac": stats([c["accepted"] / c["total"] for c in col]),
            "acc_count": stats([c["accepted"] for c in col]),
            "ff_frac": stats([c["fault_free"] / c["total"] for c in col]),
            "raw_shots": stats([c["raw_shots"] for c in col]),
            "pool_frac_max": stats([c["pool_frac_max"] for c in col])["mean"],
            "r_H": stats([c["r_H"] for c in col]),
            "w_lo": stats([c["w_lo"] for c in col]),
            "inside_frac": float(np.mean([c["inside"] for c in col])),
        })
    return rows


# ----------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=50)
    ap.add_argument("--quick", action="store_true", help="R=3 test run (writes the same files)")
    a = ap.parse_args()
    R = 3 if a.quick else a.reps
    t0 = time.time()

    plan, own = load_plan()
    pools = load_pools(plan)
    t_load = time.time() - t0
    probs = ideal_probs(plan)
    exact = {sec: F.exact(tb) for sec, tb in SECT}
    E0 = {sec: float(exact[sec]["E"][0]) for sec, _ in SECT}
    E1 = {sec: float(exact[sec]["E"][1]) for sec, _ in SECT}
    phys = json.load(open(os.path.join(STUDY, "results", "f", "physics.json")))
    E0_cross = {sec: float(phys["exact"][sec]["E"][0]) for sec, _ in SECT}
    for sec, _ in SECT:
        assert abs(E0[sec] - E0_cross[sec]) < 1e-9, (sec, E0[sec], E0_cross[sec])
    refs = {sec: F.references(tb) for sec, tb in SECT}
    tb_of = dict(SECT)

    # ---- checks: reproduce report 009's noiseless plan point from the same stored samples (prefix draw)
    check009 = {}
    seqs_lab = {sec: {cid: pools["noiseless"][sec][cid]["lab"] for cid in plan[sec]} for sec, _ in SECT}
    for sec, tb in SECT:
        p009, _ = F.noiseless_plan_f1(sec)
        assert p009 == plan[sec], "noiseless per-circuit plan differs between compressed_noiseless_v1 and shot_plan_e"
        B, cnt = F.support_from(seqs_lab[sec], plan[sec], tb)
        r = F.ritz_point(B, tb, n_levels=1)
        check009[sec] = {"E_R_minus_E0": r["E_R_minus_E0"], "size": r["size"], "shots": cnt["shots"],
                         "report_009_A1": {"B=0": 1.171e-3, "B=1": 1.522e-3}[sec],
                         "note": "first N_c shots of compressed_noiseless_v1 sequences.npz, as report 009 A1"}

    # ---- pool statistics (whole pools, all shots)
    pool_stats = {}
    for dv in DEV:
        pool_stats[dv] = {}
        for sec, tb in SECT:
            sh = acc = ff = 0
            seen, seen_pl, seen_ff = set(), set(), set()
            for cid in plan[sec]:
                p = pools[dv][sec][cid]
                l = p["lab"]
                ok = l >= 0
                sh += len(l)
                acc += int(ok.sum())
                nff = (p["nf"] == 0) if p["nf"] is not None else np.ones(len(l), dtype=bool)
                ff += int(nff.sum())
                pl = np.where(ok, probs[sec][cid][np.clip(l, 0, None)], 1.0) >= IMPLAUSIBLE_P
                seen.update(int(x) for x in l[ok])
                seen_pl.update(int(x) for x in l[ok & pl])
                seen_ff.update(int(x) for x in l[ok & nff])
            pool_stats[dv][sec] = {
                "shots": sh, "accepted": acc, "acc_frac": acc / sh, "ff_frac": ff / sh,
                "distinct_accepted_states": len(seen), "distinct_in_fault_free_shots": len(seen_ff),
                "distinct_only_implausible": len(seen - seen_pl),
                "min_pool_over_plan": min(len(pools[dv][sec][c]["lab"]) / plan[sec][c] for c in plan[sec]),
                "min_accepted_pool_over_plan": min(int((pools[dv][sec][c]["lab"] >= 0).sum()) / plan[sec][c]
                                                   for c in plan[sec])}

    # ---- scans
    curves = {"total": {}, "accepted": {}}
    own_pt = {}
    mults_used = {"total": {}, "accepted": {}}
    for si, (sec, tb) in enumerate(SECT):
        for panel, acc_only in (("total", False), ("accepted", True)):
            curves[panel][sec] = {}
            mults_used[panel][sec] = {}
            for di, dv in enumerate(DEV):
                if panel == "accepted" and dv == "noiseless":
                    curves[panel][sec][dv] = curves["total"][sec][dv]       # every noiseless shot is accepted
                    mults_used[panel][sec][dv] = mults_used["total"][sec][dv]
                    continue
                ms, mmax = usable_mults(pools[dv][sec], plan[sec], acc_only)
                mults_used[panel][sec][dv] = {"mults": ms, "m_max_pool": mmax}
                reps = []
                for r in range(R):
                    rng = np.random.default_rng([SEED, di, si, 0 if panel == "total" else 1, r])
                    buds = [{c: int(round(m * n)) for c, n in plan[sec].items()} for m in ms]
                    reps.append(one_rep(pools[dv][sec], buds, tb, probs[sec], refs[sec], acc_only, rng))
                curves[panel][sec][dv] = summarize(reps, ms, plan[sec])
                print(f"[{time.time() - t0:7.1f}s] {panel:8s} {sec} {dv:20s} R={R} m={ms[0]}..{ms[-1]}", flush=True)
        # the device's own plan (N_c / f, report 009's rule) as a non-proportional point, same sampling without replacement
        own_pt[sec] = {}
        for di, dv in enumerate(DEV[1:], start=1):
            reps = []
            for r in range(R):
                rng = np.random.default_rng([SEED, di, si, 2, r])
                reps.append(one_rep(pools[dv][sec], [own[dv][sec]], tb, probs[sec], refs[sec], False, rng))
            own_pt[sec][dv] = summarize(reps, [None], plan[sec])[0]
            own_pt[sec][dv]["m"] = own_pt[sec][dv]["total"] / sum(plan[sec].values())
            print(f"[{time.time() - t0:7.1f}s] own plan {sec} {dv}", flush=True)

    # ---- headline table (m = 1, equal total shots)
    headline = {sec: {dv: dict(next(r for r in curves["total"][sec][dv] if r["m"] == 1.0)) for dv in DEV} for sec, _ in SECT}
    for sec, _ in SECT:
        nl = headline[sec]["noiseless"]["err"]
        for dv in DEV:
            e = headline[sec][dv]["err"]
            headline[sec][dv]["ratio_to_noiseless"] = e["mean"] / nl["mean"]
            headline[sec][dv]["separation_in_combined_sd"] = (e["mean"] - nl["mean"]) / float(np.hypot(e["sd"], nl["sd"]))

    try:
        qlast = open(QLOG).read().strip().splitlines()[-1]
    except Exception as exc:
        qlast = f"unavailable: {exc}"
    prov = F.provenance()
    meta = {
        "what": "SKQD at equal shots, 2x3 dupflux class A: noiseless vs Quantinuum H2-2 vs Helios-1",
        "generator": "explain/data/make_equal_shots_2x3.py", "command": prov["command"],
        "generated_utc": prov["utc"], "repo_git_commit": prov["git_commit"],
        "repo_state": "the study folder noisy_encodings_skqd_v1/ and explain/ are untracked at this commit",
        "machine": prov["machine"], "wall_s": time.time() - t0, "load_s": t_load,
        "R": R, "quick": bool(a.quick),
        "seeds": {"base": SEED, "rule": "numpy default_rng([base, device_index, sector_index, panel_index, rep]); "
                                         "device_index noiseless=0, H2-2=1, Helios-1=2; sector_index B=0:0, B=1:1; "
                                         "panel_index total=0, accepted=1, own_plan=2",
                  "sampling": "per circuit, one uniform random permutation of the shot pool (without replacement); "
                              "a budget takes the first n_c shots; budgets are nested within a repetition and "
                              "independent across repetitions"},
        "multipliers_grid": MULTS, "multipliers_used": mults_used,
        "implausible_probability_threshold": IMPLAUSIBLE_P,
        "sources": {
            "plan": {"path": rel(PLAN_E), "sha256_16": sha16(PLAN_E),
                     "rows": "cell dupflux_classA_2x3, role plan, k<=4; N_noiseless = N_c; N_noisy = the device's own plan"},
            "noiseless_samples": {"path": "compressed_noiseless_v1/results/2x3/2x3_classA/sequences.npz",
                                  "sha256_16": sha16(os.path.join(F.NOISELESS_DIR, "2x3_classA", "sequences.npz")),
                                  "note": "the samples report 009 uses (Aer, class A circuits)"},
            "noisy_samples": {dv: rel(F.noisy_source(dv)[1]) for dv in DEV[1:]},
            "noisy_samples_note": "workstream E fresh samples, engine 'fast' (a_engine.FastEngine), queue log last line: " + qlast,
            "helpers": ["noisy_encodings_skqd_v1/scripts/f_common.py (decode, references, exact, ritz_point, "
                        "coarse_state, load_noisy, noiseless_sequences, support_from)"],
            "exact_E0": "dense diagonalization of the sector Hamiltonian by f_common.exact (g2=4, m=0.75); "
                        "equals results/f/physics.json exact E to 1e-9 (asserted)"},
        "exact_physics_json_crosscheck": E0_cross,
        "queue_e_last_line": qlast,
    }
    obj = {
        "meta": meta,
        "exact": {"E0": E0, "E1": E1, "dim": {sec: int(len(F.sector(tb))) for sec, tb in SECT}},
        "plan": {sec: {"N_c": plan[sec], "total": int(sum(plan[sec].values())), "n_circuits": len(plan[sec]),
                       "refs": refs[sec]} for sec, _ in SECT},
        "own_plan_totals": {dv: {sec: int(sum(own[dv][sec].values())) for sec, _ in SECT} for dv in DEV[1:]},
        "pool_stats": pool_stats,
        "ideal_states_above_threshold_per_circuit": {sec: {c: int((p[F.sector(tb)] >= IMPLAUSIBLE_P).sum()) for c, p in probs[sec].items()} for sec, tb in SECT},
        "check_report_009_noiseless_prefix": check009,
        "headline_equal_total_shots": headline,
        "own_plan_point": own_pt,
        "curves": curves,
    }
    with open(OUT_JSON, "w") as fh:
        json.dump(obj, fh, indent=1)
    with open(OUT_JS, "w") as fh:
        fh.write("// generated by make_equal_shots_2x3.py; do not edit\nwindow.EQS = " + json.dumps(obj) + ";\n")
    print(f"wrote {OUT_JSON} and {OUT_JS}; wall {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

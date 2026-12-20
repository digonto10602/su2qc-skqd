"""HC10 / P6 driver (tester's own code).  Phases:
  build-2x3-u4 | sim-2x3-u4 | u1-2x3 | build-2x4 | sim-2x4 | trace | negctl | crosscheck
Usage: python p6_run.py <phase> [--only enc] ...   Outputs: results/hc/tester/p6_<phase>.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p6_lib as P                                                  # noqa: E402

STUDY = P.STUDY
TOL = 1e-10                                                         # plan section 2, X1
ENCS = ("dupflux", "spinnet")
ENC_IDX = {"dupflux": 0, "spinnet": 1}
NSETS_2X3 = 2


def seed_of(Lx, enc, case_idx, sign_idx, set_idx):
    return int(61220000 + 100000 * Lx + 10000 * ENC_IDX[enc] + 100 * case_idx + 10 * sign_idx + set_idx)


def parse_uid(uid):
    t = uid.split()
    return {"unit": t[0], "Lx": int(t[1][2]), "start": t[2] if t[0] in ("U3", "U4") else None,
            "variant": t[3] if t[0] in ("U3", "U4") else t[2], "L": int(t[-1].split("=")[1]) if t[0] in ("U3", "U4")
            else {"U1": 1, "U2": 2}[t[0]]}


def start_cases(enc, Lx):
    """All frozen start-exact cases (U3 = U4 with L = 1 as named in the family, and U4) x sign patterns."""
    h = P.read_header(enc, Lx)
    out = []
    for ci, (uid, cs) in enumerate(sorted(h["cases"].items())):
        pu = parse_uid(uid)
        if pu["unit"] not in ("U3", "U4"):
            continue
        for si, (sk, sp_) in enumerate(sorted(cs["sign_patterns"].items())):
            out.append({"enc": enc, "Lx": Lx, "uid": uid, "case_idx": ci, "sign_idx": si, "signs": json.loads(sk),
                        "labels": list(cs["angle_labels"]), "sp": sp_, **pu})
    return out


def jobs_for(cases, nsets):
    jobs = []
    for c in cases:
        for s in range(nsets):
            seed = seed_of(c["Lx"], c["enc"], c["case_idx"], c["sign_idx"], s)
            ang = P.fresh_angles(seed, c["labels"])
            jobs.append({"key": f"{c['enc']}|{c['uid']}|{c['signs']}|f{s}", "enc": c["enc"], "Lx": c["Lx"],
                         "uid": c["uid"], "signs": c["signs"], "angles": ang, "seed": seed, "set": f"f{s}"})
    return jobs


def n_wires_of(ir):
    return max(q for _, qs, _ in ir for q in qs) + 1


def reg_size(T, ir):
    """register = all touched wires and every bit of every codeword (an untouched high wire stays 0)."""
    return max(n_wires_of(ir), int(T.codes.max()).bit_length())


def check_start_exact(T, c, ir, angles, label, threads, extra=None):
    n = reg_size(T, ir)
    qc = P.to_qiskit(ir, n)
    psi, secs = P.run_aer(qc, threads)
    start = c["start"]
    twoB = 0 if start == "B0" else 2
    tgt = T.ansatz_state(start, c["signs"], c["variant"], c["L"], angles)
    cmp_ = T.compare(psi, twoB, tgt)
    rec = {"enc": c["enc"], "Lx": c["Lx"], "unit": c["uid"], "signs": c["signs"], "set": label,
           "angles": angles, "n_gates": len(ir), "n_wires": n, "aer_s": secs, **cmp_,
           "pass": bool(cmp_["l2_distance"] <= TOL and cmp_["L_nc"] <= 1e-18 + TOL ** 2 and cmp_["L_sec"] <= TOL ** 2)}
    if extra:
        rec.update(extra)
    return rec


def header_block(phase, **kw):
    return P.provenance(phase=phase, tolerance_X1=TOL, **kw)


# ---------------------------------------------------------------------------------------------- phases
def phase_build_2x3_u4(a):
    cases = [c for enc in ENCS for c in start_cases(enc, 3)]
    jobs = jobs_for(cases, NSETS_2X3)
    t0 = time.time()
    r = P.build_many(jobs, a.workers)
    P.dump({"provenance": header_block("build-2x3-u4"), "n_jobs": len(jobs), "wall_s": time.time() - t0,
            "builds": r}, os.path.join(HERE, "p6_build_2x3_u4.json"))
    print("built", len(r), "circuits in", round(time.time() - t0), "s")


def phase_sim_2x3_u4(a):
    recs = []
    t0 = time.time()
    for enc in ENCS:
        T = P.Target(enc, 3)
        h = P.read_header(enc, 3)
        cases = start_cases(enc, 3)
        jobs = {j["key"]: j for j in jobs_for(cases, NSETS_2X3)}
        for c in cases:
            sp_ = c["sp"]
            # (1) the frozen reference circuit at its record angles, read from the file (sha256 of the file checked)
            path = os.path.join(P.FROZEN, f"{enc}_2x3", sp_["file"])
            blob = open(path, "rb").read()
            fsha = hashlib.sha256(blob).hexdigest()
            ir = P.read_ir_file(enc, 3, sp_["file"])
            rec = check_start_exact(T, c, ir, sp_["angles"], "ref", a.threads,
                                    {"file_sha256": fsha, "file_sha256_matches_header": fsha == sp_["file_sha256"],
                                     "seed": None})
            recs.append(rec)
            # (2) fresh seeded angle sets (rebuilt from the frozen recipe)
            for s in range(NSETS_2X3):
                key = f"{enc}|{c['uid']}|{c['signs']}|f{s}"
                j = jobs[key]
                ir, brec = P.load_fresh(j)
                rec = check_start_exact(T, c, ir, j["angles"], f"f{s}", a.threads,
                                        {"seed": j["seed"], "cache_key": brec["cache_key"], "seed_rule": "default_rng(61220000+100000*Lx+10000*enc+100*case_idx+10*sign_idx+set); U[-pi,pi] per label"})
                recs.append(rec)
            w = max(r["l2_distance"] for r in recs if r["unit"] == c["uid"] and r["signs"] == c["signs"])
            print(f"{enc} {c['uid']} {c['signs']}: worst l2 {w:.2e}", flush=True)
    worst = max(r["l2_distance"] for r in recs)
    out = {"provenance": header_block("sim-2x3-u4", engine="qiskit-aer AerSimulator statevector double"),
           "n_circuit_runs": len(recs), "n_pass": sum(r["pass"] for r in recs), "worst_l2": worst,
           "worst_max_abs": max(r["max_abs_codeword"] for r in recs),
           "worst_L_nc": max(r["L_nc"] for r in recs), "worst_L_sec": max(r["L_sec"] for r in recs),
           "wall_s": time.time() - t0, "records": recs}
    P.dump(out, os.path.join(HERE, "p6_sim_2x3_u4.json"))
    print("2x3 U3/U4: runs", len(recs), "pass", out["n_pass"], "worst l2", worst)


def pick_columns(T, twoB, variant, L, angles, rng, ncol):
    """Seeded two-state columns in sector twoB that the unit really moves (distance to input >= 0.1)."""
    idx = T.sec[twoB]["idx"]
    out = []
    tries = 0
    while len(out) < ncol and tries < 200:
        tries += 1
        ia, ib = rng.choice(len(idx), 2, replace=False)
        ca, cb = int(T.codes[idx[ia]]), int(T.codes[idx[ib]])
        al = float(rng.uniform(0.2, 1.3))
        chi = float(rng.uniform(-np.pi, np.pi))
        pre, info = P.two_state_prefix(ca, cb, al, None, chi, T.n_reg)
        v = P.column_vector(T, twoB, ca, cb, info)
        tv = T.unit_state(twoB, variant, L, angles, v)
        moved = float(np.linalg.norm(tv - v * (np.vdot(v, tv) / np.vdot(v, v))))
        if moved >= 0.1:
            out.append({"prefix": pre, "vec": v, "target": tv, "info": {"codes": [ca, cb], "alpha": al, "chi": chi,
                                                                       "moved": moved, "basis_pos": [int(ia), int(ib)]}})
    if len(out) < ncol:
        raise RuntimeError("could not find enough columns that the unit moves")
    return out


def check_u1(T, enc, Lx, uid, angles, ir, ncol_per_sector, seed, threads, basis_cols=0):
    pu = parse_uid(uid)
    n = reg_size(T, ir)
    T.n_reg = n
    rng = np.random.default_rng(seed)
    recs = []
    phase_ref = None
    for twoB in (0, 2):
        cols = pick_columns(T, twoB, pu["variant"], pu["L"], angles, rng, ncol_per_sector)
        for ci, col in enumerate(cols):
            qc = P.to_qiskit(ir, n, prefix=col["prefix"])
            psi, secs = P.run_aer(qc, threads)
            own_phase = T.compare(psi, twoB, col["target"])["phase"]
            if phase_ref is None:
                phase_ref = own_phase
            cmp_ = T.compare(psi, twoB, col["target"], phase_ref=phase_ref)
            recs.append({"enc": enc, "Lx": Lx, "unit": uid, "twoB": twoB, "column": ci, "aer_s": secs,
                         "own_phase": own_phase, "shared_phase": phase_ref, "n_gates": len(ir), "n_wires": n,
                         **col["info"], **cmp_, "pass": bool(cmp_["l2_distance"] <= TOL)})
            print(f"   {enc} {uid} B{twoB//2} col{ci}: l2 {cmp_['l2_distance']:.2e} (own phase {own_phase:.6f}, shared {phase_ref:.6f}) {secs:.1f}s", flush=True)
    return recs


def u1_jobs(Lx, nsets=1):
    jobs = []
    for enc in ENCS:
        h = P.read_header(enc, Lx)
        for ci, (uid, cs) in enumerate(sorted(h["cases"].items())):
            if not uid.startswith("U1"):
                continue
            for s in range(nsets):
                seed = seed_of(Lx, enc, 50 + ci, 0, s)
                ang = P.fresh_angles(seed, cs["angle_labels"])
                jobs.append({"key": f"{enc}|{uid}|[]|f{s}", "enc": enc, "Lx": Lx, "uid": uid, "signs": [],
                             "angles": ang, "seed": seed, "set": f"f{s}"})
    return jobs


def phase_u1_2x3(a):
    jobs = u1_jobs(3)
    t0 = time.time()
    P.build_many(jobs, a.workers) if a.build else None
    recs = []
    Ts = {}
    for j in jobs:
        T = Ts.setdefault(j["enc"], P.Target(j["enc"], 3))
        ir, brec = P.load_fresh(j)
        recs += check_u1(T, j["enc"], 3, j["uid"], j["angles"], ir, a.ncol, j["seed"] + 7, a.threads)
        for r in recs[-2 * a.ncol:]:
            r.update({"seed": j["seed"], "set": j["set"], "angles": j["angles"]})
    worst = max(r["l2_distance"] for r in recs)
    P.dump({"provenance": header_block("u1-2x3"), "n_runs": len(recs), "n_pass": sum(r["pass"] for r in recs),
            "worst_l2": worst, "wall_s": time.time() - t0, "records": recs}, os.path.join(HERE, "p6_u1_2x3.json"))
    print("U1 2x3: runs", len(recs), "worst l2", worst)


# 2x4 selection (the plan asks for one U1 and one U4 per encoding; the extras are listed in the report)
SEL_2X4 = {
    "dupflux": {"u1": ["U1 2x4 HD", "U1 2x4 HPD"], "u4": [("U4 2x4 B1 HD L=2", [1, -1]), ("U4 2x4 B0 HD L=2", [])]},
    "spinnet": {"u1": ["U1 2x4 HD", "U1 2x4 HPD"], "u4": [("U4 2x4 B1 HD L=2", [1, -1]), ("U4 2x4 B0 HPD L=3", []),
                                                           ("U4 2x4 B1 HPD L=3", [-1, -1])]},
}


def jobs_2x4(encs):
    jobs = []
    for enc in encs:
        h = P.read_header(enc, 4)
        for uid in SEL_2X4[enc]["u1"]:
            cs = h["cases"][uid]
            ci = sorted(h["cases"]).index(uid)
            seed = seed_of(4, enc, ci, 0, 0)
            jobs.append({"key": f"{enc}|{uid}|[]|f0", "enc": enc, "Lx": 4, "uid": uid, "signs": [],
                         "angles": P.fresh_angles(seed, cs["angle_labels"]), "seed": seed, "set": "f0", "kind": "u1"})
        for uid, signs in SEL_2X4[enc]["u4"]:
            cs = h["cases"][uid]
            ci = sorted(h["cases"]).index(uid)
            seed = seed_of(4, enc, ci, sorted(cs["sign_patterns"]).index(str(signs)), 0)
            jobs.append({"key": f"{enc}|{uid}|{signs}|f0", "enc": enc, "Lx": 4, "uid": uid, "signs": signs,
                         "angles": P.fresh_angles(seed, cs["angle_labels"]), "seed": seed, "set": "f0", "kind": "u4"})
    return jobs


def phase_build_2x4(a):
    jobs = jobs_2x4(a.encs)
    t0 = time.time()
    r = P.build_many(jobs, a.workers)
    P.dump({"provenance": header_block("build-2x4"), "jobs": [{k: v for k, v in j.items()} for j in jobs],
            "builds": r, "wall_s": time.time() - t0}, os.path.join(HERE, f"p6_build_2x4_{'_'.join(a.encs)}.json"))
    print("built", len(r), "in", round(time.time() - t0), "s")


def phase_sim_2x4(a):
    jobs = jobs_2x4(a.encs)
    recs = []
    t0 = time.time()
    for enc in a.encs:
        T = P.Target(enc, 4)
        h = P.read_header(enc, 4)
        for j in [x for x in jobs if x["enc"] == enc]:
            if a.only and a.only not in j["uid"]:
                continue
            ir, brec = P.load_fresh(j)
            if j["kind"] == "u1":
                rr = check_u1(T, enc, 4, j["uid"], j["angles"], ir, a.ncol, j["seed"] + 7, a.threads)
                for r in rr:
                    r.update({"seed": j["seed"], "set": "f0", "angles": j["angles"], "kind": "u1"})
                recs += rr
            else:
                c = {"enc": enc, "Lx": 4, "uid": j["uid"], "signs": j["signs"], **parse_uid(j["uid"])}
                rec = check_start_exact(T, c, ir, j["angles"], "f0", a.threads,
                                        {"seed": j["seed"], "kind": "u4", "cache_key": brec["cache_key"]})
                recs.append(rec)
                print(f"   {enc} {j['uid']} {j['signs']} f0: l2 {rec['l2_distance']:.2e} {rec['aer_s']:.1f}s", flush=True)
                # and the frozen reference circuit at its record angles (read from file; no rebuild)
                sp_ = h["cases"][j["uid"]]["sign_patterns"][str(j["signs"])]
                if a.ref:
                    irr = P.read_ir_file(enc, 4, sp_["file"])
                    rec = check_start_exact(T, c, irr, sp_["angles"], "ref", a.threads, {"kind": "u4", "seed": None})
                    recs.append(rec)
                    print(f"   {enc} {j['uid']} {j['signs']} ref: l2 {rec['l2_distance']:.2e} {rec['aer_s']:.1f}s", flush=True)
            P.dump({"provenance": header_block("sim-2x4", partial=True), "records": recs},
                   os.path.join(HERE, f"p6_sim_2x4_{'_'.join(a.encs)}{a.tag}.partial.json"))
    P.dump({"provenance": header_block("sim-2x4", engine="qiskit-aer AerSimulator statevector double"),
            "n_runs": len(recs), "n_pass": sum(r["pass"] for r in recs),
            "worst_l2": max(r["l2_distance"] for r in recs), "wall_s": time.time() - t0, "records": recs},
           os.path.join(HERE, f"p6_sim_2x4_{'_'.join(a.encs)}{a.tag}.json"))
    print("2x4: runs", len(recs), "worst l2", max(r["l2_distance"] for r in recs))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--threads", type=int, default=7)
    ap.add_argument("--ncol", type=int, default=2)
    ap.add_argument("--encs", nargs="+", default=list(ENCS))
    ap.add_argument("--only", default=None)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--tag", default="")
    ap.add_argument("--ref", action="store_true")
    a = ap.parse_args()
    {"build-2x3-u4": phase_build_2x3_u4, "sim-2x3-u4": phase_sim_2x3_u4, "u1-2x3": phase_u1_2x3,
     "build-2x4": phase_build_2x4, "sim-2x4": phase_sim_2x4}[a.phase](a)


if __name__ == "__main__":
    main()

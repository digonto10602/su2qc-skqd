"""Step 3.9 -- gate counts and exactness of the general circuits (plan prompts/002 section 5, METHODS sections 8 and 9).

For each (encoding, lattice) the script writes
    <out>/counts/general_<enc>_2x<L>.json   per term and per step: logical counts (cx, n_rot, t_fixed, depth, qubits), ancillas, T(1e-6)
                                           by pygridsynth, CZ all-to-all (Qiskit level 3, seeds 7/8/9: per seed, min / median / max),
                                           construction names; twelve: both hopping constructions as separate rows (structured = default);
                                           spinnet: the package baseline row (CircuitFactory.coarse_step) against data/enc_compare
    <out>/verify/general_<enc>_2x<L>.json   PATTERN-COMPLETE cover (verify.pattern_cover, METHODS section 8; plan 004) of every term in
                                           both sectors at both parameter points -- each term row carries n_columns and n_label_cover (the size
                                           of the old label cover verify.local_cover) -- and the step error for every reference of both sectors (k = 1..4 at 2x2 and 2x3, k = 1 at 2x4); status FAIL if any error
                                           exceeds TOL_EXACT.
Whole-step CZ: one Qiskit transpile of the assembled step circuit per seed with a wall-clock limit (`--step-cz-timeout`); on a timeout the
step CZ is the sum over its circuits and the row carries "cz_mode": "sum_of_terms" (the timed attempt is recorded either way).
Nothing is typed by hand: every number is computed here; the data/enc_compare reference is read from the file.  Provenance is captured once
at the start of the run (fenc.provenance.provenance + derive).

  python scripts/m3_counts.py --enc spinnet twelve lsh --lattice 2 3 [--what counts|verify|both] [--out DIR]
  python scripts/m3_counts.py --dry-run --out /tmp/x      # tiny structural run (never writes into results/)
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
import time

STUDY = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "src"))

import numpy as np  # noqa: E402

import fenc  # noqa: E402,F401
from fenc import counts, ks, terms, verify  # noqa: E402
from fenc.codecs import get_codec  # noqa: E402
from fenc.params import CZ_SEEDS, KMAX, POINTS, TOL_EXACT  # noqa: E402
from fenc.paths import DATA, RESULTS  # noqa: E402
from fenc.provenance import derive, provenance  # noqa: E402
from fenc.terms import term_sequence  # noqa: E402
from fenc.timed_cz import timed_cz as _timed_cz  # noqa: E402

EPS_T = 1e-6
ENC_COMPARE = DATA / "enc_compare" / "dedup_ir_counts.json"


# --------------------------------------------------------------------------------------------- helpers
def _py(x):
    if isinstance(x, dict):
        return {str(k): _py(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_py(v) for v in x]
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.floating):
        return float(x)
    return x


def term_name(kind, index):
    return "diag" if kind == "diag" else f"{kind}{index}"


def hop_constructions(enc):
    """Hopping constructions to report: twelve has two (structured = default); the others one (None = the module's)."""
    return ("structured", "block") if enc == "twelve" else (None,)


def build_one(enc, Lx, kind, index, theta, g2, hop_construction=None):
    if enc == "twelve" and hop_construction is not None:
        from fenc.terms import twelve

        return twelve.build_term(Lx, kind, index, theta, g2, None, "general", hop_construction)
    return terms.build_term(enc, Lx, kind, index, theta, g2)


def make_step(enc, Lx, theta, g2, hop_construction=None):
    """The coarse step circuit list; hop_construction None = the module default (`terms.build_step`); twelve 'block' / 'structured'
    = the plain term list with that hopping core."""
    if enc == "twelve" and hop_construction is not None:
        return [build_one(enc, Lx, k, i, theta, g2, hop_construction) for k, i in term_sequence(Lx)]
    return terms.build_step(enc, Lx, theta, g2)


def assemble(step, n_codec):
    """One circuit on the codec register (wires 0..n_codec-1) followed by shared ancilla wires; every ancilla is |0> before and after
    each term, so the terms may share them."""
    from qiskit import QuantumCircuit

    n_anc = max((tc.n_anc for tc in step), default=0)
    qc = QuantumCircuit(n_codec + n_anc)
    for tc in step:
        qc.compose(tc.circuit, qubits=list(tc.qubits) + list(range(n_codec, n_codec + tc.n_anc)), inplace=True)
    return qc


def cz_stats(per_seed: dict) -> dict:
    v = [int(per_seed[s]["cz"]) for s in sorted(per_seed)]
    return {"min": min(v), "median": statistics.median(v), "max": max(v)}


def cz_row(circuit, seeds):
    per = {}
    for s in seeds:
        r = counts.cz_all_to_all(circuit, s)
        per[int(s)] = {k: r[k] for k in ("cz", "depth", "depth_2q", "n_1q", "rz")}
    return {"per_seed": per, **cz_stats(per)}


def timed_cz(circuit, seed, timeout):
    return _timed_cz(circuit, seed, timeout)


def logical_row(tc_or_circuit):
    c = tc_or_circuit
    m = counts.logical(c)
    return {k: m[k] for k in ("cx", "n_rot", "t_fixed", "depth", "qubits")}


# --------------------------------------------------------------------------------------------- counts
def baseline_row(Lx):
    """Spin-network package baseline: CircuitFactory.coarse_step (package diagonal + hopping + package-synthesised plaquette) on the
    DedupCodec; cx = number of IR 'cx' gates; compared with the data/enc_compare file (read, never typed)."""
    from skqd.circuits_ir import CircuitFactory
    from skqd.krylov import references

    g2 = 4.0
    m = POINTS[g2]
    codec = get_codec("spinnet", Lx)
    f = CircuitFactory(ks.model(Lx), g2, m, codec=codec.dedup)
    dt = ks.reference(Lx, g2, 0)["dt"]
    ref = int(references(ks.model(Lx).basis, 0)[0])
    gates = f.coarse_step(ref, 1, dt)
    by_name = {}
    for name, qs, par in gates:
        key = "unitary1q" if (name == "unitary" and len(qs) == 1) else name
        by_name[key] = by_name.get(key, 0) + 1
    with open(ENC_COMPARE) as fh:
        stored = json.load(fh)["ir_gate_counts"]
    pref = f"2x{Lx}|dedup|circuit|"
    vals = sorted({v["cx"] for k, v in stored.items() if k.startswith(pref)})
    return {"construction": "package CircuitFactory.coarse_step (diag_gates, hop_gates, plaq_gates structured=True) on DedupCodec; IR gate names",
            "cx": by_name.get("cx", 0), "ir_gates": by_name, "g2": g2, "k": 1, "reference_index": ref,
            "enc_compare_file": str(ENC_COMPARE.relative_to(DATA.parent)), "enc_compare_key_prefix": pref,
            "enc_compare_cx_values": vals, "has_reference": bool(vals), "match": (vals == [by_name.get("cx", 0)]) if vals else None}


def run_counts(enc, Lx, opts, prov):
    t0 = time.time()
    g2 = 4.0
    theta = ks.reference(Lx, g2, 0)["dt"]
    codec = get_codec(enc, Lx)
    seq = term_sequence(Lx)
    if opts.dry_run:
        seq = seq[:1] + seq[1:2] + seq[-1:]
    seeds = CZ_SEEDS[:1] if opts.dry_run else CZ_SEEDS
    rows = []
    for kind, index in seq:
        for hc in hop_constructions(enc) if kind == "hop" else (None,):
            t1 = time.time()
            tc = build_one(enc, Lx, kind, index, theta, g2, hc)
            row = {"term": term_name(kind, index), "kind": kind, "index": index,
                   "hop_construction": (hc or ("structured" if enc == "twelve" and kind == "hop" else None)),
                   "default": hc in (None, "structured"), "construction": tc.meta.get("construction"),
                   "logical": logical_row(tc.circuit), "data_qubits": len(tc.qubits), "ancillas": tc.n_anc, "wires": tc.circuit.num_qubits,
                   "T_1e-6": counts.t_count(tc.circuit, EPS_T), "cz_all_to_all": cz_row(tc.circuit, seeds)}
            row["wall_s"] = round(time.time() - t1, 2)
            rows.append(row)
            print(f"[{enc} 2x{Lx}] {row['term']:6s} {row['hop_construction'] or '':10s} cx {row['logical']['cx']:5d} T {row['T_1e-6']:6d} "
                  f"cz {row['cz_all_to_all']['median']}  {row['wall_s']} s", flush=True)
    steps = []
    labels = [(hc, "step" if hc in (None, "structured") else f"step_hop_{hc}") for hc in hop_constructions(enc)]
    for hc, label in labels:
        t1 = time.time()
        st = make_step(enc, Lx, theta, g2, None if hc in (None, "structured") else hc)
        circuits = [{"kind": tc.meta.get("kind"), "index": tc.meta.get("index"), "construction": tc.meta.get("construction"),
                     "step_construction": tc.meta.get("step_construction"), "logical": logical_row(tc.circuit),
                     "T_1e-6": counts.t_count(tc.circuit, EPS_T), "ancillas": tc.n_anc, "wires": tc.circuit.num_qubits,
                     "data_qubits": len(tc.qubits)} for tc in st]
        whole = assemble(st, codec.n_qubits)
        wl = logical_row(whole)
        sums = {k: sum(c["logical"][k] for c in circuits) for k in ("cx", "n_rot", "t_fixed")}
        srow = {"label": label, "hop_construction": hc or None, "n_circuits": len(st), "circuits": circuits,
                "logical_whole_step": wl, "logical_sum_of_circuits": sums,
                "logical_additive": all(wl[k] == sums[k] for k in sums),
                "T_1e-6": sum(c["T_1e-6"] for c in circuits), "T_mode": "sum_of_circuits (T_fixed + sum of pygridsynth T per rotation, exact additivity)",
                "ancillas": max(c["ancillas"] for c in circuits), "wires": whole.num_qubits}
        # CZ of the circuits (sum over the step) at each seed
        per_circ = {s: 0 for s in seeds}
        for tc in st:
            for s in seeds:
                per_circ[s] += int(counts.cz_all_to_all(tc.circuit, s)["cz"])
        srow["cz_sum_of_terms"] = {"per_seed": {int(s): per_circ[s] for s in seeds}, **cz_stats({s: {"cz": per_circ[s]} for s in seeds})}
        attempt = {"timeout_s": opts.step_cz_timeout, "seeds": {}}
        if opts.dry_run or opts.step_cz_timeout <= 0:
            srow["cz_mode"], attempt["skipped"] = "sum_of_terms", ("dry run" if opts.dry_run else "timeout 0")
        else:
            whole_res, mode = {}, "whole_step"
            for s in seeds:
                res, status, secs = timed_cz(whole, s, opts.step_cz_timeout)
                attempt["seeds"][int(s)] = {"status": status, "seconds": round(secs, 1)}
                if res is None:
                    mode = "sum_of_terms"
                    break
                whole_res[int(s)] = {k: res[k] for k in ("cz", "depth", "depth_2q", "n_1q", "rz")}
            srow["cz_mode"] = mode
            if mode == "whole_step":
                srow["cz_whole_step"] = {"per_seed": whole_res, **cz_stats(whole_res)}
        srow["cz_attempt"] = attempt
        srow["cz"] = srow["cz_whole_step"] if srow["cz_mode"] == "whole_step" else srow["cz_sum_of_terms"]
        srow["wall_s"] = round(time.time() - t1, 1)
        steps.append(srow)
        print(f"[{enc} 2x{Lx}] {label}: cx {wl['cx']} T {srow['T_1e-6']} cz {srow['cz']['median']} ({srow['cz_mode']})  {srow['wall_s']} s", flush=True)
    out = {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": "general", "g2": g2, "m": POINTS[g2], "theta": theta,
                                                  "theta_rule": "dt of the B = 0 sector at g2 = 4 (counts do not depend on the angle; T(eps) does)",
                                                  "eps_T": EPS_T, "cz_seeds": list(seeds), "step_cz_timeout_s": opts.step_cz_timeout,
                                                  "dry_run": opts.dry_run}),
           "encoding": enc, "Lx": Lx, "variant": "general", "n_qubits": codec.n_qubits, "terms": rows, "steps": steps}
    checks = {"provenance": not prov["provenance_errors"], "step_logical_additive": all(s["logical_additive"] for s in steps),
              "n_rows": len(rows) == sum(len(hop_constructions(enc)) if k == "hop" else 1 for k, _ in seq)}
    if enc == "spinnet":
        out["baseline_package_synthesis"] = b = baseline_row(Lx)
        checks["baseline_matches_enc_compare"] = (b["match"] is True) if b["has_reference"] else True
    out["summary"] = {"checks": checks, "status": "PASS" if all(checks.values()) else "FAIL", "wall_s": round(time.time() - t0, 1)}
    return out


# --------------------------------------------------------------------------------------------- verify
COVER = "pattern-complete cover (METHODS section 8), sectors 2B = 0 and 2"          # plan 004 section 4; the old label cover is `n_label_cover`


def run_verify(enc, Lx, opts, prov):
    from skqd.krylov import references

    t0 = time.time()
    codec = get_codec(enc, Lx)
    M = ks.model(Lx)
    seq = term_sequence(Lx)
    if opts.dry_run:
        seq = seq[:1] + seq[1:2] + seq[-1:]
    points = list(POINTS.items())
    rows, worst = [], 0.0
    for g2, m in points[: 1 if opts.dry_run else None]:
        theta = ks.reference(Lx, g2, 0)["dt"]
        for kind, index in seq:
            n_label = len(verify.local_cover(Lx, kind, index, (0, 2)))          # size of the old (label) cover, always the full one
            for hc in hop_constructions(enc) if kind == "hop" else (None,):
                t1 = time.time()
                tc = build_one(enc, Lx, kind, index, theta, g2, hc)
                cols = verify.pattern_cover(codec, tc, Lx, kind, index, (0, 2), limit=4 if opts.dry_run else None)
                err = verify.term_error(codec, tc, Lx, kind, index, theta, g2, m, cols)
                worst = max(worst, err)
                rows.append({"g2": g2, "m": m, "theta": theta, "term": term_name(kind, index), "hop_construction": hc or (
                    "structured" if enc == "twelve" and kind == "hop" else None), "n_columns": len(cols),
                    "n_label_cover": n_label, "error": err, "wall_s": round(time.time() - t1, 2)})
                print(f"[{enc} 2x{Lx}] verify g2={g2} {rows[-1]['term']:6s} {rows[-1]['hop_construction'] or '':10s} cols {len(cols):5d} "
                      f"err {err:.2e}  {rows[-1]['wall_s']} s", flush=True)
    step_rows = []
    kmax = KMAX if Lx <= 3 else 1
    for g2, m in points[: 1 if opts.dry_run else None]:
        for twoB in (0, 2):
            dt = ks.reference(Lx, g2, twoB)["dt"]
            refs = [int(r) for r in references(M.basis, twoB)]
            if opts.dry_run:
                refs, kmax = refs[:1], 1
            for k in range(1, kmax + 1):
                t1 = time.time()
                step = terms.build_step(enc, Lx, k * dt, g2)
                err, per = verify.step_error(codec, step, Lx, refs, k * dt, g2, m)
                worst = max(worst, err)
                step_rows.append({"g2": g2, "m": m, "twoB": twoB, "k": k, "theta": k * dt, "references": refs, "error": err,
                                  "error_per_reference": per, "wall_s": round(time.time() - t1, 1)})
                print(f"[{enc} 2x{Lx}] verify step g2={g2} 2B={twoB} k={k} refs {len(refs)} err {err:.2e}  {step_rows[-1]['wall_s']} s", flush=True)
    checks = {"all_errors_within_tol": worst <= TOL_EXACT, "provenance": not prov["provenance_errors"]}
    out = {"provenance": derive(prov, parameters={"encoding": enc, "Lx": Lx, "variant": "general", "points": {str(g): mm for g, mm in POINTS.items()},
                                                  "cover": COVER if not opts.dry_run else "dry run: first 4 columns",
                                                  "theta_rule": "term: dt of B = 0 at each point; step: k dt of the sector at each point, k = 1..%d" % kmax,
                                                  "tol": TOL_EXACT, "dry_run": opts.dry_run}),
           "encoding": enc, "Lx": Lx, "variant": "general", "terms": rows, "steps": step_rows,
           "summary": {"max_error": worst, "tol": TOL_EXACT, "checks": checks, "status": "PASS" if all(checks.values()) else "FAIL",
                       "wall_s": round(time.time() - t0, 1)}}
    return out


# --------------------------------------------------------------------------------------------- main
def parse(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--enc", nargs="+", default=["twelve", "spinnet", "lsh"], choices=["twelve", "spinnet", "lsh"])
    ap.add_argument("--lattice", nargs="+", type=int, default=[2, 3, 4], choices=[2, 3, 4])
    ap.add_argument("--what", default="both", choices=["counts", "verify", "both"])
    ap.add_argument("--out", type=pathlib.Path, default=RESULTS, help="output root (counts/ and verify/ below it); default results/")
    ap.add_argument("--step-cz-timeout", type=float, default=600.0, help="seconds per seed for the whole-step transpile (0 = skip)")
    ap.add_argument("--dry-run", action="store_true", help="tiny structural run: 3 terms, seed 7, first reference, k = 1; needs --out != results/")
    return ap.parse_args(argv)


def main(argv=None) -> int:
    opts = parse(argv)
    if opts.dry_run and opts.out.resolve() == RESULTS.resolve():
        raise SystemExit("--dry-run must not write into results/ (give --out)")
    command = "python scripts/m3_counts.py " + " ".join(sys.argv[1:] if argv is None else argv)
    # provenance once, at the start, before any output is written
    prov = provenance(command=command, parameters={"encodings": opts.enc, "lattices": opts.lattice, "what": opts.what},
                      seeds={"cz_transpiler_seeds": list(CZ_SEEDS)}, files=[pathlib.Path(__file__)])
    status = 0
    for Lx in opts.lattice:
        for enc in opts.enc:
            for what, fn in (("counts", run_counts), ("verify", run_verify)):
                if opts.what not in (what, "both"):
                    continue
                res = fn(enc, Lx, opts, prov)
                path = opts.out / what / f"general_{enc}_2x{Lx}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "w") as fh:
                    json.dump(_py(res), fh, indent=1)
                print(f"wrote {path}: {res['summary']['status']}  ({res['summary']['wall_s']} s)", flush=True)
                if res["summary"]["status"] != "PASS":
                    status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())

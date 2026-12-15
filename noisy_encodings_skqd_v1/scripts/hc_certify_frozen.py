"""Workstream HC, step HC7: minimum-support certificates of the multiplexors of the frozen family hc_v1 (plan section
1 item 2 "Certificates inside the construction class", section 7 row HC7 "certificates of new multiplexors").

  python scripts/hc_certify_frozen.py [--jobs 5 --cores 0 1 2 3 4] [--encodings ...] [--lattices ...]
                                      [--units "<unit id>" ...] [--solve] [--out JSON]

Collection.  Every frozen circuit (unit x sign pattern, compress_h/frozen/hc_v1) is rebuilt at its reference angles
by the build worker of the A6 path (hc_evaluate._worker: same job, same environment, fresh program modules per job)
with the collection hooks of scripts/hc_certify.py installed (certify_family.py's hooks: c2x4 linsynth.lin_two_level,
linsynth.sw_two_level, sparsemux.sw_two_level called with a `stats` list).  The rebuilt circuit must have the frozen
IR sha256 (otherwise the run FAILS: the multiplexors would not be those of the frozen circuit).  The multiplexors are
those synthesised by the segment programs, BEFORE the adopted passes (a pass may later merge or re-route their gates;
the certificate bounds the Walsh support of the table as synthesised, not the final gate count).

Certificates.  For every captured multiplexor with a reduced angle table, the minimum Walsh support of the genie study
(c2x4.certify.min_walsh_support, manual section 3f; a mixed-integer program, numerical, solver trusted, not Lean),
keyed as c2x4.certify.cached_min_walsh_support with the time limit of the lattice's baseline run
(results/hc/certify/baseline.json): `baseline` when the table is one of the H3 baseline's (HC2), `study_cache` when
the genie study's cache holds it (read only), otherwise `new`: solved only with --solve (into a private cache, never
into the study), else reported `not_solved`.  Tables of the same key are solved once.

Writes results/hc/certify/hc_v1.json (or --out).  Exit 0 when every rebuilt circuit matched its frozen IR sha256.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import resource
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
sys.path.insert(0, HERE)

import hc_common as C                                             # noqa: E402
import hc_units as U                                              # noqa: E402

OUT = pathlib.Path(C.RESULTS) / "certify" / "hc_v1.json"
BASELINE = pathlib.Path(C.RESULTS) / "certify" / "baseline.json"


# ------------------------------------------------------------------------------------------------ worker side
def collect_worker(spec_path, out_path, meta_path, progress_path, stats_path):
    """hc_evaluate._worker with the collection hooks installed; the multiplexor records of job i go to stats[i]."""
    import hc_evaluate as E
    import hc_certify as HCERT
    stats_fh = open(stats_path, "w")                     # opened before the worker's guard is installed
    hooks = HCERT.Hooks()
    marks = []
    orig = E._build_one

    def build_one(job, prog, i, j, jm, HCX, irs):
        n0 = len(hooks.collect)
        try:
            return orig(job, prog, i, j, jm, HCX, irs)
        finally:
            marks.append((i, n0, len(hooks.collect)))

    E._build_one = build_one
    with hooks:
        E._worker(None, spec_path, out_path, meta_path, progress_path)
    per = {}
    for i, a, b in marks:
        per[str(i)] = [_plain(s) for s in hooks.collect[a:b]]
    stats_fh.write(json.dumps(per))
    stats_fh.close()


def _plain(s):
    import numpy as np
    if isinstance(s, dict):
        return {k: _plain(v) for k, v in s.items()}
    if isinstance(s, (list, tuple)):
        return [_plain(v) for v in s]
    if isinstance(s, np.ndarray):
        return _plain(s.tolist())
    if isinstance(s, np.generic):
        return s.item()
    return s


# ------------------------------------------------------------------------------------------------ parent side
def frozen_jobs(enc, Lx, units, root=None):
    import hc_circuits as HCC
    import hc_evaluate as E
    h = HCC.header(enc, Lx, root)
    out = []
    for uid, cs in h["cases"].items():
        if units and uid not in units:
            continue
        case = U.get_case(cs["task"], cs["case"])
        HCC._check_programs(cs)
        for sk, sp in cs["sign_patterns"].items():
            ang = U.angle_set(case, cs["reference_set"]["set_index"])
            if {k: v for k, v in ang.items() if not k.startswith("_")} != sp["angles"]:
                raise RuntimeError(f"{uid} {sk}: reference angles differ from hc_units.angle_set")
            job = {"case": case.key, "tag": f"certify {uid} signs={sp['signs']}", "signs": sp["signs"],
                   "angles": ang}
            out.append({"encoding": enc, "Lx": Lx, "unit": uid, "signs": sp["signs"], "ir_sha256": sp["ir_sha256"],
                        "job": E.assembly_job(job, case, HCC.spec_of(cs))})
    return out


def run_collect(items, n_workers, cores, log):
    """Collector subprocesses (one per chunk, at most n_workers at a time, pinned to cores[k % len(cores)])."""
    import hc_evaluate as E
    jobs = [it["job"] for it in items]
    chunks = E.assembly_chunks(jobs, n_workers)
    prctl, parent = E._libc_prctl(), os.getpid()
    lim = E.build_mem_limit_bytes()
    results, running, pending = {}, [], list(enumerate(chunks))
    t0 = time.time()

    def start(k, chunk):
        td = tempfile.TemporaryDirectory(prefix="hc-cert-")
        d = pathlib.Path(td.name)
        (d / "cwd").mkdir()
        (d / "jobs.json").write_text(json.dumps({"task": jobs[chunk[0]]["pieces"][0]["task"], "kind": "assemble",
                                                 "jobs": [jobs[i] for i in chunk]}))
        env = {**os.environ, "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(d / "cwd"),
               "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
        core = None if not cores else cores[k % len(cores)]

        def pre():
            E._die_with_parent(prctl, parent)
            if core is not None:
                os.sched_setaffinity(0, {int(core)})
            if lim:
                _, hard = resource.getrlimit(resource.RLIMIT_AS)
                resource.setrlimit(resource.RLIMIT_AS,
                                   (lim if hard == resource.RLIM_INFINITY else min(lim, hard), hard))
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--collect-worker", str(d / "jobs.json"),
                              str(d / "out.json"), str(d / "meta.json"), str(d / "progress.jsonl"),
                              str(d / "stats.json")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             env=env, cwd=str(d / "cwd"), preexec_fn=pre)
        limit = E.BUILD_STARTUP_S + E.BUILD_JOB_LIMIT_S * len(chunk)
        return {"k": k, "chunk": chunk, "td": td, "d": d, "p": p, "t0": time.time(), "limit": limit}

    while pending or running:
        while pending and len(running) < max(1, n_workers):
            k, ch = pending.pop(0)
            running.append(start(k, ch))
        time.sleep(1.0)
        for h in list(running):
            if h["p"].poll() is None:
                if time.time() - h["t0"] > h["limit"]:
                    h["p"].kill()                                  # our own child, over its wall limit
                    h["p"].wait()
                    raise RuntimeError(f"collector chunk {h['k']} exceeded {h['limit']:.0f} s")
                continue
            so, se = h["p"].communicate()
            d = h["d"]
            try:
                meta = json.loads((d / "meta.json").read_text())
                irs = json.loads((d / "out.json").read_text())
                st = json.loads((d / "stats.json").read_text()) if (d / "stats.json").exists() else {}
            except (OSError, json.JSONDecodeError) as exc:
                raise RuntimeError(f"collector chunk {h['k']} returned {h['p'].returncode}: "
                                   f"{(se or so or '').strip()[-800:]}") from exc
            if meta["failure"] is not None:
                raise RuntimeError(f"collector chunk {h['k']}: {meta['failure']['message'][:800]}")
            for pos, i in enumerate(h["chunk"]):
                results[i] = {"ir": E.ir_from_json(irs[pos]), "mux": st.get(str(pos), []),
                              "job_s": meta["job_s"][pos]}
            log(f"  chunk {h['k']}: {len(h['chunk'])} circuits in {time.time() - h['t0']:.0f} s")
            h["td"].cleanup()
            running.remove(h)
    return results, time.time() - t0


def certify_tables(rows, solve: bool, tl_by_lattice: dict, baseline_keys: dict, log):
    """Fill the certificate of every multiplexor record (rows: list of dicts with 'reduced_table' and 'Lx')."""
    import h_circuits as HC
    import hc_certify as HCERT
    c = HC._c2x4()
    M_theta = c["certify"].M_THETA
    solved, n_solve, t_solve = {}, 0, 0.0
    for r in rows:
        rt = r.pop("reduced_table", None)
        if rt is None:
            r["status"] = "no reduced table"
            continue
        tl = tl_by_lattice[r["Lx"]]
        key = HCERT.study_key(rt["m"], rt["fixed_idx"], rt["fixed_val"], tl, M_theta)
        r.update({"m": rt["m"], "n_fixed": len(rt["fixed_idx"]), "scale": rt.get("scale"), "milp_key": key,
                  "time_limit_s": tl})
        if key in baseline_keys:
            r["origin"] = "baseline"
        elif os.path.exists(os.path.join(c["orig_cache"], "milp", key + ".json")):
            r["origin"] = "study_cache"
        else:
            r["origin"] = "new"
        if key not in solved:
            if r["origin"] == "new" and not solve:
                solved[key] = None
            else:
                t = time.time()
                res = c["certify"].cached_min_walsh_support(rt["m"], rt["fixed_idx"], rt["fixed_val"], time_limit=tl)
                if r["origin"] == "new":
                    n_solve += 1
                    t_solve += time.time() - t
                    log(f"    solved {key[:12]} (m={rt['m']}): lb {res['support_lb']} in {time.time() - t:.1f} s")
                solved[key] = {"support_lb": res["support_lb"], "support_ub_found": res["support_ub"],
                               "milp_status": res["status"], "n_free": res["n_free"]}
        cert = solved[key]
        if cert is None:
            r["status"] = "not_solved"
            continue
        lb, used = cert["support_lb"], r.get("support_used")
        r.update(cert, status="certificate",
                 certified_optimal=bool(lb is not None and used is not None and lb == used),
                 walk_lower_bound=(lb + 1) if lb else 0,
                 walk_optimal=bool(lb is not None and lb == used and r.get("walk_cnots") == lb + 1))
    return {"n_new_tables_solved": n_solve, "solve_s": t_solve, "milp_reader": dict(c["stats"])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--encodings", nargs="*", default=list(U.ENCODINGS))
    ap.add_argument("--lattices", nargs="*", type=int, default=list(U.LATTICES))
    ap.add_argument("--units", nargs="*", default=None)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--cores", nargs="*", type=int, default=None)
    ap.add_argument("--solve", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--frozen-dir", default=None, help="default compress_h/frozen/hc_v1")
    a = ap.parse_args(argv)
    import hc_evaluate as E
    t0, cpu0 = time.time(), E._cpu_now()
    base = C.load(BASELINE)
    tl = {Lx: float(base["parts"][f"dupflux_2x{Lx}"]["time_limit_s"]) for Lx in U.LATTICES}
    bkeys = {r["milp_key"]: r for p in base["parts"].values() for r in p.get("rows", []) if "milp_key" in r}

    def log(msg):
        print(msg, flush=True)

    out = {"what": "HC7 minimum-support certificates of the multiplexors of the frozen family hc_v1 (plan section 1 "
                   "item 2); multiplexors as synthesised by the segment programs, before the adopted passes",
           "frozen_dir": a.frozen_dir or "compress_h/frozen/hc_v1", "baseline": C.rel(BASELINE),
           "time_limit_s_by_lattice": tl, "solve_new": a.solve,
           "groups": [], "circuits": [], "status": None}
    status = "PASS"
    for enc in a.encodings:
        for Lx in a.lattices:
            items = frozen_jobs(enc, Lx, set(a.units) if a.units else None, a.frozen_dir)
            if not items:
                continue
            log(f"{enc} 2x{Lx}: collecting the multiplexors of {len(items)} frozen circuits")
            res, wall = run_collect(items, a.jobs, a.cores, log)
            out["groups"].append({"encoding": enc, "lattice": f"2x{Lx}", "n_circuits": len(items), "wall_s": wall})
            for i, it in enumerate(items):
                r = res[i]
                ok = E.ir_sha256(r["ir"]) == it["ir_sha256"]
                if not ok:
                    status = "FAIL"
                rows = [dict(m, Lx=Lx, index=k) for k, m in enumerate(r["mux"])]
                out["circuits"].append({"encoding": enc, "lattice": f"2x{Lx}", "unit": it["unit"],
                                        "signs": it["signs"], "ir_sha256_matches_frozen": ok, "build_s": r["job_s"],
                                        "multiplexors": rows})
    allrows = [m for c in out["circuits"] for m in c["multiplexors"]]
    out["certification"] = certify_tables(allrows, a.solve, tl, bkeys, log)
    for c in out["circuits"]:
        for m in c["multiplexors"]:
            m.pop("Lx", None)
    keys = {}
    for c in out["circuits"]:
        for m in c["multiplexors"]:
            if "milp_key" in m:
                keys.setdefault(m["milp_key"], m)
    uniq = list(keys.values())
    out["summary"] = {
        "n_circuits": len(out["circuits"]),
        "n_circuits_ir_matching_frozen": sum(1 for c in out["circuits"] if c["ir_sha256_matches_frozen"]),
        "n_multiplexor_occurrences": len(allrows),
        "n_occurrences_without_table": sum(1 for m in allrows if m.get("status") == "no reduced table"),
        "n_distinct_tables": len(uniq),
        "n_distinct_by_origin": {o: sum(1 for m in uniq if m["origin"] == o) for o in ("baseline", "study_cache",
                                                                                     "new")},
        "n_distinct_certified": sum(1 for m in uniq if m.get("status") == "certificate"),
        "n_distinct_not_solved": sum(1 for m in uniq if m.get("status") == "not_solved"),
        "n_distinct_certified_optimal_support": sum(1 for m in uniq if m.get("certified_optimal")),
        "n_distinct_walk_optimal": sum(1 for m in uniq if m.get("walk_optimal")),
        "n_distinct_milp_not_optimal_status": sum(1 for m in uniq if m.get("status") == "certificate" and
                                                  "optimal" not in m["milp_status"] and
                                                  "unique" not in m["milp_status"]),
        "gap_support": [{k: m.get(k) for k in ("milp_key", "origin", "support_used", "support_lb", "milp_status")}
                        for m in uniq if m.get("status") == "certificate" and not m["certified_optimal"]][:100]}
    out["status"] = status
    out["wall_s"], out["core_s"] = time.time() - t0, E._cpu_now() - cpu0
    out["provenance"] = C.provenance()
    C.dump(out, a.out)
    s = {k: v for k, v in out["summary"].items() if k != "gap_support"}
    log(f"{status}: {json.dumps(s)}  (wrote {C.rel(a.out)})")
    return 0 if status == "PASS" else 2


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "--collect-worker":
        collect_worker(*sys.argv[2:])
    else:
        sys.exit(main())

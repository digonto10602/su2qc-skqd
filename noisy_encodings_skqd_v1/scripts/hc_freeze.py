"""Workstream HC, step HC7: freeze the adopted circuits of the final round as the family `hc_v1` (plan section 3
"Freeze", section 6 "How H consumes the result", section 7 row HC7; manual section 7.2 of the genie study: "never let
a pipeline chase a moving family").

  python scripts/hc_freeze.py [--round 5] [--jobs 5 --cores 0 1 2 3 4] [--encodings ...] [--lattices ...]
                              [--units "<unit id>" ...] [--frozen-dir DIR] [--out JSON] [--level P --assembly P]

Inside one capped scope, one thread per process, e.g.
  OMP_NUM_THREADS=1 systemd-run --user --scope -q -p MemoryMax=10G -p MemorySwapMax=20G -p OOMPolicy=continue --
      taskset -c 0-6 python scripts/hc_freeze.py --jobs 5 --cores 0 1 2 3 4

What is frozen.  The kept assembled circuit of every unit case of the level record compress_h/levels/assembly-rNN.json
(U1, U2 operator-exact; U3 = U4 L=1 and U4 L=2, 3 start-exact; both encodings, both lattices; 64 units).  A VQE circuit
is a function of the angles, so the family stores, per unit, the RECIPE that the level record verified end to end
(acceptance rule A6): the pieces (case, entry, chain of program files with their sha256) and the adopted passes, and
next to it the reference circuit -- the gate list built at the record's own angle set (X1 set 0 of the unit case,
hc_units.angle_set; hc_evaluate.evaluate_program takes every count and hash of the record at coverage()["sets"][0],
which is set 0 for every case) for every sign pattern -- with its counts, skeleton sha256 and IR sha256.  Rebuilding at
other angles (src/hc_circuits.py) gives the same skeleton (check X2 of the record) with affine parameters (X3).

Refusal (exit code 2, nothing written under the frozen folder):
  - the level record and its assembly record disagree (round, unit list, cost key, pieces, passes, skeleton), a unit of
    the record is not valid / not X1-complete, a task has no verdict, or a spec signature does not recompute;
  - a program file of a chain or pass is missing or its sha256 differs from the record;
  - a rebuilt circuit differs from the record in ANY of: n_2q, two-qubit depth, n_1q, n_gates, gate histogram,
    skeleton sha256, IR sha256 (every sign pattern of every selected unit);
  - the frozen folder of an (encoding, lattice) already exists with a different content (a frozen family is never
    overwritten; an identical one is reported as such and left untouched).
results/hc/frozen/freeze.json (or --out) is written in every case, with status PASS / FAIL and the reason.

Layout: compress_h/frozen/hc_v1/<encoding>_2x<Lx>/header.json and circuits/<slug>.json.gz (hc_evaluate.ir_to_json of
the reference circuit).  A subset (--units / --encodings / --lattices) writes the folders of the subset only, with
`complete: false` in the header when not every unit of that (encoding, lattice) is present.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_assemble as AS                                          # noqa: E402
import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

FAMILY = "hc_v1"
FROZEN = pathlib.Path(C.COMPRESS) / "frozen" / FAMILY
OUT = pathlib.Path(C.RESULTS) / "frozen" / "freeze.json"
REF_SET = 0                     # X1 set of the record's counts and hashes (hc_evaluate.evaluate_program: cov["sets"][0])
COUNT_FIELDS = ("n_2q", "depth_2q", "n_1q", "n_gates", "gate_hist")
CONTRACT = {
    "operator": {"class": "operator-exact",
                 "valid_use": "equals the ansatz unitary of the unit on every valid state of both sectors, for all "
                              "angles, up to one global phase, every ancilla returned to |0>; may be placed anywhere "
                              "in any circuit (plan section 2)"},
    "start": {"class": "start-exact",
              "valid_use": "applied to |0...0> it prepares the ansatz state of the unit (start of the sector-start "
                           "with this sign pattern, then the layers), for all angles and every start angle a, up to "
                           "one global phase; it may act arbitrarily on other inputs and is valid ONLY at the start "
                           "of this ansatz (plan section 2)"}}


class Refusal(RuntimeError):
    """The freeze refuses: the reason is recorded in the freeze record, nothing is written under the frozen folder."""


def unit_slug(uid: str) -> str:
    return uid.replace(" ", "_").replace("=", "")


def sp_slug(sp) -> str:
    return "none" if not sp else "".join("p" if s > 0 else "m" for s in sp)


def _rel_element(el: dict) -> dict:
    p = os.path.abspath(el["path"])
    return {"path": C.rel(p), "sha256": el["sha256"], "kind": el["kind"]}


def level_paths(rnd: int):
    lv = pathlib.Path(C.COMPRESS) / "levels"
    return lv / f"round-{rnd:02d}.json", lv / f"assembly-r{rnd:02d}.json"


# ------------------------------------------------------------------------------------------------ preflight
def preflight(level: dict, asm: dict, asm_path, rnd: int, encs, lattices, unit_ids) -> tuple:
    """Consistency of the level record with its assembly record and with the files on disk.  Returns
    (selected units [(enc, unit dict, record)], checks list); raises Refusal on the first inconsistency."""
    checks = []

    def need(ok, what):
        checks.append({"check": what, "pass": bool(ok)})
        if not ok:
            raise Refusal(what)

    need(level.get("round") == rnd and asm.get("round") == rnd, f"round of both records is {rnd}")
    need(level["sources"]["level_record"] == C.rel(asm_path),
         f"level record names {level['sources']['level_record']} as its assembly record")
    for task, lp in asm["loop"].items():
        need(lp.get("verdict") in ("FIXED_POINT", "BUDGET_REACHED"), f"{task}: loop verdict {lp.get('verdict')}")
    sel = []
    for enc in encs:
        units = AS.unit_cases(enc)
        ids = [u["id"] for u in units]
        need(set(ids) == set(asm["units"].get(enc, {})), f"{enc}: assembly record lists the {len(ids)} unit cases")
        need(set(ids) == set(level["level"].get(enc, {})), f"{enc}: level record lists the {len(ids)} unit cases")
        for u in units:
            if u["Lx"] not in lattices or (unit_ids and u["id"] not in unit_ids):
                continue
            rec = asm["units"][enc][u["id"]]
            spec, ver, aft = rec["spec"], rec["verification"], level["level"][enc][u["id"]]["after"]
            tag = f"{enc} {u['id']}"
            need(spec["case"] == u["case"].key and spec["task"] == u["task"], f"{tag}: spec case {spec['case']}")
            need(ver.get("valid") is True and ver.get("X1_complete") is True and ver.get("reason") == "ok",
                 f"{tag}: record verification valid and X1 complete")
            need(AS.spec_signature(spec) == spec["signature"], f"{tag}: spec signature recomputes")
            need(list(aft["cost_key"]) == list(ver["cost_key"]), f"{tag}: level cost key = assembly cost key")
            need([list(p) for p in aft["pieces"]] == [[p["case"], p["entry"]] for p in spec["pieces"]],
                 f"{tag}: level pieces = assembly pieces")
            need(list(aft["passes"]) == list(spec["pass_entries"]), f"{tag}: level passes = assembly passes")
            sps = [str(list(sp)) for sp in u["case"].sign_patterns()]
            need(sorted(ver["costs"]) == sorted(sps), f"{tag}: record costs for every sign pattern {sps}")
            worst = max(ver["costs"], key=lambda k: E.cost_key(ver["costs"][k]))
            need(E.cost_key(ver["costs"][worst]) == list(ver["cost_key"]), f"{tag}: cost key = worst sign pattern")
            need(aft["skeleton_sha256"] == ver["costs"][worst]["skeleton_sha256"], f"{tag}: level skeleton sha256")
            for el in [e for p in spec["pieces"] for e in p["chain"]] + list(spec["passes"]):
                p = el["path"]
                need(os.path.exists(p) and C.sha256_file(p) == el["sha256"], f"{tag}: program {C.rel(p)} sha256")
            sel.append((enc, u, rec))
    need(len(sel) > 0, "at least one unit selected")
    return sel, checks


# ------------------------------------------------------------------------------------------------ build and compare
def unit_jobs(u: dict, rec: dict) -> list:
    case = u["case"]
    out = []
    for sp in case.sign_patterns():
        ang = U.angle_set(case, REF_SET)
        job = {"case": case.key, "tag": f"freeze {u['id']} signs={list(sp)}", "signs": list(sp), "angles": ang}
        out.append((list(sp), ang, E.assembly_job(job, case, rec["spec"])))
    return out


def compare(ir, rc: dict) -> dict:
    """Rebuilt circuit against the record's costs entry of one sign pattern: every count, skeleton and IR sha256."""
    c = E.counts(ir)
    got = {**{k: c[k] for k in COUNT_FIELDS}, "skeleton_sha256": E.skeleton_sha256(ir), "ir_sha256": E.ir_sha256(ir)}
    want = {k: rc[k] for k in got}
    diff = sorted(k for k in got if got[k] != want[k])
    return {"rebuilt": got, "record": want, "mismatch": diff, "pass": not diff}


def build_group(items, jobs, cores, log) -> tuple:
    """items: [(enc, u, rec)] of one (encoding, lattice).  One E.run_assembly call (the path of the A6 check: worker
    processes, fresh program modules per job, the limits of Amendment A2.3)."""
    flat = []
    for enc, u, rec in items:
        for sp, ang, job in unit_jobs(u, rec):
            flat.append((enc, u, rec, sp, ang, job))
    t0 = time.time()
    log(f"  building {len(flat)} circuits in {min(jobs, len(flat))} workers")
    irs, stats = E.run_assembly([f[5] for f in flat], n_workers=jobs, cores=cores)
    secs = E.job_seconds(stats, len(flat))
    wall = time.time() - t0
    return [(f, ir, s) for f, ir, s in zip(flat, irs, secs)], wall, stats


# ------------------------------------------------------------------------------------------------ write
def family_dir_content(enc, Lx, rows, src) -> tuple:
    """(header dict, {relative file: bytes}) of one (encoding, lattice) folder."""
    files, cases = {}, {}
    n_units = len([u for u in AS.unit_cases(enc) if u["Lx"] == Lx])
    for (e_, u, rec, sp, ang, job), ir in rows:
        uid = u["id"]
        spec, ver = rec["spec"], rec["verification"]
        klass = U.TASKS[u["task"]][1]
        cs = cases.setdefault(uid, {
            "unit": u["unit"], "case": u["case"].key, "task": u["task"], "variant": u["variant"],
            "sector_start": u["start"], "L": u["L"], "contract": CONTRACT[klass],
            "angle_labels": list(u["case"].labels) + (["a"] if u["case"].has_a() else []),
            "factors": [list(f) for f in u["case"].factors], "wire_limit": u["case"].wire_limit,
            "pieces": [{"task": p["task"], "case": p["case"], "lo": p["lo"], "hi": p["hi"], "start": p["start"],
                        "entry": p["entry"], "chain": [_rel_element(el) for el in p["chain"]]}
                       for p in spec["pieces"]],
            "passes": [_rel_element(el) for el in spec["passes"]], "pass_entries": list(spec["pass_entries"]),
            "spec_signature": spec["signature"], "cost_key": list(ver["cost_key"]),
            "record": {"verified_in_round": rec["verified_in_round"], "X1_max_error": ver["X1_max_error"],
                       "X5_max_outside_weight": ver["X5"], "affine_max_residual": ver["affine_max_residual"],
                       "skeleton_check": ver["skeleton"], "coverage": ver["coverage"]},
            "reference_set": {"set_index": REF_SET, "seed": ang.get("_seed")},
            "sign_patterns": {}})
        js = E.ir_to_json(ir)
        blob = gzip.compress(json.dumps(js, separators=(",", ":")).encode(), mtime=0)
        fn = f"circuits/{unit_slug(uid)}__{sp_slug(sp)}.json.gz"
        files[fn] = blob
        c = E.counts(ir)
        cs["sign_patterns"][str(sp)] = {
            "signs": sp, "angles": {k: v for k, v in ang.items() if not k.startswith("_")},
            **{k: c[k] for k in COUNT_FIELDS}, "skeleton_sha256": E.skeleton_sha256(ir),
            "ir_sha256": E.ir_sha256(ir), "file": fn, "file_sha256": hashlib.sha256(blob).hexdigest(),
            "minus_ln_P0": {d: v["minus_ln_P0"] for d, v in ver["costs"][str(sp)].get("P0", {}).items()}}
    header = {"family": FAMILY, "encoding": enc, "lattice": f"2x{Lx}", "Lx": Lx,
              "complete": len(cases) == n_units, "n_units": len(cases), "n_units_of_lattice": n_units,
              "angle_mode": "tied", "source": src,
              "ir_sha256_convention": "hc_evaluate.ir_sha256 (json of hc_evaluate.ir_to_json, separators , :)",
              "skeleton_sha256_convention": "hc_evaluate.skeleton_sha256 = h_circuits.skeleton_sha256",
              "rebuild": "src/hc_circuits.py: hc_evaluate.run_assembly of hc_evaluate.assembly_job(pieces, passes)",
              "cases": dict(sorted(cases.items()))}
    return header, files


def write_or_compare(target: pathlib.Path, header: dict, files: dict) -> str:
    """Write a new folder atomically (temp folder + rename).  An existing folder must hold the same header (without
    provenance) and the same circuit files; then nothing is written ('identical'); otherwise Refusal."""
    hb = json.dumps(header, indent=1, sort_keys=True).encode() + b"\n"
    if target.exists():
        old = json.loads((target / "header.json").read_text())
        same = {k: v for k, v in old.items() if k != "provenance"} == \
            {k: v for k, v in json.loads(hb).items() if k != "provenance"}
        same = same and all((target / f).exists() and (target / f).read_bytes() == b for f, b in files.items())
        if not same:
            raise Refusal(f"{C.rel(target)} exists with a different content (a frozen family is never overwritten)")
        return "identical"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix=f".{target.name}.", dir=target.parent))
    try:
        (tmp / "circuits").mkdir()
        for f, b in files.items():
            (tmp / f).write_bytes(b)
        hdr = dict(header, provenance=C.provenance())
        (tmp / "header.json").write_text(json.dumps(hdr, indent=1, sort_keys=True) + "\n")
        os.rename(tmp, target)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return "written"


# ------------------------------------------------------------------------------------------------ main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--round", type=int, default=5)
    ap.add_argument("--level", default=None, help="level record (default compress_h/levels/round-NN.json)")
    ap.add_argument("--assembly", default=None, help="assembly record (default compress_h/levels/assembly-rNN.json)")
    ap.add_argument("--encodings", nargs="*", default=list(U.ENCODINGS))
    ap.add_argument("--lattices", nargs="*", type=int, default=list(U.LATTICES))
    ap.add_argument("--units", nargs="*", default=None, help="unit ids (default: all)")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--cores", nargs="*", type=int, default=None)
    ap.add_argument("--frozen-dir", default=str(FROZEN))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    t0, cpu0 = time.time(), E._cpu_now()
    lv_def, as_def = level_paths(a.round)
    lv_path, as_path = pathlib.Path(a.level or lv_def), pathlib.Path(a.assembly or as_def)
    frozen = pathlib.Path(a.frozen_dir)
    rec = {"what": f"HC7 freeze of family {FAMILY} (plan section 3 'Freeze', section 7 row HC7)", "status": None,
           "reason": None, "family": FAMILY, "frozen_dir": C.rel(frozen),
           "sources": {"level_record": C.rel(lv_path), "level_record_sha256": C.sha256_file(lv_path),
                       "assembly_record": C.rel(as_path), "assembly_record_sha256": C.sha256_file(as_path)},
           "selection": {"encodings": a.encodings, "lattices": a.lattices, "units": a.units},
           "jobs": a.jobs, "cores": a.cores, "preflight": [], "circuits": [], "groups": [], "folders": {}}

    def log(msg):
        print(msg, flush=True)

    def finish(status, reason=None):
        rec.update(status=status, reason=reason, wall_s=time.time() - t0, core_s=E._cpu_now() - cpu0,
                   provenance=C.provenance())
        rec["counts_matched"] = sum(1 for r in rec["circuits"] if r["pass"])
        rec["circuits_checked"] = len(rec["circuits"])
        C.dump(rec, a.out)
        log(f"{status}{': ' + reason if reason else ''}  ({rec['counts_matched']}/{rec['circuits_checked']} circuits "
            f"matched; wrote {a.out})")
        return 0 if status == "PASS" else 2

    level, asm = C.load(lv_path), C.load(as_path)
    try:
        sel, rec["preflight"] = preflight(level, asm, as_path, a.round, a.encodings, set(a.lattices),
                                          set(a.units) if a.units else None)
    except Refusal as exc:
        rec["preflight"].append({"check": str(exc), "pass": False})
        return finish("FAIL", f"preflight: {exc}")
    log(f"preflight PASS ({len(rec['preflight'])} checks), {len(sel)} units")
    src = {"round": a.round, **rec["sources"],
           "loop_verdicts": {t: lp["verdict"] for t, lp in asm["loop"].items()},
           "assembly_provenance": asm.get("provenance")}
    built = {}
    for enc in a.encodings:
        for Lx in sorted(set(a.lattices)):
            items = [s for s in sel if s[0] == enc and s[1]["Lx"] == Lx]
            if not items:
                continue
            log(f"{enc} 2x{Lx}: {len(items)} units")
            try:
                rows, wall, stats = build_group(items, a.jobs, a.cores, log)
            except (E.AssemblyError, E.AssemblyTimeout) as exc:
                rec["groups"].append({"encoding": enc, "lattice": f"2x{Lx}", "error": str(exc)[:2000]})
                return finish("FAIL", f"{enc} 2x{Lx}: rebuild failed: {str(exc)[:400]}")
            rec["groups"].append({"encoding": enc, "lattice": f"2x{Lx}", "n_circuits": len(rows), "wall_s": wall,
                                  "worker_s": sum(s.get("worker_wall_s", 0.0) for s in
                                                  ([stats] if isinstance(stats, dict) else stats))})
            for (e_, u, r_, sp, ang, job), ir, js in rows:
                cmp_ = compare(ir, r_["verification"]["costs"][str(sp)])
                rec["circuits"].append({"encoding": enc, "unit": u["id"], "signs": sp, "build_s": js, **cmp_})
                log(f"  {u['id']} signs={sp}: {cmp_['rebuilt']['n_2q']} / {cmp_['record']['n_2q']} two-qubit gates, "
                    f"{'match' if cmp_['pass'] else 'MISMATCH ' + ','.join(cmp_['mismatch'])}")
            built[(enc, Lx)] = [((e_, u, r_, sp, ang, job), ir) for (e_, u, r_, sp, ang, job), ir, _ in rows]
    bad = [r for r in rec["circuits"] if not r["pass"]]
    if bad:
        return finish("FAIL", f"{len(bad)} rebuilt circuits differ from the record (first: {bad[0]['encoding']} "
                              f"{bad[0]['unit']} signs={bad[0]['signs']}: {', '.join(bad[0]['mismatch'])})")
    contents = {k: family_dir_content(k[0], k[1], rows, src) for k, rows in built.items()}
    try:
        for (enc, Lx), (header, files) in contents.items():     # compare existing folders before writing any
            t = frozen / f"{enc}_2x{Lx}"
            if t.exists():
                write_or_compare(t, header, files)
        for (enc, Lx), (header, files) in contents.items():
            t = frozen / f"{enc}_2x{Lx}"
            st = write_or_compare(t, header, files)
            rec["folders"][f"{enc}_2x{Lx}"] = {
                "path": C.rel(t), "state": st, "complete": header["complete"], "n_units": header["n_units"],
                "n_circuits": len(files), "header_sha256": C.sha256_file(t / "header.json")}
    except Refusal as exc:
        return finish("FAIL", str(exc))
    return finish("PASS")


if __name__ == "__main__":
    sys.exit(main())

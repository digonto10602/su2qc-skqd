"""Workstream HC, steps HC3 / HC5: one round of the loop (plan section 3 "Acceptance rule", Amendment A1.3 item 7).

  python scripts/hc_round.py --round N [--jobs J --cores LIST] [--tasks T ...] [--dry-run]

Inside one capped scope, one thread per process, e.g.
  OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 systemd-run --user --scope -p MemoryMax=6G
      -p MemorySwapMax=0 -p OOMPolicy=continue -- taskset -c 10-13 python scripts/hc_round.py --round 1 --jobs 4
      --cores 10 11 12 13

Steps, in the fixed order task, family, number:
  1. submitted programs = compress_h/programs/<task>/<family>/NNN-slug.py not yet in the archive (by sha256);
  2. each is evaluated in full mode with the COUNT GATE against the current adopted best of every case (X1 in full
     mode only where its key is strictly smaller; the 2x3 trial set elsewhere) and archived (hc_archive.add; the entry
     is written valid or not, the program becomes read-only);
  3. adoption per case (loop.json "adopted"), acceptance rules
       A1 the program is valid (build-only checks at both lattices, trial X1 at 2x3) and the case passed X1-X5 in full
          mode (x1_status "full", X1 complete);
       A2 its cost key is strictly smaller than the case's current best (or the case has none);
       A3 wires within the limit (part of A1);
       A4 every id in RULES is a rule of compress_h/lean_rules.json (a clean build); otherwise the entry is
          `pending-proof` and adopted on no case;
       A5 -ln P0 on both devices (worst sign pattern) not above the current best's (`P0_regression` otherwise);
     a program whose PARENT is "best" sees the entries adopted before it in this order;
  4. assembly (src/hc_assemble.py) of the 40 unit cases of every encoding whose archive changed: the K cheapest
     coverings, finished with the adopted passes, the cheapest kept;
  5. A6: every unit whose kept circuit changed (by signature) is verified end to end, X1-X5 in full mode, all units
     at 2x3 and 2x4 (heavy 2x4 units run here, on the same workers; results are cached, so a stopped round resumes
     where it stopped).  A failing unit revokes the NEWEST entry of this round that it contains, the units are
     re-assembled and re-verified, until every unit passes; each revocation is recorded.  A failing unit that
     contains no entry of this round is a planner matter: the round stops with exit code 3 and no level record.
     A build TIME LIMIT (Amendment A2.4: 1800 s per build job; L2) in assembly (E.AssemblyTimeout) or in the
     verification (a unit not evaluated, reason "timeout") revokes nothing: assembly-rNN-FAILED.json
     ("assembly_timeout" / "verification_timeout"), exit code 3, planner matter.  A start-up / exit limit
     (E.BuildFrameworkTimeout) propagates: the round stops, the coordinator runs it again once.
     A program that RAISES while the final circuits are combined (src/hc_assemble.choose -> E.run_assembly; owner
     decision 2026-12-07) is withdrawn the same way when it is an entry of this round: the worker names the chain
     element / pass that raised, the entry is revoked ("assembly build_error", record["revocations"], kind
     "assembly_build_error") and the units are assembled again; a raiser that is not an entry of this round (or cannot
     be identified, or was already revoked) is a planner matter: assembly-rNN-FAILED.json, exit code 3.
  6. families (loop.json): a family with no adopted entry in two consecutive rounds is retired; verdict FIXED_POINT
     when every non-seed family of the task is retired, BUDGET_REACHED at round 5 or after 60 proposer runs in all.
Writes compress_h/archive/<task>/loop.json and compress_h/levels/assembly-r<NN>.json (the level record that
scripts/hc_report.py renders).  Round 0 = the seed programs (FAMILY "seed").
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))

import hc_archive as A                                            # noqa: E402
import hc_assemble as AS                                          # noqa: E402
import hc_common as C                                             # noqa: E402
import hc_evaluate as E                                           # noqa: E402
import hc_units as U                                              # noqa: E402

LEVELS = pathlib.Path(C.COMPRESS) / "levels"
RULES_FILE = pathlib.Path(C.COMPRESS) / "lean_rules.json"
MAX_ROUNDS, MAX_RUNS, RETIRE_AFTER = 5, 60, 2                     # plan section 1 (stop rule)


def submitted(task) -> list:
    known = {r["program_sha256"] for r in A._read_index(task)}
    out = []
    pd = A.programs_dir(task)
    if not pd.is_dir():
        return out
    for fam in sorted(p for p in pd.iterdir() if p.is_dir()):
        for p in sorted(fam.glob("*.py")):
            if A.ENTRY_RE.match(p.name) and C.sha256_file(p) not in known:
                out.append(p)
    return out


def _p0_worst(row) -> dict:
    out = {}
    for c in (row.get("costs") or {}).values():
        for dev, v in (c.get("P0") or {}).items():
            out[dev] = max(out.get(dev, float("-inf")), v["minus_ln_P0"])
    return out


def decide(task, e, loop, rules) -> list:
    """Adoption decision per case of entry e (rules A1-A5); updates loop["adopted"] in place."""
    best = {k: v for k, v in A.best_per_case(task).items() if v[0]["id"] != e["id"]}
    if any(v[0]["id"] == e["id"] for v in A.best_per_case(task).values()):
        raise RuntimeError(f"{e['id']} counts as a best entry before its adoption: loop.json missing")
    ent_cases = {r["key"]: r for r in e["cases"]}
    missing = [r for r in (e.get("rules") or []) if r not in rules]
    out = []
    for key, r in sorted(ent_cases.items()):
        d = {"case": key, "key": r.get("cost_key"), "x1_status": r.get("x1_status")}
        b = best.get(key)
        d["best_before"] = None if b is None else {"entry": b[0]["id"], "key": b[1]}
        if not e["valid"]:
            d["decision"] = f"rejected: {e['reason']}"
        elif not (r.get("valid") and r.get("x1_status") == "full" and r["checks"].get("X1", {}).get("complete")):
            d["decision"] = ("no gain" if r.get("x1_status") in ("skipped_count_gate", "trial_only_count_gate")
                             else f"not adopted: case {r.get('reason')} / x1 {r.get('x1_status')}")
        elif b is not None and not list(r["cost_key"]) < list(b[1]):
            d["decision"] = "no gain"
        elif missing:
            d["decision"] = "pending-proof"
            d["missing_rules"] = missing
        else:
            p0 = _p0_worst(r)
            pb = {} if b is None else _p0_worst(next(x for x in b[0]["cases"] if x["key"] == key))
            worse = {dev: (p0.get(dev), pb[dev]) for dev in pb if p0.get(dev, float("inf")) > pb[dev]}
            d["P0"], d["P0_best_before"] = p0, pb
            if worse:
                d["decision"] = "P0_regression"
                d["P0_worse"] = worse
            else:
                d["decision"] = "adopted"
                loop.setdefault("adopted", {}).setdefault(key, []).append(e["id"])
        out.append(d)
    if missing and e["valid"]:
        loop.setdefault("pending_proof", []).append({"id": e["id"], "missing_rules": missing})
    return out


def save_loop(task, loop):
    C.dump(loop, A.archive_dir(task) / "loop.json")


def revoke(task_loops, eid, reason, rnd) -> bool:
    """Remove entry eid from every case it is adopted on, record the revocation; True iff it was adopted anywhere."""
    any_hit = False
    for task, loop in task_loops.items():
        hit = False
        for k, ids in loop.get("adopted", {}).items():
            if eid in ids:
                ids.remove(eid)
                hit = True
        if hit:
            loop.setdefault("revoked", []).append({"id": eid, "round": rnd, "reason": reason})
            save_loop(task, loop)
            any_hit = True
    return any_hit


def entry_of_program(enc, program) -> str | None:
    """Archive entry id (any task of encoding enc) of a program element {'path', 'sha256', ...}, or None."""
    sha = (program or {}).get("sha256")
    for t in sorted(U.TASKS):
        if t.startswith(enc):
            for r in A._read_index(t):
                if r["program_sha256"] == sha:
                    return r["id"]
    return None


def withdraw_assembly_crasher(enc, err, rnd, loops, record, say) -> str | None:
    """A program raised while the final circuits of encoding enc were combined (E.AssemblyError).  If the failure
    names an entry of THIS round that is still adopted somewhere, revoke it, record it and return its id (the caller
    assembles again; every call revokes an entry not revoked before, so the loop is finite).  Otherwise return None:
    a planner matter."""
    f = err.failure
    if f.get("reason") != "build_error":
        return None
    eid = entry_of_program(enc, f.get("program"))
    if eid is None or not eid.startswith(f"r{rnd:02d}-") or any(r["entry"] == eid for r in record["revocations"]):
        return None
    first = str(f.get("message", "")).split("\n", 1)[0]
    unit = first.split(": ", 1)[0]
    if not revoke({t: loops[t] for t in U.TASKS if t.startswith(enc)}, eid, f"assembly build_error: {first}", rnd):
        return None
    say(f"A6: assembly build error in {unit}; revoking {eid}")
    record["revocations"].append({"entry": eid, "kind": "assembly_build_error", "unit": unit, "message": first})
    return eid


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--round", type=int, required=True)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--cores", nargs="*", type=int, default=None)
    ap.add_argument("--tasks", nargs="*", default=sorted(U.TASKS))
    ap.add_argument("--dry-run", action="store_true", help="list the submitted programs and stop")
    a = ap.parse_args(argv)
    t0, cpu0 = time.time(), E._cpu_now()
    rnd = a.round
    rules = set(json.loads(RULES_FILE.read_text())["rules"]) if RULES_FILE.exists() else set()
    loops = {t: A.loop_state(t) or {"task": t, "rounds": [], "adopted": {}, "families": {}, "runs_used": 0,
                                    "verdict": None} for t in sorted(U.TASKS)}
    prev = LEVELS / f"assembly-r{rnd - 1:02d}.json"
    if rnd > 0 and not prev.exists():
        print(f"error: {C.rel(prev)} missing: round {rnd - 1} has no level record", file=sys.stderr)
        return 2
    plan = {t: submitted(t) for t in a.tasks}
    for t, ps in plan.items():
        print(f"{t}: {len(ps)} submitted: " + ", ".join(C.rel(p) for p in ps), flush=True)
    if a.dry_run:
        return 0
    for t in a.tasks:
        if not (A.archive_dir(t) / "loop.json").exists():
            save_loop(t, loops[t])                            # adoption filter in force from the first entry on
    say = lambda s: print(s, flush=True)                          # noqa: E731
    record = {"round": rnd, "tasks": {}, "units": {}, "revocations": [], "jobs": a.jobs, "cores": a.cores}
    changed_enc = set()
    for task in a.tasks:
        loop = loops[task]
        rr = next((x for x in loop.get("rounds", []) if x["round"] == rnd), None) or \
            {"round": rnd, "entries": [], "decisions": {}}             # a resumed round keeps its decisions
        if rr["entries"]:
            changed_enc.add(U.TASKS[task][0])
        for prog in plan[task]:
            best = {k: v[1] for k, v in A.best_per_case(task).items()} if loop.get("adopted") else None
            say(f"[{task}] evaluate + archive {C.rel(prog)} (count gate: {'on' if best else 'off'})")
            e = A.add(task, prog, rnd, eval_kw={"jobs": a.jobs, "cores": a.cores, "best_keys": best,
                                                "heavy": "run", "log": say})
            rr["entries"].append(e["id"])
            rr["decisions"][e["id"]] = decide(task, e, loop, rules)
            loop["rounds"] = [x for x in loop.get("rounds", []) if x["round"] != rnd] + [rr]
            fam = e["family"]
            if fam != "seed":
                loop["runs_used"] = loop.get("runs_used", 0) + 1
            loop.setdefault("families", {}).setdefault(fam, {"rounds_without_adoption": 0, "retired": False,
                                                              "entries": []})["entries"].append(e["id"])
            save_loop(task, loop)
            n_ad = sum(1 for d in rr["decisions"][e["id"]] if d["decision"] == "adopted")
            say(f"[{task}] {e['id']}: valid {e['valid']} reason {e['reason']}; adopted on {n_ad} case(s)")
            if n_ad:
                changed_enc.add(U.TASKS[task][0])
        record["tasks"][task] = rr
        loop.setdefault("rounds", [])
        loop["rounds"] = [x for x in loop["rounds"] if x["round"] != rnd] + [rr]
        save_loop(task, loop)
    # ---- assembly and A6
    prev_units = json.loads(prev.read_text())["units"] if rnd > 0 else {}
    for enc in U.ENCODINGS:
        units = AS.unit_cases(enc)
        if rnd > 0 and enc not in changed_enc:
            record["units"][enc] = prev_units[enc]
            say(f"[{enc}] no adoption this round: units carried over")
            continue
        while True:
            try:
                specs = AS.choose(enc, units, jobs=a.jobs, cores=a.cores)
            except E.AssemblyError as err:
                if withdraw_assembly_crasher(enc, err, rnd, loops, record, say) is not None:
                    continue
                C.dump({"round": rnd, "assembly_failure": err.failure, "provenance": C.provenance()},
                       LEVELS / f"assembly-r{rnd:02d}-FAILED.json")
                print(f"A6: assembly of {enc} fails and the raising program is not an unrevoked entry of round "
                      f"{rnd}: planner matter ({str(err)[:300]})", file=sys.stderr)
                return 3
            except E.AssemblyTimeout as err:      # a time limit names a job, not a guilty program: no revocation
                C.dump({"round": rnd, "assembly_timeout": err.timeout, "provenance": C.provenance()},
                       LEVELS / f"assembly-r{rnd:02d}-FAILED.json")
                print(f"A6: assembly of {enc} hit a build time limit (Amendment A2.4): planner matter, nothing "
                      f"revoked ({str(err)[:300]})", file=sys.stderr)
                return 3
            todo = {}
            res = {}
            for uid, sp in specs.items():
                old = prev_units.get(enc, {}).get(uid)
                if old is not None and old["spec"]["signature"] == sp["signature"] and old["verification"]["valid"]:
                    res[uid] = {"spec": old["spec"], "verification": old["verification"],
                                "verified_in_round": old["verified_in_round"]}
                else:
                    todo[uid] = sp
            say(f"[{enc}] assembled {len(specs)} units; {len(todo)} to verify end to end")
            ver = AS.verify(enc, todo, units, jobs=a.jobs, cores=a.cores, log=say) if todo else {}
            for uid, sp in todo.items():
                res[uid] = {"spec": sp, "verification": ver[uid], "verified_in_round": rnd}
            slow = [uid for uid in todo if not ver[uid].get("evaluated", True) and ver[uid]["reason"] == "timeout"]
            if slow:                              # Amendment A2.4: a time limit is not an inexact circuit; no A6 revocation
                first = ver[slow[0]]
                vt = {"units": slow, "message": first["message"]}
                if first.get("timeout") is not None:
                    vt["timeout"] = first["timeout"]
                C.dump({"round": rnd, "verification_timeout": vt, "provenance": C.provenance()},
                       LEVELS / f"assembly-r{rnd:02d}-FAILED.json")
                print(f"A6: verification of {enc} hit a build time limit in {len(slow)} unit(s) (Amendment A2.4): "
                      f"planner matter, nothing revoked ({first['message'][:300]})", file=sys.stderr)
                return 3
            bad = [uid for uid in todo if not ver[uid]["valid"]]
            if not bad:
                break
            new = sorted({p["entry"] for uid in bad for p in res[uid]["spec"]["pieces"]} |
                         {i for uid in bad for i in res[uid]["spec"]["pass_entries"]})
            mine = [i for i in new if i.startswith(f"r{rnd:02d}-")]
            if not mine:
                C.dump({"round": rnd, "failing_units": {u: res[u] for u in bad}, "provenance": C.provenance()},
                       LEVELS / f"assembly-r{rnd:02d}-FAILED.json")
                print(f"A6: units {bad} fail and contain no entry of round {rnd}: planner matter", file=sys.stderr)
                return 3
            victim = max(mine)
            say(f"A6: units {bad} fail; revoking {victim}")
            revoke({t: loops[t] for t in U.TASKS if t.startswith(enc)}, victim, f"A6: units {bad}", rnd)
            record["revocations"].append({"entry": victim, "failing_units": bad,
                                          "reasons": {u: res[u]["verification"]["reason"] for u in bad}})
        record["units"][enc] = {uid: res[uid] for uid in sorted(res)}
    # ---- families and verdict
    for task in a.tasks:
        loop = loops[task]
        adopted_now = {i for v in loop.get("adopted", {}).values() for i in v}
        for fam, f in loop.get("families", {}).items():
            if fam == "seed" or f["retired"]:
                continue
            got = any(i in adopted_now and i.startswith(f"r{rnd:02d}-") for i in f["entries"])
            f["rounds_without_adoption"] = 0 if got else f["rounds_without_adoption"] + 1
            f["retired"] = f["rounds_without_adoption"] >= RETIRE_AFTER
        live = [fm for fm, f in loop.get("families", {}).items() if fm != "seed" and not f["retired"]]
        runs = sum(lp.get("runs_used", 0) for lp in loops.values())
        if rnd >= 1 and loop.get("families") and not live and any(fm != "seed" for fm in loop["families"]):
            loop["verdict"] = "FIXED_POINT"
        elif rnd >= MAX_ROUNDS or runs >= MAX_RUNS:
            loop["verdict"] = "BUDGET_REACHED"
        save_loop(task, loop)
    record["loop"] = {t: {"verdict": loops[t].get("verdict"), "runs_used": loops[t].get("runs_used", 0),
                          "families": loops[t].get("families", {})} for t in a.tasks}
    record.update(wall_s=time.time() - t0, core_s=E._cpu_now() - cpu0, provenance=C.provenance(round=rnd))
    p = LEVELS / f"assembly-r{rnd:02d}.json"
    C.dump(record, p)
    say(f"round {rnd}: level record -> {C.rel(p)}  ({record['wall_s']:.0f} s, {record['core_s']:.0f} core-s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

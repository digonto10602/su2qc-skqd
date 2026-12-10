"""Workstream HC, step HC3: assembler, part 1 -- the choice of coverings (plan section 3, "Assembler").

A unit (plan section 2: U1 one layer, U2 two layers, U3 start + layer 1, U4 start + L layers) is a list of factors
[(layer offset, term name)], preceded for U3 / U4 by the start.  A covering cuts it into pieces, each of which is a case
of a task with a valid archived entry:
  - start-exact units: the first piece is a case `<sector>:start+<run>` (or `<sector>:start`) of the start task, covering
    the start and the first n factors (n = 0 allowed);
  - every other piece is an operator-exact case `<run>` of the bulk task (a run of the cyclic term sequence of at most
    two layers, with the layer offsets of the slice re-based to its first factor).
The cost of a piece is the cost key of the best archived entry of its case (hc_archive.best_per_case); the cost of a
covering is the sum of the n_2q entries (first component of the key; plan: "smallest total n_2q"), ties by the sum
of the other components and then by fewer pieces.  `coverings` returns the K cheapest by dynamic programming over the
cut positions (K-best per position).

Part 2 (`unit_cases`, `archive_pieces`, `adopted_passes`, `choose`, `verify`): the 40 unit cases per encoding, the
pieces available from the archive (best ADOPTED entry per case, with its parent chain), the adopted pass programs in
round order (bulk passes on every unit, start passes on the start units: plan section 3 F1 "the assembler applies an
adopted pass to every unit, start units included"), the K cheapest coverings finished with those passes and built at
angle set 0 (the cheapest finished one by cost key is kept), and the end-to-end check X1-X5 of the kept circuit with
hc_evaluate.evaluate_program(..., cases=[unit case], assembly=...) in full mode (acceptance rule A6).
"""
from __future__ import annotations

import heapq
import json
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import hc_units as U                                              # noqa: E402

K_COVERINGS = 8                                                   # plan section 3: the 8 cheapest coverings


def unit_factors(Lx: int, variant: str, unit: str, L: int = 1) -> list:
    """Factors of a unit: U1 one layer, U2 two layers, U3 layer 1 (after the start), U4 L layers (after the start)."""
    m = len(U.layer_seq(Lx, variant))
    n = {"U1": m, "U2": 2 * m, "U3": m, "U4": L * m}[unit]
    fac = []
    for k in range(n):
        fac.append((k // m, U.layer_seq(Lx, variant)[k % m]))
    return fac


def _rebase(fac) -> list:
    o = fac[0][0]
    return [(off - o, nm) for off, nm in fac]


def piece_key(Lx: int, fac, start=None) -> str:
    """Case key of a piece (hc_units.Case.key format)."""
    if start is None:
        return f"2x{Lx}:{U.canon(_rebase(fac))}"
    seg = "start" if not fac else f"start+{U.canon(fac)}"
    return f"2x{Lx}:{start}:{seg}"


def coverings(Lx: int, factors, costs: dict, start=None, k: int = K_COVERINGS) -> list:
    """The k cheapest coverings of `factors` (preceded by the start piece of sector `start` if given).

    costs: {case key: cost key (list, n_2q first)} of the pieces available (best archived entries).  Returns a list of
    {"pieces": [(i, j, case key)], "n_2q": total, "key_sum": [componentwise sums]} sorted by cost.  A piece (i, j)
    covers factors[i:j]; the start piece is (0, n) with n >= 0."""
    n = len(factors)
    best = {}                                                    # position -> list of (cost tuple, pieces)
    if start is None:
        best[0] = [((0, (), 0), [])]
    else:
        for j in range(0, n + 1):
            if factors[:j] and any(off != 0 for off, _ in factors[:j]):
                break
            key = piece_key(Lx, factors[:j], start)
            if key in costs:
                ck = list(costs[key])
                best.setdefault(j, []).append(((ck[0], tuple(ck[1:]), 1), [(0, j, key)]))
        for j in best:
            best[j] = heapq.nsmallest(k, best[j], key=lambda t: t[0])
    for i in range(0, n):
        if i not in best:
            continue
        for j in range(i + 1, n + 1):
            fac = factors[i:j]
            if fac[-1][0] - fac[0][0] > 1:
                break                                            # pieces are at most two layers long
            key = piece_key(Lx, fac)
            if key not in costs:
                continue
            ck = list(costs[key])
            for (c, rest, npc), pcs in best[i]:
                tot = (c + ck[0], tuple(a + b for a, b in zip(rest, ck[1:])) if rest else tuple(ck[1:]), npc + 1)
                best.setdefault(j, []).append((tot, pcs + [(i, j, key)]))
            best[j] = heapq.nsmallest(k, best[j], key=lambda t: t[0])
    out = []
    for (c, rest, npc), pcs in best.get(n, []):
        out.append({"pieces": pcs, "n_2q": c, "key_sum": [c] + list(rest), "n_pieces": npc})
    return out


# ------------------------------------------------------------------------------------------------ part 2
MARKER = pathlib.Path(HERE).parent / "compress_h" / "assembly" / "000-assembly-marker.py"


def unit_cases(enc: str) -> list:
    """The unit cases of one encoding (plan section 2): U1, U2 (bulk task), U3 and U4 L = 1, 2, 3 (start task; U4 L=1 is
    the same circuit as U3 and listed once, as U3), both lattices, both variants, both sector starts."""
    bulk, start = f"{enc}-bulk", f"{enc}-start"
    out = []
    for Lx in U.LATTICES:
        for V in U.VARIANTS:
            m = len(U.layer_seq(Lx, V))
            for unit, n in (("U1", m), ("U2", 2 * m)):
                c = U.get_case(bulk, f"2x{Lx}:{U.canon(U.run_of(Lx, V, 0, n))}")
                out.append({"unit": unit, "id": f"{unit} 2x{Lx} {V}", "Lx": Lx, "variant": V, "start": None,
                            "L": n // m, "task": bulk, "case": c})
        for st in U.SECTOR_STARTS:
            for V in U.VARIANTS:
                m = len(U.layer_seq(Lx, V))
                for L in U.UNIT_L:
                    fac = U._layers(Lx, V, L)
                    c = U.get_case(start, f"2x{Lx}:{st}:start+{U.canon(fac)}")
                    unit = "U3" if L == 1 else "U4"
                    out.append({"unit": unit, "id": f"{unit} 2x{Lx} {st} {V} L={L}", "Lx": Lx, "variant": V,
                                "start": st, "L": L, "task": start, "case": c})
    return out


def archive_pieces(enc: str, root=None) -> dict:
    """{case key: {"task", "entry", "cost_key", "chain"}} of the best adopted entry of every case of both tasks."""
    import hc_archive as A
    out = {}
    for task in (f"{enc}-bulk", f"{enc}-start"):
        for k, (e, ck) in A.best_per_case(task, root).items():
            out[k] = {"task": task, "entry": e["id"], "cost_key": list(ck), "chain": A.case_chain(e, k, root)}
    return out


def adopted_passes(enc: str, start_unit: bool, root=None) -> list:
    """[(entry id, chain element)] of the KIND "pass" entries adopted on at least one case, in round order (entry id
    order: r<NN>-<family>-<NNN>); bulk passes for every unit, then start passes for start units."""
    import hc_archive as A
    out = []
    for task in ((f"{enc}-bulk", f"{enc}-start") if start_unit else (f"{enc}-bulk",)):
        adopted = A.loop_state(task, root).get("adopted", {})
        ids = {i for v in adopted.values() for i in v}
        for e in sorted(A.entries(task, root), key=lambda e: e["id"]):
            if e["kind"] == "pass" and e["id"] in ids:
                out.append((e["id"], A.entry_element(e, root)))
    return out


def spec_of(u: dict, cov: dict, pieces: dict, passes: list) -> dict:
    case = u["case"]
    out = []
    for i, j, key in cov["pieces"]:
        pc = pieces[key]
        out.append({"task": pc["task"], "case": key, "lo": i, "hi": j, "start": pc["task"].endswith("-start"),
                    "entry": pc["entry"], "chain": pc["chain"]})
    return {"unit": u["id"], "case": case.key, "task": u["task"], "pieces": out,
            "passes": [el for _, el in passes], "pass_entries": [i for i, _ in passes],
            "sum_piece_n_2q": cov["n_2q"]}


def spec_signature(spec: dict) -> str:
    """What identifies an assembled circuit: piece cases, ranges and chain sha256s, pass sha256s."""
    import hashlib
    sig = [[p["case"], p["lo"], p["hi"], [e["sha256"] for e in p["chain"]]] for p in spec["pieces"]]
    sig.append([e["sha256"] for e in spec["passes"]])
    return hashlib.sha256(json.dumps(sig).encode()).hexdigest()


def choose(enc: str, units=None, root=None, k: int = K_COVERINGS, jobs: int = 1, cores=None) -> dict:
    """{unit id: spec} of the kept assembled circuit of every unit: the k cheapest coverings by summed piece n_2q,
    each finished with the adopted passes and built at angle set 0 (first sign pattern), the cheapest by cost key
    (n_2q, two-qubit depth, n_1q; ties: fewer pieces, then covering order) kept.  The candidates are recorded.
    The assembly jobs are built by `jobs` worker processes (cores: the round's core list, as for evaluation); the
    result does not depend on `jobs` (every job has fresh program modules)."""
    import hc_evaluate as E
    pieces = archive_pieces(enc, root)
    costs = {k_: v["cost_key"] for k_, v in pieces.items()}
    units = units or unit_cases(enc)
    ajobs, meta = [], []
    for u in units:
        case = u["case"]
        passes = adopted_passes(enc, u["start"] is not None, root)
        covs = coverings(case.Lx, case.factors, costs, start=u["start"], k=k)
        if not covs:
            raise RuntimeError(f"{enc} {u['id']}: no covering by adopted archived pieces")
        ang = U.angle_set(case, 0)
        sp = list(case.sign_patterns()[0])
        for ci, cov in enumerate(covs):
            spec = spec_of(u, cov, pieces, passes)
            job = {"case": case.key, "tag": f"assemble {u['id']} covering {ci}", "signs": sp, "angles": ang}
            ajobs.append(E.assembly_job(job, case, spec))
            meta.append((u["id"], ci, spec, cov))
    irs, stats = E.run_assembly(ajobs, n_workers=jobs, cores=cores)
    build_s = E.job_seconds(stats, len(ajobs))
    out = {}
    for (uid, ci, spec, cov), ir, bs in zip(meta, irs, build_s):
        c = E.counts(ir)
        cand = {"covering": ci, "pieces": [[p["case"], p["entry"]] for p in spec["pieces"]],
                "sum_piece_n_2q": cov["n_2q"], "finished_cost_key": E.cost_key(c), "n_pieces": cov["n_pieces"],
                "build_s": bs}
        cur = out.get(uid)
        if cur is None:
            out[uid] = dict(spec, cost_key_set0=E.cost_key(c), candidates=[cand], signature=spec_signature(spec))
            continue
        cur["candidates"].append(cand)
        if (E.cost_key(c), cov["n_pieces"]) < (cur["cost_key_set0"], len(cur["pieces"])):
            keep = cur["candidates"]
            out[uid] = dict(spec, cost_key_set0=E.cost_key(c), candidates=keep, signature=spec_signature(spec))
    return out


def verify(enc: str, specs: dict, units: list, jobs: int = 1, cores=None, log=None) -> dict:
    """End-to-end X1-X5 (full mode) of the kept assembled circuits: one evaluate_program call per task.
    Returns {unit id: verification record}."""
    import hc_evaluate as E
    by_id = {u["id"]: u for u in units}
    out = {}
    for task in sorted({by_id[i]["task"] for i in specs}):
        ids = [i for i in specs if by_id[i]["task"] == task]
        cases = []
        for i in ids:
            if by_id[i]["case"].key not in {c.key for c in cases}:
                cases.append(by_id[i]["case"])
        asm = {by_id[i]["case"].key: specs[i] for i in ids}
        r = E.evaluate_program(MARKER, task, "full", cases=cases, assembly=asm, jobs=jobs, cores=cores, log=log)
        rows = {row["key"]: row for row in r["cases"]}
        for i in ids:
            row = rows.get(by_id[i]["case"].key)
            if row is None:
                out[i] = {"valid": False, "reason": r["reason"], "message": r["message"][:600], "evaluated": False}
                if r.get("timeout") is not None:
                    out[i]["timeout"] = r["timeout"]                # Amendment A2.4: the record of the L2 hit
                continue
            x1 = row["checks"].get("X1", {})
            out[i] = {"valid": bool(row.get("valid")) and x1.get("pass", False), "reason": row["reason"],
                      "message": row["message"][:600], "evaluated": True, "cost_key": row.get("cost_key"),
                      "costs": row.get("costs"), "X1_max_error": x1.get("max_error"),
                      "X1_complete": x1.get("complete"), "X1_sets": [
                          {k: v for k, v in s.items() if k in ("set", "signs", "max_error", "n_columns", "cached",
                                                                "max_prune_bound", "rounding_bound", "global_phases",
                                                                "core_s")} for s in x1.get("per_set", [])],
                      "X5": row["checks"].get("X5", {}).get("max_outside_weight"),
                      "skeleton": row["checks"].get("skeleton"), "affine_max_residual":
                          row["checks"].get("affine", {}).get("max_residual"),
                      "coverage": {k: v for k, v in row.get("coverage", {}).items()
                                   if k in ("applies", "covered", "n_sets_used", "min_amplitude")},
                      "evaluation": {"core_s": r.get("core_s"), "wall_s": r.get("wall_s"), "task": task}}
    return out

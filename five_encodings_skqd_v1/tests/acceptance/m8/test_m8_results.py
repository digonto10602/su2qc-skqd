"""M8 -- the committed result files of the multi-angle T count (results/angles/) and of the re-evaluation of the archive (results/rerank/),
written by `scripts/m8_angles.py` (plan prompts/005 sections 4, 5 step 8.4).  These tests read result files; they fail with "missing result
file" until step 8.4 has produced them.

    results/angles/<variant>_<encoding>_2x<L>.json   (27 files)
        {"provenance", "encoding", "Lx", "variant", "eps_T", "points": angles.points(Lx),
         "rows": [{"point": id, "step": {"cx", "n_rot", "t_fixed", "T", "n_circuits"}, "circuits": [row], "terms": [row]}]  (one per point, in order),
         "stats": {"step": {"cx", "T_min", "T_max", "T_sum", "n_points", "T_mean", "T_mean_production", "T_counting_point"},
                   "terms": [{"term", "cx", "T_min", "T_max", "T_sum", "T_mean"}]},
         "sources": {"terms": [{"term", "source", "parts", "why", "fallback", "cx"}], "circuits": [same, for the circuits of the step],
                     "constant_over_points", "n_circuits", "n_uncompressed_circuits", "cx_step", "cx_uncompressed", "n_fallbacks"},
         "summary": {"checks": {...}, "status"}}
    results/rerank/<task>.json                       (4 files)
        {"provenance", "task", "encoding", "aggregate", "eps_T", "points": [point id], "n_points",
         "entries": [{"id", "round", "family", "program", "program_sha256", "key_single", "rows": [rerank row], "reproduces_archive",
                      + every key of rerank.statistic}],
         "ranking_single", "ranking_multi", "best_single", "best_multi", "adopted", "adopted_rank_multi", "adopted_is_best_multi",
         "adopted_dominated_by": [entry id]  (plan 005 section 3.2; a non-empty list is a stop condition, not a test failure),
         "summary": {"checks": {...}, "status"}}
Golden values with provenance: `results/counts/*.json` (M3, M4, M7; an independent generation of the same counts at one angle) and
`compress/archive/*/entries/*.json` (the evaluator's own numbers of the loop).  Tolerances: plan 005 section 7 (T24, T25).

`FENC_RESULTS` (environment) replaces `results/` by another folder; like `FENC_SRC` it exists only so that the planner could run these
tests against its prototype -- testers and the milestone gate MUST run with both unset.
"""
import json
import os
import pathlib

import pytest

from conftest import ENCODINGS, STUDY, fenc, skqd_model

RESULTS = pathlib.Path(os.environ["FENC_RESULTS"]).resolve() if os.environ.get("FENC_RESULTS") else STUDY / "results"
COUNTS = STUDY / "results" / "counts"           # committed since M3 / M4 / M7
VARIANTS = ("general", "compressed", "m7")
TASKS = ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag")
COUNTING = "prod:g2=4:2B=0:k=1"
KEY_POINT = "gen:0.37"
TOL_THETA = 4e-8
FILES = [(v, e, L) for L in (2, 3, 4) for e in ENCODINGS for v in VARIANTS]
SUMS = ("cx", "n_rot", "t_fixed", "T")


def _load(*rel):
    f = RESULTS.joinpath(*rel)
    assert f.is_file(), f"missing result file {f} (plan 005 step 8.4: scripts/m8_angles.py)"
    return json.loads(f.read_text())


def _angles(v, e, L):
    return _load("angles", f"{v}_{e}_2x{L}.json")


def _fid(v):
    return f"{v[0]}-{v[1]}-2x{v[2]}"


# ------------------------------------------------------------------------------------------------ provenance
def test_M8_G0_result_files_are_clean_and_from_one_commit():
    docs = [_angles(*f) for f in FILES] + [_load("rerank", f"{t}.json") for t in TASKS]
    commits = set()
    for d in docs:
        p = d["provenance"]
        assert p["git_dirty_study"] is False and p["git_dirty_package_src"] is False and p["provenance_errors"] == []
        assert d["summary"]["status"] == "PASS" and all(d["summary"]["checks"].values()), d["summary"]["checks"]
        assert d["eps_T"] == 1e-6
        commits.add(p["git_commit"])
    assert len(commits) == 1


# ------------------------------------------------------------------------------------------------ results/angles
@pytest.mark.parametrize("f", [pytest.param(f, id=_fid(f), marks=[pytest.mark.slow] if f[2] == 4 else []) for f in FILES if f[0] == "general"])
def test_M8_G1_the_files_hold_the_angle_points_of_the_plan(f):
    pts = fenc("angles").points(f[2])
    for v in VARIANTS:
        d = _angles(v, f[1], f[2])
        assert (d["variant"], d["encoding"], d["Lx"]) == (v, f[1], f[2])
        assert [p["id"] for p in d["points"]] == [p["id"] for p in pts] == [r["point"] for r in d["rows"]]
        for a, b in zip(d["points"], pts):
            assert {k: a[k] for k in ("origin", "g2", "m", "twoB", "k")} == {k: b[k] for k in ("origin", "g2", "m", "twoB", "k")}
            assert abs(a["theta"] - b["theta"]) <= TOL_THETA, a["id"]


@pytest.mark.parametrize("f", [pytest.param(f, id=_fid(f)) for f in FILES])
def test_M8_G2_the_counting_point_reproduces_the_committed_counts(f):
    """Golden values: results/counts/<variant>_<enc>_2x<L>.json was generated at M3 / M4 / M7 at the angle dt(g2 = 4, B = 0)."""
    v, e, L = f
    d = _angles(v, e, L)
    c = json.loads((COUNTS / f"{v}_{e}_2x{L}.json").read_text())
    row = {r["point"]: r for r in d["rows"]}[COUNTING]
    point = {p["id"]: p for p in d["points"]}[COUNTING]
    assert abs(point["theta"] - c["provenance"]["parameters"]["theta"]) <= 1e-8
    step = [s for s in c["steps"] if s["label"] == "step"][0]
    assert row["step"]["T"] == step["T_1e-6"] and row["step"]["cx"] == step["logical_whole_step"]["cx"]
    assert row["step"]["n_circuits"] == step["n_circuits"] and d["stats"]["step"]["T_counting_point"] == step["T_1e-6"]
    assert [(x["cx"], x["T"]) for x in row["circuits"]] == [(x["logical"]["cx"], x["T_1e-6"]) for x in step["circuits"]]
    terms = [t for t in c["terms"] if t.get("default", True) is not False]
    assert [x["term"] for x in row["terms"]] == [t["term"] for t in terms]
    assert [(x["cx"], x["T"], x["n_rot"], x["t_fixed"]) for x in row["terms"]] == \
        [(t["logical"]["cx"], t["T_1e-6"], t["logical"]["n_rot"], t["logical"]["t_fixed"]) for t in terms]


@pytest.mark.parametrize("f", [pytest.param(f, id=_fid(f)) for f in FILES])
def test_M8_G3_statistics_and_invariants_recomputed_from_the_rows(f):
    d = _angles(*f)
    rows, pts = d["rows"], d["points"]
    assert len(rows) == len(pts) == 21
    for r in rows:                                          # the step is the sum of its circuits, at every point
        assert r["step"] == {**{k: sum(x[k] for x in r["circuits"]) for k in SUMS}, "n_circuits": len(r["circuits"])}
    T = [r["step"]["T"] for r in rows]
    prod = [r["step"]["T"] for r, p in zip(rows, pts) if p["origin"] == "production"]
    cxs = {r["step"]["cx"] for r in rows}
    assert len(cxs) == 1, f"{f}: the CX count of the step depends on the angle point: {sorted(cxs)}"
    s = d["stats"]["step"]
    assert (s["cx"], s["T_min"], s["T_max"], s["T_sum"], s["n_points"]) == (cxs.pop(), min(T), max(T), sum(T), 21)
    assert s["T_mean"] == pytest.approx(sum(T) / 21, rel=1e-12) and len(prod) == 16
    assert s["T_mean_production"] == pytest.approx(sum(prod) / 16, rel=1e-12)
    names = [x["term"] for x in rows[0]["terms"]]
    assert [x["term"] for x in d["stats"]["terms"]] == names
    for i, st in enumerate(d["stats"]["terms"]):
        tt = [r["terms"][i]["T"] for r in rows]
        assert all(r["terms"][i]["term"] == names[i] for r in rows)
        assert {r["terms"][i]["cx"] for r in rows} == {st["cx"]}, f"{f} {names[i]}: CX depends on the angle point"
        assert (st["T_min"], st["T_max"], st["T_sum"]) == (min(tt), max(tt), sum(tt)) and st["T_mean"] == pytest.approx(sum(tt) / 21, rel=1e-12)


@pytest.mark.parametrize("f", [pytest.param(f, id=_fid(f)) for f in FILES])
def test_M8_G4_sources_are_the_same_at_every_point_and_agree_with_the_m7_counts(f):
    v, e, L = f
    d = _angles(v, e, L)
    src = d["sources"]
    key = lambda x: (x["term"], x["source"], x["parts"], x["why"], x["fallback"])
    for r in d["rows"]:
        assert [key(x) for x in r["terms"]] == [key(x) for x in src["terms"]], f"{f} {r['point']}"
        assert [key(x) for x in r["circuits"]] == [key(x) for x in src["circuits"]], f"{f} {r['point']}"
    assert src["constant_over_points"] is True
    circ = src["circuits"]
    assert all(x["source"] in ("uncompressed", "archive", "loop", "loop+archive") for x in circ + src["terms"])
    assert src["n_circuits"] == len(circ) and src["cx_step"] == sum(x["cx"] for x in circ) == d["stats"]["step"]["cx"]
    assert src["n_uncompressed_circuits"] == sum(1 for x in circ if x["source"] == "uncompressed")
    assert src["cx_uncompressed"] == sum(x["cx"] for x in circ if x["source"] == "uncompressed")
    assert src["n_fallbacks"] == sum(1 for x in circ if x["fallback"]) + sum(1 for x in src["terms"] if x["fallback"])
    if v == "general":
        assert src["n_uncompressed_circuits"] == len(circ) and all(x["why"] == "variant general" for x in circ + src["terms"])
    if v == "m7":                                           # golden: the adoption record of results/counts/m7_* (M7, step 7.6)
        c = json.loads((COUNTS / f"m7_{e}_2x{L}.json").read_text())
        assert [x["source"].startswith("loop") for x in src["terms"]] == [bool(t["m7_adopted"]) for t in c["terms"]]
        assert [x["source"].startswith("loop") for x in circ] == [bool(x["m7_adopted"]) for x in c["steps"][0]["circuits"]]
        assert src["n_fallbacks"] == 0 if c["summary"]["n_fallbacks"] == 0 else src["n_fallbacks"] > 0


@pytest.mark.slow
@pytest.mark.parametrize("v,e,L,ids", [("m7", "lsh", 2, ("gen:1.7", "prod:g2=2:2B=2:k=3")), ("m7", "spinnet", 3, ("prod:g2=4:2B=2:k=2",)),
                                       ("m7", "twelve", 2, ("gen:-2.9",)), ("general", "spinnet", 2, ("gen:0.123",)),
                                       ("compressed", "twelve", 3, ("prod:g2=2:2B=0:k=4",))])
def test_M8_G5_a_fresh_process_reproduces_the_committed_rows(v, e, L, ids):
    """Reproducibility: the number of a point is the number of a fresh interpreter that builds only that point (plan 005 section 3.1)."""
    d = _angles(v, e, L)
    pts, rows = {p["id"]: p for p in d["points"]}, {r["point"]: r for r in d["rows"]}
    key = lambda x: (x["term"], x["cx"], x["n_rot"], x["t_fixed"], x["T"], x["source"], x["parts"], x["fallback"])
    for i in ids:
        p = pts[i]
        got = fenc("angles").count_point(e, L, v, p["theta"], p["g2"], p["m"], isolated=True)
        assert got["step"] == rows[i]["step"], f"{v} {e} 2x{L} {i}"
        assert [key(x) for x in got["circuits"]] == [key(x) for x in rows[i]["circuits"]]
        assert [key(x) for x in got["terms"]] == [key(x) for x in rows[i]["terms"]]


# ------------------------------------------------------------------------------------------------ results/rerank
def _archive(task):
    d = STUDY / "compress" / "archive" / task / "entries"
    return {f.stem: json.loads(f.read_text()) for f in sorted(d.glob("*.json"))}


def _own_statistic(rows, aggregate):
    by = {}
    for r in rows:
        by.setdefault(r["case"], []).append(r)
    agg = sum if aggregate == "sum" else max
    n = {len(v) for v in by.values()}
    assert len(n) == 1
    n = n.pop()
    slots = [agg(v[i]["T"] for v in by.values()) for i in range(n)]
    cx = agg(v[0]["cx"] for v in by.values())
    t_sum = agg(sum(r["T"] for r in v) for v in by.values())
    depth, qubits = max(r["depth"] for r in rows), max(r["qubits"] for r in rows)
    ids = [r["point"] for r in next(iter(by.values()))]
    assert all([r["point"] for r in v] == ids for v in by.values())
    return {"cx": cx, "T_sum": t_sum, "n_points": n, "T_min": min(slots), "T_max": max(slots), "depth": depth, "qubits": qubits,
            "T_by_point": dict(zip(ids, slots)), "key_multi": [cx, t_sum, depth, qubits],
            "baseline_builds": sum(1 for r in rows if r["baseline_calls"]),
            "baseline_same_builds": sum(1 for r in rows if r["same_as_baseline"]), "n_builds": len(rows)}


def _dominates(b, a):
    """Plan 005 section 3.2: b is nowhere worse than a (CX, depth, wires, T at every point) and somewhere better."""
    pts = list(a["T_by_point"])
    le = b["cx"] <= a["cx"] and b["depth"] <= a["depth"] and b["qubits"] <= a["qubits"] and all(b["T_by_point"][p] <= a["T_by_point"][p] for p in pts)
    lt = b["cx"] < a["cx"] or b["depth"] < a["depth"] or b["qubits"] < a["qubits"] or any(b["T_by_point"][p] < a["T_by_point"][p] for p in pts)
    return le and lt


@pytest.mark.parametrize("task", TASKS)
def test_M8_H1_every_archive_entry_is_there_and_reproduces_its_archived_key(task):
    """Integrity identity: at the evaluator's key angle (theta = 0.37) the re-evaluation gives, case by case, the CX, T(1e-6), depth and wires
    stored in the archive entry by the frozen evaluator during the loop."""
    d = _load("rerank", f"{task}.json")
    arch = _archive(task)
    tk = fenc("compress.tasks").get(task)
    assert d["task"] == task and d["aggregate"] == tk.aggregate and d["encoding"] == tk.encoding
    assert [e["id"] for e in d["entries"]] == sorted(arch)
    n_lat = {"twelve-hop": 3, "lsh-transcoder": 0}.get(task, 1)
    assert d["n_points"] == len(d["points"]) == 5 + 16 * n_lat and d["points"][0] == KEY_POINT
    cases = [c.key for c in tk.cases("full")]
    for e in d["entries"]:
        a = arch[e["id"]]
        assert a["valid"] is True and e["program_sha256"] == a["program_sha256"] and e["key_single"] == a["key"] and e["program"] == a["program"]
        assert [(r["case"], r["point"]) for r in e["rows"]] == [(c, p) for c in cases for p in d["points"]]
        at_key = {r["case"]: r for r in e["rows"] if r["point"] == KEY_POINT}
        for c in a["cases"]:
            r = at_key[c["key"]]
            assert (r["cx"], r["T"], r["depth"], r["qubits"]) == (c["cx"], c["t_eps"], c["depth"], c["qubits"]), f"{task}/{e['id']} {c['key']}"
        assert e["reproduces_archive"] is True


@pytest.mark.parametrize("task", TASKS)
def test_M8_H2_multi_angle_key_and_ranking_recomputed_from_the_rows(task):
    d = _load("rerank", f"{task}.json")
    own = {}
    for e in d["entries"]:
        s = _own_statistic(e["rows"], d["aggregate"])
        for k, v in s.items():
            assert e[k] == v, f"{task}/{e['id']} {k}: file {e[k]} recomputed {v}"
        assert e["T_mean"] == pytest.approx(s["T_sum"] / s["n_points"], rel=1e-12)
        for case in {r["case"] for r in e["rows"]}:        # CX is the first key element: one value per case at every point
            assert len({r["cx"] for r in e["rows"] if r["case"] == case}) == 1, f"{task}/{e['id']} {case}: CX depends on the angle"
        assert e["key_multi"][0] == e["key_single"][0]
        own[e["id"]] = s
    multi = sorted(own, key=lambda i: (own[i]["key_multi"], i))
    single = sorted(own, key=lambda i: ({e["id"]: e["key_single"] for e in d["entries"]}[i], i))
    assert d["ranking_multi"] == multi and d["ranking_single"] == single
    assert d["best_multi"] == multi[0] and d["best_single"] == single[0]
    assert own[multi[0]]["cx"] == own[single[0]]["cx"]      # CX stays the primary key: the best CX is the same under both keys
    comp = json.loads((STUDY / "results" / "compress" / f"{task}.json").read_text())
    adopted = comp["adopted"]["id"] if comp["adopted"] else None
    assert d["adopted"] == adopted and d["best_single"] == comp["best"]["id"]
    if adopted is not None:
        assert d["adopted_rank_multi"] == multi.index(adopted) + 1 and d["adopted_is_best_multi"] == (multi[0] == adopted)
        assert d["adopted_dominated_by"] == sorted(i for i in own if i != adopted and _dominates(own[i], own[adopted]))


def _eta_case(L, link):
    eta = complex(skqd_model(L).lat.eta(link))
    for key, val in (("eta=i", 1j), ("eta=+1", 1.0), ("eta=-1", -1.0)):
        if abs(eta - val) < 1e-12:
            return key
    raise AssertionError(f"unexpected eta {eta} on link {link} of 2x{L}")


@pytest.mark.parametrize("task", TASKS)
def test_M8_H3_the_baseline_record_has_a_positive_control_and_agrees_with_variant_m7(task):
    """The seed must be recorded as baseline in every build (the record can say yes).  The rows of the ADOPTED entry are then compared, build by
    build, with what `fenc.terms.m7` produced by a different code path and in a different process history (results/angles/m7_*: one fresh process
    per point): the fallback flag against the baseline record, and T(1e-6) -- for spinnet-hop and lsh-diag also CX (the program's circuit is the
    term circuit); for twelve-hop the term adds the Jordan-Wigner CZ layers, which carry CX but no T."""
    d = _load("rerank", f"{task}.json")
    seed = [e for e in d["entries"] if e["family"] == "seed"]
    assert len(seed) == 1 and seed[0]["baseline_builds"] == seed[0]["baseline_same_builds"] == seed[0]["n_builds"] > 0
    if d["adopted"] is None or task == "lsh-transcoder":
        return
    ad = [e for e in d["entries"] if e["id"] == d["adopted"]][0]
    rows = {(q["case"], q["point"]): q for q in ad["rows"]}
    enc, kind = {"spinnet-hop": ("spinnet", "hop"), "lsh-diag": ("lsh", "diag"), "twelve-hop": ("twelve", "hop")}[task]
    n = 0
    for L in (2, 3, 4):
        a = _angles("m7", enc, L)
        for r in a["rows"]:
            for x in r["terms"]:
                if x["kind"] != kind:
                    continue
                if task == "spinnet-hop":
                    key = (f"2x{L}-hop{x['index']}", r["point"])
                elif task == "lsh-diag":
                    key = (f"2x{L}", r["point"])
                else:
                    key = (_eta_case(L, int(x["index"])), r["point"].replace("prod:", f"prod:2x{L}:"))
                q = rows[key]
                tag = f"{task} {key}"
                assert (q["baseline_calls"] > 0) == bool(x["fallback"]), tag
                if x["source"] == "uncompressed":
                    continue                               # the program's circuit was not adopted for this term: nothing to compare
                assert q["T"] == x["T"], f"{tag}: T {q['T']} in results/rerank, {x['T']} in results/angles"
                if task != "twelve-hop":
                    assert q["cx"] == x["cx"], tag
                n += 1
    assert n > 0


@pytest.mark.slow
@pytest.mark.parametrize("task", TASKS)
def test_M8_H4_a_fresh_worker_reproduces_the_rows_of_the_adopted_entry(task):
    """Reproducibility of results/rerank.  A task built one build per fresh worker (rerank.ISOLATE_BUILDS) is checked on three generic points --
    its builds are independent by construction (H3 compares all of them with results/angles); the other tasks are rebuilt whole (one worker,
    the order of the file)."""
    rerank = fenc("compress.rerank")
    d = _load("rerank", f"{task}.json")
    eid = d["adopted"] or d["best_single"]
    want = [e for e in d["entries"] if e["id"] == eid][0]["rows"]
    if task in rerank.ISOLATE_BUILDS:
        pts = [p for p in fenc("angles").task_points(task, want[0]["case"]) if p["origin"] == "generic"][::2]     # 0.37, 1.7, -2.9: the same for every case
        keep = {p["id"] for p in pts}
        assert len(pts) == 3
        rows, want = rerank.entry_rows(task, eid, points=pts), [r for r in want if r["point"] in keep]
    else:
        rows = rerank.entry_rows(task, eid)
    strip = lambda r: {k: v for k, v in r.items() if k != "theta"}
    assert [strip(r) for r in rows] == [strip(r) for r in want]
    assert all(abs(a["theta"] - b["theta"]) <= TOL_THETA for a, b in zip(rows, want))

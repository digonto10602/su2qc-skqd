"""M8 -- T(1e-6) at several rotation angles, and where every circuit comes from (owner decisions of 2026-11-19 on Q10 and
on audit 006 N5); plan prompts/005 sections 3.1, 3.3, 4; METHODS sections 9 ("T at several angles") and 14.

Interface under test (new module `fenc.angles`):
    angles.GENERIC_THETAS = (0.37, -0.91, 1.7, 0.123, -2.9)   tasks.THETAS followed by the two further angles of reports/tests/055
    angles.COUNTING_POINT = "prod:g2=4:2B=0:k=1"              the angle of the counts files of M3 / M4 / M7
    angles.points(Lx) -> [point] * 21                         point = {"id", "origin" ("generic" | "production"), "theta", "g2", "m",
                                                              "twoB", "k"}; 5 generic points at (g2, m) = tasks.diag_point(theta), then
                                                              theta = k * dt(Lx, g2, 2B) for g2 in (4, 2), 2B in (0, 2), k in 1..4
    angles.task_points(task_id, case_key) -> [point]          the points of a case of a loop task (ValueError for an unknown task)
    angles.step_rows(encoding, Lx, variant, theta, g2, m=None) -> [row]     the circuits of terms.build_step, in order
    angles.term_rows(encoding, Lx, variant, theta, g2, m=None) -> [row]     terms.build_term for every term of terms.term_sequence
    angles.count_point(encoding, Lx, variant, theta, g2, m=None, isolated=False) -> {"step": {"cx", "n_rot", "t_fixed", "T",
                                                              "n_circuits"}, "circuits": step rows, "terms": term rows, ...}
    angles.classify(tc, general_tc) -> {"source", "parts", "why", "fallback"}
    row = {"term" ("diag", "hop3", "plaq0", "transcoder", "transcoder_dagger"), "kind", "index", "cx", "n_rot", "t_fixed", "T",
           "source", "parts", "why", "fallback"}
source: "uncompressed" iff the circuit equals the circuit of variant "general" gate for gate (names, wires, data qubits; parameters to
1e-12) -- decided by the CIRCUIT, never by a label; otherwise "loop" / "archive" / "loop+archive" with parts "loop:<task>/<entry>",
"archive:<encoding>/<entry>".  why (only for "uncompressed"): "variant general", "no compressed circuit for this term",
"loop program not cheaper", "loop program called ctx.baseline()".
Tolerances: plan 005 section 7 (T24 angles, T25 counts exact, T26 gate lists).
"""
import math

import pytest

from conftest import ENCODINGS, POINTS, circuit_ops, exact_reference, fenc, same_ops, term_list

GENERIC = (0.37, -0.91, 1.7, 0.123, -2.9)
VARIANTS = ("general", "compressed", "m7")
WHY = ("variant general", "no compressed circuit for this term", "loop program not cheaper", "loop program called ctx.baseline()")
TOL_THETA = 4e-8          # T24: KMAX (4) times the Delta t tolerance 1e-8 of plan 002 T2
EPS_T = 1e-6
SLOW = pytest.mark.slow


def _lx(*fast, slow=()):
    return [pytest.param(L) for L in fast] + [pytest.param(L, marks=SLOW) for L in slow]


def _recount(circuit):
    """(cx, n_rot, t_fixed, T) from the vendored lowering and pygridsynth, without fenc.counts."""
    from su2plaq.metrics.cliffordt import pygridsynth_tcount
    from su2plaq.metrics.logical import logical_metrics

    m = logical_metrics(circuit)
    return int(m["cx"]), int(m["n_rot"]), int(m["t_fixed"]), int(m["t_fixed"] + sum(pygridsynth_tcount(a, EPS_T) for a in m["rz_angles"]))


def _name(kind, index):
    return kind if kind in ("diag", "transcoder", "transcoder_dagger") else f"{kind}{index}"


def _same_circuit(a, b):
    return (list(a.qubits) == list(b.qubits) and a.circuit.num_qubits == b.circuit.num_qubits
            and same_ops(circuit_ops(a.circuit, drop_identity=False), circuit_ops(b.circuit, drop_identity=False)))


def _label(parts):
    kinds = {p.split(":")[0] for p in parts}
    return {frozenset(["loop"]): "loop", frozenset(["archive"]): "archive", frozenset(["loop", "archive"]): "loop+archive"}[frozenset(kinds)]


def _three_points(Lx):
    pts = {p["id"]: p for p in fenc("angles").points(Lx)}
    return [pts["prod:g2=4:2B=0:k=1"], pts["gen:-0.91"], pts["prod:g2=2:2B=2:k=4"]]


# ------------------------------------------------------------------------------------------------ the angle set
@pytest.mark.parametrize("Lx", _lx(2, 3, slow=(4,)))
def test_M8_A1_points_are_the_evaluator_angles_the_055_angles_and_the_production_angles(Lx):
    angles, tasks = fenc("angles"), fenc("compress.tasks")
    assert tuple(angles.GENERIC_THETAS) == GENERIC and tuple(angles.GENERIC_THETAS[:3]) == tuple(tasks.THETAS)
    assert angles.COUNTING_POINT == "prod:g2=4:2B=0:k=1"
    pts = angles.points(Lx)
    assert len(pts) == 21 and len({p["id"] for p in pts}) == 21
    for p in pts:
        assert set(p) == {"id", "origin", "theta", "g2", "m", "twoB", "k"}
    for p, th in zip(pts[:5], GENERIC):
        assert p["origin"] == "generic" and p["theta"] == th and p["id"] == f"gen:{th:g}" and p["twoB"] is None and p["k"] is None
        assert (p["g2"], p["m"]) == tuple(tasks.diag_point(th))
    want = [(g2, m, twoB, k) for g2, m in POINTS for twoB in (0, 2) for k in (1, 2, 3, 4)]
    assert len(pts[5:]) == len(want) == 16
    for p, (g2, m, twoB, k) in zip(pts[5:], want):
        assert p["origin"] == "production" and p["id"] == f"prod:g2={g2:g}:2B={twoB}:k={k}"
        assert (p["g2"], p["m"], p["twoB"], p["k"]) == (g2, m, twoB, k)
        assert abs(p["theta"] - k * float(exact_reference(Lx, g2, twoB).dt)) <= TOL_THETA, p["id"]
    counting = [p for p in pts if p["id"] == angles.COUNTING_POINT]
    assert len(counting) == 1 and counting[0]["theta"] == fenc("ks").reference(Lx, 4.0, 0)["dt"]       # the angle of results/counts/*
    for p in pts:                         # generic angles only: no point within 0.01 of a multiple of pi/2 (audit 006 N4)
        x = p["theta"] / (math.pi / 2)
        assert abs(x - round(x)) > 1e-2, p["id"]


def test_M8_A2_task_points():
    angles = fenc("angles")
    ids = lambda pts: [p["id"] for p in pts]
    assert angles.task_points("spinnet-hop", "2x3-hop2") == angles.points(3)
    assert angles.task_points("lsh-diag", "2x2") == angles.points(2)
    tr = angles.task_points("lsh-transcoder", "corner")
    assert ids(tr) == [f"gen:{t:g}" for t in GENERIC] and tr == angles.task_points("lsh-transcoder", "interior")
    with pytest.raises(ValueError):
        angles.task_points("no-such-task", "x")


@pytest.mark.slow
def test_M8_A2_task_points_of_the_lattice_free_task():
    """twelve-hop has one circuit per eta for all lattices: its points are the 5 generic angles and the production angles of 2x2, 2x3, 2x4."""
    angles = fenc("angles")
    pts = angles.task_points("twelve-hop", "eta=i")
    assert pts == angles.task_points("twelve-hop", "eta=+1") == angles.task_points("twelve-hop", "eta=-1")
    assert len(pts) == 5 + 3 * 16 and len({p["id"] for p in pts}) == len(pts)
    assert [p["id"] for p in pts[:5]] == [f"gen:{t:g}" for t in GENERIC]
    for i, Lx in enumerate((2, 3, 4)):
        block, ref = pts[5 + 16 * i: 5 + 16 * (i + 1)], angles.points(Lx)[5:]
        for p, q in zip(block, ref):
            assert p["id"] == q["id"].replace("prod:", f"prod:2x{Lx}:") and {k: v for k, v in p.items() if k != "id"} == {k: v for k, v in q.items() if k != "id"}


# ------------------------------------------------------------------------------------------------ counts at a point
@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", _lx(2, slow=(3,)))
def test_M8_A3_step_and_term_rows_are_the_counts_of_the_production_circuits(name, variant, Lx):
    """Every row is the count of the circuit that `fenc.terms` builds (recounted here with the vendored lowering and pygridsynth); the step is
    the sum of its circuits; CX and the number of rotations do not depend on the angle point."""
    angles, terms = fenc("angles"), fenc("terms")
    seen = []
    for p in _three_points(Lx):
        th, g2, m = p["theta"], p["g2"], p["m"]
        rows = angles.step_rows(name, Lx, variant, th, g2, m)
        own = terms.build_step(name, Lx, th, g2, m, variant)
        assert len(rows) == len(own)
        for r, tc in zip(rows, own):
            assert set(r) == {"term", "kind", "index", "cx", "n_rot", "t_fixed", "T", "source", "parts", "why", "fallback"}
            assert r["term"] == _name(tc.meta["kind"], tc.meta.get("index")) and r["kind"] == tc.meta["kind"]
            assert (r["cx"], r["n_rot"], r["t_fixed"], r["T"]) == _recount(tc.circuit), f"{name} 2x{Lx} {variant} {p['id']} {r['term']}"
        trows = angles.term_rows(name, Lx, variant, th, g2, m)
        assert [r["term"] for r in trows] == [_name(k, i) for k, i in term_list(Lx)]
        for r, (kind, index) in zip(trows, term_list(Lx)):
            tc = terms.build_term(name, Lx, kind, index, th, g2, m, variant)
            assert (r["cx"], r["n_rot"], r["t_fixed"], r["T"]) == _recount(tc.circuit), f"{name} 2x{Lx} {variant} {p['id']} {r['term']}"
        cp = angles.count_point(name, Lx, variant, th, g2, m)
        assert cp["step"] == {"cx": sum(r["cx"] for r in rows), "n_rot": sum(r["n_rot"] for r in rows), "t_fixed": sum(r["t_fixed"] for r in rows),
                              "T": sum(r["T"] for r in rows), "n_circuits": len(rows)}
        assert [(r["term"], r["cx"], r["T"], r["source"]) for r in cp["circuits"]] == [(r["term"], r["cx"], r["T"], r["source"]) for r in rows]
        assert [(r["term"], r["cx"], r["T"], r["source"]) for r in cp["terms"]] == [(r["term"], r["cx"], r["T"], r["source"]) for r in trows]
        seen.append(([r["cx"] for r in rows], [r["n_rot"] for r in rows], [r["source"] for r in rows], [r["cx"] for r in trows]))
    assert all(s == seen[0] for s in seen), f"{name} 2x{Lx} {variant}: CX, rotation count or source depends on the angle point"


# ------------------------------------------------------------------------------------------------ where a circuit comes from
@pytest.mark.parametrize("variant", VARIANTS)
@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", _lx(2, slow=(3, 4)))
def test_M8_S1_uncompressed_means_gate_for_gate_the_general_circuit(name, variant, Lx):
    """source == "uncompressed" exactly for the terms whose circuit is the circuit of variant "general" (compared here gate by gate);
    every other circuit names what it is made of, and the names agree with the circuit's own meta."""
    angles, terms = fenc("angles"), fenc("terms")
    p = _three_points(Lx)[0]
    th, g2, m = p["theta"], p["g2"], p["m"]
    rows = angles.term_rows(name, Lx, variant, th, g2, m)
    for r, (kind, index) in zip(rows, term_list(Lx)):
        tc = terms.build_term(name, Lx, kind, index, th, g2, m, variant)
        gen = terms.build_term(name, Lx, kind, index, th, g2, m, "general")
        tag = f"{name} 2x{Lx} {variant} {kind}{index}"
        assert (r["source"] == "uncompressed") == _same_circuit(tc, gen), tag
        assert r["fallback"] == bool(tc.meta.get("m7_fallback")), tag
        if r["source"] == "uncompressed":
            assert r["parts"] == [] and r["why"] in WHY and (r["why"] == "variant general") == (variant == "general"), tag
        else:
            assert r["why"] is None and r["parts"] and r["source"] == _label(r["parts"]), tag
            loops = [f"loop:{x['task']}/{x['entry']}" for x in (tc.meta.get("m7_all") or [])]
            assert [q for q in r["parts"] if q.startswith("loop:")] == loops, tag
            assert all(q.startswith(("loop:", "archive:")) for q in r["parts"]), tag
    if variant == "general":
        assert all(r["source"] == "uncompressed" for r in rows)


@pytest.mark.parametrize("name", ENCODINGS)
def test_M8_S2_variant_compressed_compresses_the_plaquette_only(name):
    """Plan 003 step 4.5: variant "compressed" takes the plaquette from the su2qc-encoding archive; its diagonal and hopping circuits are the
    general ones.  The report must say so (owner decision on N5)."""
    angles, params = fenc("angles"), fenc("params")
    p = _three_points(2)[0]
    arch = "archive:%s/%s" % (("twelve", params.ARCHIVE["twelve"]) if name == "twelve" else ("spinnet", params.ARCHIVE["spinnet"]))
    for r in angles.term_rows(name, 2, "compressed", p["theta"], p["g2"], p["m"]):
        if r["kind"] == "plaq":
            assert (r["source"], r["parts"], r["why"], r["fallback"]) == ("archive", [arch], None, False)
        else:
            assert (r["source"], r["parts"], r["why"], r["fallback"]) == ("uncompressed", [], "no compressed circuit for this term", False)


@pytest.mark.parametrize("variant", VARIANTS)
def test_M8_S3_lsh_step_circuits(variant):
    """The LSH step is transcoder, spin-network terms on the transcoded wires, transcoder^dagger (variant m7: the loop's diagonal first): the
    step rows are compared with the circuits of the general step of the same name."""
    angles, terms = fenc("angles"), fenc("terms")
    p = _three_points(2)[0]
    th, g2, m = p["theta"], p["g2"], p["m"]
    rows = angles.step_rows("lsh", 2, variant, th, g2, m)
    own = terms.build_step("lsh", 2, th, g2, m, variant)
    gen = {_name(tc.meta["kind"], tc.meta.get("index")): tc for tc in terms.build_step("lsh", 2, th, g2, m, "general")}
    assert sorted(r["term"] for r in rows) == sorted(gen) and len({r["term"] for r in rows}) == len(rows)
    assert {"transcoder", "transcoder_dagger", "diag"} <= {r["term"] for r in rows}
    for r, tc in zip(rows, own):
        assert (r["source"] == "uncompressed") == _same_circuit(tc, gen[r["term"]]), f"lsh step {variant} {r['term']}"
        if r["source"] != "uncompressed":
            assert [q for q in r["parts"] if q.startswith("loop:")] == [f"loop:{x['task']}/{x['entry']}" for x in (tc.meta.get("m7_all") or [])]


def test_M8_S4_classification_controls():
    """Fabricated inputs: the label follows the circuit and the fallback record, never a claim in the meta."""
    angles, terms = fenc("angles"), fenc("terms")
    TC = terms.TermCircuit
    p = _three_points(2)[0]
    th, g2, m = p["theta"], p["g2"], p["m"]
    gen = terms.build_term("spinnet", 2, "hop", 0, th, g2, m, "general")
    comp = terms.build_term("spinnet", 2, "hop", 0, th, g2, m, "compressed")
    loop = terms.build_term("spinnet", 2, "hop", 0, th, g2, m, "m7")
    assert angles.classify(gen, gen) == {"source": "uncompressed", "parts": [], "why": "variant general", "fallback": False}
    assert angles.classify(comp, gen) == {"source": "uncompressed", "parts": [], "why": "no compressed circuit for this term", "fallback": False}

    def fake(base, **meta):
        return TC(circuit=base.circuit, qubits=list(base.qubits), n_anc=base.n_anc, meta=dict(base.meta, **meta))

    info = {"task": "spinnet-hop", "entry": "r09-T-009", "program": "p.py", "program_sha256": "0" * 64}
    fb = fake(comp, variant="m7", m7=None, m7_all=[], m7_detail={"entry": "r09-T-009", "task": "spinnet-hop", "adopted": False, "fallback_to_baseline": True},
              m7_fallback={"task": "spinnet-hop", "entry": "r09-T-009", "case": "2x2-hop0", "reason": "the program called ctx.baseline()"})
    assert angles.classify(fb, gen) == {"source": "uncompressed", "parts": [], "why": "loop program called ctx.baseline()", "fallback": True}
    nc = fake(comp, variant="m7", m7=None, m7_all=[], m7_detail={"entry": "r09-T-009", "task": "spinnet-hop", "adopted": False, "fallback_to_baseline": False})
    assert angles.classify(nc, gen) == {"source": "uncompressed", "parts": [], "why": "loop program not cheaper", "fallback": False}
    liar = fake(comp, variant="m7", m7=info, m7_all=[info], m7_detail={"adopted": True, "fallback_to_baseline": False})
    out = angles.classify(liar, gen)                       # the meta claims a loop program, the circuit is the general one
    assert out["source"] == "uncompressed" and out["parts"] == []
    assert not _same_circuit(loop, gen)                    # (the adopted loop circuit really differs; otherwise the next lines test nothing)
    real = angles.classify(loop, gen)
    assert real["source"] == "loop" and real["why"] is None and real["fallback"] is False
    assert real["parts"] == [f"loop:{x['task']}/{x['entry']}" for x in loop.meta["m7_all"]] and len(real["parts"]) == 1
    assert angles.classify(loop, None)["source"] == "loop"  # no general circuit of that name (never "uncompressed" then)
    bare = TC(circuit=loop.circuit, qubits=list(loop.qubits), n_anc=loop.n_anc,
              meta={k: v for k, v in loop.meta.items() if k not in ("m7", "m7_all", "m7_detail", "archive_id", "derived", "derived_from")})
    with pytest.raises(ValueError):                         # differs from the general circuit and names no source: refused, not guessed
        angles.classify(bare, gen)

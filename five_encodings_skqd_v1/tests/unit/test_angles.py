"""Plan 005 step 8.2: fenc.angles -- the angle points, the source label of a circuit, the rows and the isolated protocol (small cases, fixed inputs)."""
import math

import pytest

from fenc import angles, ks, params, terms
from fenc.compress import tasks

TC = terms.TermCircuit


def _fake(base, **meta):
    return TC(circuit=base.circuit, qubits=list(base.qubits), n_anc=base.n_anc, meta=dict(base.meta, **meta))


# ---------------------------------------------------------------------------------------------- points
@pytest.mark.parametrize("Lx", [2, 3])
def test_points_are_the_21_of_the_plan_against_ks_reference(Lx):
    pts = angles.points(Lx)
    assert len(pts) == 21 and [p["id"] for p in pts[:5]] == [f"gen:{t:g}" for t in angles.GENERIC_THETAS]
    prod = pts[5:]
    assert [p["id"] for p in prod] == [f"prod:g2={g2:g}:2B={b}:k={k}" for g2 in (4, 2) for b in (0, 2) for k in (1, 2, 3, 4)]
    for p in prod:
        dt = ks.reference(Lx, p["g2"], p["twoB"])["dt"]
        assert p["theta"] == p["k"] * dt and p["m"] == params.POINTS[p["g2"]] and p["origin"] == "production"
    for p in pts[:5]:
        assert (p["g2"], p["m"]) == tuple(tasks.diag_point(p["theta"])) and p["twoB"] is None and p["k"] is None
    assert [p for p in pts if p["id"] == angles.COUNTING_POINT][0]["theta"] == ks.reference(Lx, 4.0, 0)["dt"]
    assert all(abs(p["theta"] / (math.pi / 2) - round(p["theta"] / (math.pi / 2))) > 0.01 for p in pts)      # audit 006 N4


def test_task_points_of_every_task():
    ids = lambda pts: [p["id"] for p in pts]
    assert angles.task_points("spinnet-hop", "2x4-hop7") == angles.points(4)
    assert angles.task_points("lsh-diag", "2x3") == angles.points(3)
    assert ids(angles.task_points("lsh-transcoder", "corner")) == [f"gen:{t:g}" for t in angles.GENERIC_THETAS]
    tw = angles.task_points("twelve-hop", "eta=i")
    assert len(tw) == 5 + 3 * 16 and len(set(ids(tw))) == len(tw) and tw[5]["id"].startswith("prod:2x2:") and tw[-1]["id"].startswith("prod:2x4:")
    with pytest.raises(ValueError):
        angles.task_points("no-such-task", "x")


# ---------------------------------------------------------------------------------------------- classify
def _terms(enc, variant, kind, index=0, theta=0.3, g2=4.0, Lx=2):
    return (terms.build_term(enc, Lx, kind, index, theta, g2, None, variant), terms.build_term(enc, Lx, kind, index, theta, g2, None, "general"))


def test_classify_general_compressed_and_archive_circuits():
    tc, gen = _terms("spinnet", "general", "hop")
    assert angles.classify(tc, gen) == {"source": "uncompressed", "parts": [], "why": "variant general", "fallback": False}
    tc, gen = _terms("spinnet", "compressed", "hop")
    assert angles.classify(tc, gen)["why"] == "no compressed circuit for this term"
    for enc in ("twelve", "spinnet"):
        tc, gen = _terms(enc, "compressed", "plaq")
        assert angles.classify(tc, gen) == {"source": "archive", "parts": [f"archive:{enc}/{params.ARCHIVE[enc]}"], "why": None, "fallback": False}
    tc, gen = _terms("lsh", "compressed", "plaq")             # derived from the spinnet plaquette
    assert angles.classify(tc, gen)["parts"] == [f"archive:spinnet/{params.ARCHIVE['spinnet']}"]
    bad = _fake(tc, derived_from="something else")
    with pytest.raises(ValueError, match="does not name"):
        angles.classify(bad, gen)


def test_classify_loop_loop_plus_archive_and_unattributed():
    loop, gen = _terms("spinnet", "m7", "hop")
    got = angles.classify(loop, gen)
    assert got["source"] == "loop" and got["why"] is None and got["parts"] and all(p.startswith("loop:spinnet-hop/") for p in got["parts"])
    plaq, gplaq = _terms("spinnet", "compressed", "plaq")
    both = _fake(plaq, m7_all=loop.meta["m7_all"])
    assert angles.classify(both, gplaq)["source"] == "loop+archive" and len(angles.classify(both, gplaq)["parts"]) == 2
    bare = TC(circuit=plaq.circuit, qubits=list(plaq.qubits), n_anc=plaq.n_anc, meta={"encoding": "spinnet", "kind": "plaq", "index": 0})
    with pytest.raises(ValueError, match="unattributed"):
        angles.classify(bare, gplaq)
    assert angles.classify(loop, None)["source"] == "loop"


def test_classify_the_label_follows_the_circuit_not_the_meta():
    comp, gen = _terms("spinnet", "compressed", "hop")
    info = {"task": "spinnet-hop", "entry": "r09-T-009"}
    liar = _fake(comp, variant="m7", m7=info, m7_all=[info], archive_id="r02-F1-002", m7_detail={"adopted": True})
    assert angles.classify(liar, gen)["source"] == "uncompressed"
    fb = _fake(comp, variant="m7", m7_all=[], m7_detail={"adopted": False}, m7_fallback={"task": "spinnet-hop", "entry": "x"})
    assert angles.classify(fb, gen) == {"source": "uncompressed", "parts": [], "why": "loop program called ctx.baseline()", "fallback": True}
    nc = _fake(comp, variant="m7", m7_all=[], m7_detail={"adopted": False})
    assert angles.classify(nc, gen)["why"] == "loop program not cheaper"
    other, _ = _terms("spinnet", "general", "hop", theta=0.31)       # another angle: not the same circuit, so not "uncompressed"
    assert not angles.same_circuit(other, gen) and angles.same_circuit(gen, gen)
    assert angles.classify(_fake(gen, m7_all=[info]), gen)["source"] == "uncompressed"       # naming a loop program does not make it one


# ---------------------------------------------------------------------------------------------- rows
def test_rows_of_a_general_step_and_the_isolated_protocol():
    th, g2 = 0.245, 4.0
    cp = angles.count_point("twelve", 2, "general", th, g2)
    assert cp["m"] == params.POINTS[g2] and cp["Lx"] == 2
    assert cp["step"] == {**{k: sum(r[k] for r in cp["circuits"]) for k in ("cx", "n_rot", "t_fixed", "T")}, "n_circuits": len(cp["circuits"])}
    assert [r["term"] for r in cp["terms"]] == ["diag", "hop0", "hop1", "hop2", "hop3", "plaq0"] == [r["term"] for r in cp["circuits"]]
    assert all(r["source"] == "uncompressed" and r["why"] == "variant general" and r["parts"] == [] for r in cp["circuits"] + cp["terms"])
    assert angles.count_point("twelve", 2, "general", th, g2, isolated=True) == cp          # a fresh interpreter gives the same dict


def test_lsh_step_rows_name_the_transcoder_circuits():
    rows = angles.step_rows("lsh", 2, "general", 0.3, 4.0)
    names = [r["term"] for r in rows]
    assert names[0] == "transcoder" and names[-1] == "transcoder_dagger" and "diag" in names and len(set(names)) == len(names)
    assert [r["kind"] for r in rows][0] == "transcoder"

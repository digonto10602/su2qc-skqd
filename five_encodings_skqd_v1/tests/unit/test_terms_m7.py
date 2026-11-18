"""Step 7.6: variant "m7" (fenc.terms.m7): the loop programs wired into the term builders where they are cheaper; fallback detection;
integrity checks.  2x2 and 2x3 only (the locked tests W1-W7 of tests/acceptance/m7 do the exactness on every lattice)."""
import hashlib
import json
import pathlib

import pytest

import fenc  # noqa: F401
from fenc import counts, params
from fenc.compress import archive as A
from fenc.terms import build_step, build_term, m7

G2 = 4.0
TH = 0.31


def _cx(tc):
    return counts.logical(tc.circuit)["cx"]


@pytest.fixture(autouse=True)
def _clean_caches():
    yield
    m7._built.cache_clear()
    m7._module.cache_clear()
    m7._site_maps_cached.cache_clear()


def test_entry_is_the_archive_best_and_the_pin_overrides_it(monkeypatch):
    for t in ("twelve-hop", "spinnet-hop", "lsh-transcoder", "lsh-diag"):
        e = m7.entry(t)
        assert e is not None and e["id"] == A.best(t)["id"] and e["valid"] is True and e["mode"] == "full"
    ids = {e["id"] for e in A.entries("twelve-hop")}
    monkeypatch.setitem(params.M7_PIN, "twelve-hop", "r04-F1-004")
    assert "r04-F1-004" in ids and m7.entry("twelve-hop")["id"] == "r04-F1-004"
    monkeypatch.setitem(params.M7_PIN, "twelve-hop", "r00-seed-000")
    assert m7.entry("twelve-hop") is None                                    # the seed is the production circuit: nothing to adopt
    monkeypatch.setitem(params.M7_PIN, "twelve-hop", "no-such-entry")
    with pytest.raises(ValueError, match="no such archive entry"):
        m7.entry("twelve-hop")


def test_task_without_improvement_is_compressed_gate_for_gate(monkeypatch):
    monkeypatch.setitem(params.M7_PIN, "spinnet-hop", "r00-seed-000")
    cur = build_term("spinnet", 2, "hop", 1, TH, G2, variant="compressed")
    tc = build_term("spinnet", 2, "hop", 1, TH, G2, variant="m7")
    assert tc.meta["m7"] is None and tc.meta["variant"] == "m7"
    assert tc.qubits == cur.qubits and tc.n_anc == cur.n_anc and tc.circuit == cur.circuit


@pytest.mark.parametrize("name,Lx,l,task", [("twelve", 2, 0, "twelve-hop"), ("twelve", 2, 1, "twelve-hop"), ("twelve", 3, 3, "twelve-hop"),
                                            ("spinnet", 2, 0, "spinnet-hop"), ("spinnet", 2, 1, "spinnet-hop"), ("spinnet", 3, 4, "spinnet-hop")])
def test_hop_is_the_programs_circuit_and_names_its_entry(name, Lx, l, task):
    cur = build_term(name, Lx, "hop", l, TH, G2, variant="compressed")
    tc = build_term(name, Lx, "hop", l, TH, G2, variant="m7")
    e = A.best(task)
    assert tc.meta["m7"] == {"task": task, "entry": e["id"], "program": e["program"], "program_sha256": e["program_sha256"]}
    assert tc.meta["m7_all"] == [tc.meta["m7"]] and tc.meta["m7_detail"]["adopted"] is True and not tc.meta["m7_detail"]["fallback_to_baseline"]
    assert _cx(tc) < _cx(cur) and tc.meta["m7_detail"]["cx_program"] == _cx(tc) and tc.meta["m7_detail"]["cx_compressed"] == _cx(cur)
    assert [int(q) for q in tc.qubits] == [int(q) for q in cur.qubits]
    assert hashlib.sha256((m7.STUDY / tc.meta["m7"]["program"]).read_bytes()).hexdigest() == tc.meta["m7"]["program_sha256"]


@pytest.mark.parametrize("name", ["twelve", "spinnet", "lsh"])
def test_plaquette_is_compressed_and_diagonal_is_compressed_except_lsh(name):
    for kind in ("plaq", "diag"):
        cur = build_term(name, 2, kind, 0, TH, G2, variant="compressed")
        tc = build_term(name, 2, kind, 0, TH, G2, variant="m7")
        assert tc.meta["variant"] == "m7"
        if name != "lsh":                                                  # lsh: the plaquette sits inside T^dagger ... T and the diagonal has its own task
            assert tc.meta["m7"] is None and tc.circuit == cur.circuit and tc.qubits == cur.qubits
        assert _cx(tc) <= _cx(cur)


def test_lsh_terms_name_every_entry_they_use():
    diag = build_term("lsh", 2, "diag", 0, TH, G2, variant="m7")
    assert diag.meta["m7"]["task"] == "lsh-diag" and diag.qubits == list(range(12)) and _cx(diag) < _cx(build_term("lsh", 2, "diag", 0, TH, G2, variant="compressed"))
    hop = build_term("lsh", 2, "hop", 0, TH, G2, variant="m7")
    assert {r["task"] for r in hop.meta["m7_all"]} == {"lsh-transcoder", "spinnet-hop"} and hop.meta["m7"] == hop.meta["m7_all"][0]
    plaq = build_term("lsh", 2, "plaq", 0, TH, G2, variant="m7")
    assert [r["task"] for r in plaq.meta["m7_all"]] == ["lsh-transcoder"] and plaq.meta["derived"] is True
    assert _cx(plaq) < _cx(build_term("lsh", 2, "plaq", 0, TH, G2, variant="compressed"))


def test_site_maps_take_the_cheaper_circuit_per_kind():
    maps, adopted, recs = m7.site_maps()
    assert [r["kind"] for r in recs] == ["corner", "interior"] and adopted and adopted[0]["task"] == "lsh-transcoder"
    for r in recs:
        assert r["adopted"] == (r["cx_program"] < r["cx_production"] and not r["fallback_to_baseline"])
        assert counts.logical(maps[r["kind"]])["cx"] == (r["cx_program"] if r["adopted"] else r["cx_production"])


@pytest.mark.parametrize("name,Lx", [("twelve", 2), ("spinnet", 2), ("lsh", 2), ("lsh", 3)])
def test_step_is_cheaper_than_compressed_and_terms_keep_the_group_order(name, Lx):
    sc = build_step(name, Lx, TH, G2, variant="compressed")
    sm = build_step(name, Lx, TH, G2, variant="m7")
    assert sum(map(_cx, sm)) < sum(map(_cx, sc))
    kinds = [tc.meta.get("kind") for tc in sm]
    if name == "lsh":
        assert kinds[:2] == ["diag", "transcoder"] and kinds[-1] == "transcoder_dagger"          # the loop's diagonal acts on the LSH register, first
        assert kinds.count("diag") == 1 and sm[1].meta["m7"]["task"] == "lsh-transcoder" and sm[-1].meta["m7"] == sm[1].meta["m7"]
    else:
        assert kinds == [k for k, _ in __import__("fenc.terms", fromlist=["term_sequence"]).term_sequence(Lx)]
    for tc in sm:
        assert tc.meta["variant"] == "m7" and "m7" in tc.meta


# ------------------------------------------------------------------------------------------------ integrity and fallback
_FALLBACK = '''"""SUMMARY: test program that falls back to the production circuit.
"""
FAMILY = "T"
PARENT = "seed"


def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''


def _fake_entry(tmp_path, source, task="spinnet-hop"):
    (tmp_path / "p.py").write_text(source)
    return {"task": task, "id": "r09-T-009", "program": "p.py", "program_sha256": hashlib.sha256(source.encode()).hexdigest(), "valid": True,
            "reason": "ok", "mode": "full", "error_finite": True, "family": "T", "key": [1, 1, 1, 1]}


def test_a_fallback_to_ctx_baseline_is_detected_and_reported(tmp_path, monkeypatch):
    e = _fake_entry(tmp_path, _FALLBACK)
    monkeypatch.setattr(m7, "STUDY", tmp_path)
    qc, fb = m7.program_circuit("spinnet-hop", e, "2x2-hop0", TH)
    assert fb is True
    cur = build_term("spinnet", 2, "hop", 0, TH, G2, variant="compressed")
    from fenc.compress import evaluate as E
    from fenc.compress import tasks as T
    from fenc.terms import TermCircuit

    _c, ns = E.embed(T.get("spinnet-hop"), m7._cases("spinnet-hop")["2x2-hop0"], qc, 2, 0)
    cand = TermCircuit(circuit=ns.circuit, qubits=list(cur.qubits), n_anc=ns.n_anc, meta=dict(cur.meta))
    out = m7._decide(cur, cand, e, fb, "2x2-hop0")
    assert out.meta["m7"] is None and out.circuit == cur.circuit
    assert out.meta["m7_fallback"] == {"task": "spinnet-hop", "entry": "r09-T-009", "case": "2x2-hop0", "reason": "the program called ctx.baseline()"}
    assert out.meta["m7_detail"]["adopted"] is False and out.meta["m7_detail"]["fallback_to_baseline"] is True


def test_a_program_whose_file_changed_is_refused(tmp_path, monkeypatch):
    e = _fake_entry(tmp_path, _FALLBACK)
    e["program_sha256"] = "0" * 64
    monkeypatch.setattr(m7, "STUDY", tmp_path)
    with pytest.raises(ValueError, match="sha256"):
        m7.program_circuit("spinnet-hop", e, "2x2-hop0", TH)


def test_entry_with_a_wrong_hash_or_not_valid_is_refused(tmp_path, monkeypatch):
    src = pathlib.Path(A.archive_dir("lsh-diag")) / "entries" / "r01-F1-001.json"
    e = json.loads(src.read_text())
    (tmp_path / "compress" / "archive" / "lsh-diag" / "entries").mkdir(parents=True)
    prog = tmp_path / e["program"]
    prog.parent.mkdir(parents=True)
    prog.write_text("not the program")
    (tmp_path / "compress" / "archive" / "lsh-diag" / "index.json").write_text("[]")
    (tmp_path / "compress" / "archive" / "lsh-diag" / "entries" / "r01-F1-001.json").write_text(json.dumps(e))
    monkeypatch.setattr(A.paths, "STUDY", tmp_path)
    monkeypatch.setattr(m7, "STUDY", tmp_path)
    with pytest.raises(ValueError, match="sha256"):
        m7.entry("lsh-diag")
    e2 = dict(e, valid=False, reason="inexact")
    (tmp_path / "compress" / "archive" / "lsh-diag" / "entries" / "r01-F1-001.json").write_text(json.dumps(e2))
    assert m7.entry("lsh-diag") is None                                       # no valid entry: nothing to adopt


def test_diag_program_is_built_at_the_terms_own_coupling_and_mass():
    # theta, g2, m of the second parameter point (not one of the evaluator's three triples): the program must be exact there (W2 checks the lattice)
    tc = build_term("lsh", 2, "diag", 0, 0.7, 2.0, variant="m7")
    assert tc.meta["m7"]["task"] == "lsh-diag" and tc.meta["m7_detail"]["fallback_to_baseline"] is False
    tc2 = build_term("lsh", 2, "diag", 0, 0.7, 2.0, 0.375, variant="m7")
    assert tc2.circuit == tc.circuit

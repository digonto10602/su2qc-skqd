"""Plan 003 step 7.2 / plan 004: the tasks `lsh-transcoder` and `lsh-diag` (small cases; the seeds' full-mode runs are the archive entries,
checked in test_compress_archive.py)."""
import json
import pathlib
import textwrap

import numpy as np
import pytest

from fenc import counts, ks
from fenc.codecs import get_codec
from fenc.compress import evaluate, lsh_lattice, tasks
from fenc.terms import lsh

STUDY = pathlib.Path(__file__).resolve().parents[2]
HEAD = '"""SUMMARY: {summary}\n"""\nFAMILY = "unit"\nPARENT = None\n'
SEED = '''
def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''


def _prog(tmp_path, body=SEED, name="p.py"):
    p = tmp_path / name
    p.write_text(HEAD.format(summary="unit") + textwrap.dedent(body))
    return p


def _counts(name):
    return json.load(open(STUDY / "results" / "counts" / f"general_lsh_2x{name}.json"))


# ---------------------------------------------------------------------------------------------- task objects
def test_transcoder_task_objects():
    t = tasks.get("lsh-transcoder")
    assert t.aggregate == "sum" and t.task_level_lattice and [c.key for c in t.cases("trial")] == ["corner", "interior"] == [c.key for c in t.cases("full")]
    assert [c.n_data for c in t.cases("full")] == [lsh.SITE_WIRES["corner"], lsh.SITE_WIRES["interior"]]
    for c in t.cases("full"):
        ins, outs, amps = c.target(0.37)
        ctx = c.context(0.37)
        assert c.kind == "target" and ctx.kind == c.key and len(ctx.codes) == len(ins) == len(set(ins.tolist())) and np.all(amps == 1)
        assert ctx.codes == [(int(a), int(b)) for a, b in zip(ins, outs)] and sorted(ctx.outputs.tolist()) == sorted(outs.tolist())
        with pytest.raises(TypeError):
            c.local()
    assert tasks.transcoder_lattices("trial") == (2, 3) and tasks.transcoder_lattices("full") == (2, 3, 4)


def test_diag_task_objects():
    t = tasks.get("lsh-diag")
    assert t.aggregate == "sum" and not t.task_level_lattice
    assert [c.key for c in t.cases("trial")] == ["2x2", "2x3"] and [c.key for c in t.cases("full")] == ["2x2", "2x3", "2x4"]
    c = t.cases("trial")[0]
    for th, (g2, m) in tasks.DIAG_POINTS.items():
        ctx = c.context(th)
        assert (ctx.g2, ctx.m, ctx.Lx, ctx.theta) == (g2, m, 2, th) and ctx.layout == get_codec("lsh", 2).layout()
        ins, outs, amps = c.target(th)
        assert np.array_equal(ins, outs) and len(ins) == 58 and np.allclose(np.abs(amps), 1.0)
    assert tasks.DIAG_POINTS == {0.37: (4.0, 0.75), -0.91: (2.0, 0.375), 1.7: (4.0, 0.75)}
    with pytest.raises(TypeError):
        c.local()


def test_diag_target_is_the_sector_diagonal():
    ins, outs, amps = tasks.diag_target(2, 0.37, 4.0, 0.75)
    H = ks.groups(2, 4.0, 0.75)[ks.group_names(2).index("diag")]
    idx = [int(k) for t in (0, 2) for k in ks.model(2).basis.sector(t)]
    assert np.allclose(amps, np.exp(-1j * 0.37 * np.asarray(H.diagonal()).real[idx]), atol=1e-15)
    codec = get_codec("lsh", 2)
    assert ins.tolist() == [int(codec.encode(k)[0][0]) for k in idx]


# ---------------------------------------------------------------------------------------------- seeds: keys equal the counts JSON
def test_seed_keys_equal_the_counts_json(tmp_path):
    corner = (_counts(2)["steps"][0]["circuits"][0]["logical"]["cx"] - 4) // 4          # T at 2x2: 4 corner maps + 4 link-copy CX
    interior = (_counts(3)["steps"][0]["circuits"][0]["logical"]["cx"] - 7 - 4 * corner) // 2     # T at 2x3: 4 corners, 2 interiors, 7 link copies
    r = evaluate.evaluate_program(_prog(tmp_path), "lsh-transcoder")
    assert r["valid"] and r["reason"] == "ok" and r["lattice"] == [] and [c["cx"] for c in r["cases"]] == [corner, interior]
    assert (corner, interior) == (8, 21)
    assert r["key"][0] == corner + interior
    r = evaluate.evaluate_program(_prog(tmp_path), "lsh-diag")
    diag = {L: next(t["logical"]["cx"] for t in _counts(L)["terms"] if t["kind"] == "diag") for L in (2, 3)}
    assert r["valid"] and [c["cx"] for c in r["cases"]] == [diag[2], diag[3]]


# ---------------------------------------------------------------------------------------------- the site maps as data
def test_production_site_maps_hit_their_targets():
    for kind in ("corner", "interior"):
        case = {c.key: c for c in tasks.get("lsh-transcoder").cases("full")}[kind]
        err, slack = evaluate.target_error(lsh.site_map_circuit(kind), case.n_data, *case.target(0.37))
        assert err <= 1e-12 and slack <= 1e-12


def test_lattice_transcoder_from_site_maps_equals_the_production_transcoder():
    maps = {k: lsh.site_map_circuit(k) for k in ("corner", "interior")}
    prod = lsh.transcoder(2)
    mine = lsh.transcoder_from_site_maps(2, maps)
    assert mine.qubits == prod.qubits and mine.n_anc == 0 and mine.meta["spin_wire"] == prod.meta["spin_wire"]
    from fenc import sim

    idx = [int(k) for t in (0, 2) for k in ks.model(2).basis.sector(t)]
    keys = np.array([int(get_codec("lsh", 2).encode(k)[0][0]) for k in idx], dtype=np.int64)
    cols = np.arange(len(idx), dtype=np.int64)
    a = sim.apply(prod, keys, cols, np.ones(len(idx), dtype=complex), len(idx))
    b = sim.apply(mine, keys, cols, np.ones(len(idx), dtype=complex), len(idx))
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]) and np.allclose(a[2], b[2], atol=1e-14)


def test_build_term_with_the_production_site_maps_is_the_production_term():
    maps = {k: lsh.site_map_circuit(k) for k in ("corner", "interior")}
    for kind, i in (("hop", 0), ("plaq", 0)):
        a = lsh.build_term(2, kind, i, 0.3, 4.0, None, "compressed")
        b = lsh.build_term(2, kind, i, 0.3, 4.0, None, "compressed", maps)
        assert a.qubits == b.qubits and a.n_anc == b.n_anc and a.circuit.count_ops() == b.circuit.count_ops()
        assert b.meta["construction"].endswith("site maps supplied (M7 program)")


def test_lattice_checks_pass_for_the_seed_and_fail_for_a_broken_map():
    maps = {k: lsh.site_map_circuit(k) for k in ("corner", "interior")}
    n, err = lsh_lattice.transcoder_error(2, maps)
    assert n == 58 and err <= 1e-12
    bad = {k: v.copy() for k, v in maps.items()}
    ops = [i for i, inst in enumerate(bad["corner"].data) if inst.operation.name == "cx"]
    del bad["corner"].data[ops[0]]
    assert lsh_lattice.transcoder_error(2, bad)[1] >= 1e-3
    terms = lsh_lattice.transcoder_terms({"corner": maps["corner"], "interior": maps["interior"]}, 0.37, "trial")
    kinds = {(t["Lx"], t["kind"]) for t in terms}
    assert {(2, "transcoder"), (3, "transcoder"), (2, "hop"), (2, "plaq"), (3, "hop"), (3, "plaq")} == kinds
    row = lsh_lattice.check_term(next(t for t in terms if t["Lx"] == 2 and t["kind"] == "hop" and t["index"] == 0))
    assert row["term"] == "hop0" and row["cover"] == "pattern" and row["n_columns"] > row["n_label_cover"] and row["error"] <= 1e-10


# ---------------------------------------------------------------------------------------------- invalid programs (plan 003 / 004 row 7.2)
def test_transcoder_site_map_with_one_gate_dropped_is_invalid(tmp_path):
    body = SEED.replace("    qc = ctx.baseline()\n", "    qc = ctx.baseline()\n    if ctx.kind == 'corner':\n        for i, inst in enumerate(qc.data):\n"
                        "            if inst.operation.name == 'cx':\n                del qc.data[i]\n                break\n")
    r = evaluate.evaluate_program(_prog(tmp_path, body), "lsh-transcoder")
    assert r["valid"] is False and r["reason"] == "inexact" and r["error"] >= 1e-3
    bad = {c["key"]: c["error"] for c in r["cases"]}
    assert bad["corner"] >= 1e-3 and bad["interior"] <= 1e-10 and len(r["cases"]) == 2


@pytest.mark.parametrize("kind,wires", [("corner", 3), ("interior", 6)])
def test_transcoder_sign_flip_on_one_site_valid_code_is_invalid(tmp_path, kind, wires):
    """A phase flip (Z on the pattern of one valid code, by a multi-controlled Z) makes the site map differ from the target by a relative sign on
    one input: invalid; the other case stays exact."""
    flip = f"""
    if ctx.kind == '{kind}':
        p, k = ctx.codes[1][0], ctx.n_data
        zeros = [i for i in range(k) if not (p >> i) & 1]
        for i in zeros:
            b.x(i)
        b.h(k - 1)
        b.mcx(list(range(k - 1)), k - 1)
        b.h(k - 1)
        for i in zeros:
            b.x(i)
    """
    body = SEED.replace("    qc = ctx.baseline()\n", textwrap.indent(textwrap.dedent(flip), "    ").lstrip("\n").rstrip(" ") + "    qc = ctx.baseline()\n")
    r = evaluate.evaluate_program(_prog(tmp_path, body), "lsh-transcoder")
    assert r["valid"] is False and r["reason"] == "inexact" and r["error"] >= 1e-3, (r["reason"], r["message"])
    err = {c["key"]: c["error"] for c in r["cases"]}
    assert err[kind] >= 1e-3 and all(e <= 1e-10 for k, e in err.items() if k != kind)


def test_diag_at_the_wrong_mass_is_invalid():
    """The production circuit for the wrong mass against the target of the right one (the check the evaluator makes), and the evaluator's verdict
    on a program that adds one extra rotation."""
    case = tasks.get("lsh-diag").cases("trial")[0]
    theta = 0.37
    g2, m = tasks.diag_point(theta)
    from fenc.terms import build_term

    good = build_term("lsh", 2, "diag", 0, theta, g2, m).circuit
    wrong = build_term("lsh", 2, "diag", 0, theta, g2, 1.1 * m).circuit
    assert evaluate.target_error(good, 12, *case.target(theta))[0] <= 1e-10
    assert evaluate.target_error(wrong, 12, *case.target(theta))[0] >= 1e-3


def test_diag_with_an_extra_rotation_is_invalid(tmp_path):
    body = SEED.replace("    return b\n", "    b.rz(1e-3, 0)\n    return b\n")
    r = evaluate.evaluate_program(_prog(tmp_path, body), "lsh-diag")
    assert r["valid"] is False and r["reason"] == "inexact" and 1e-5 <= r["error"] <= 1e-1


def test_diag_sign_flip_on_one_code_word_of_a_sector_at_2x3_is_invalid_in_trial_mode(tmp_path):
    """Sign flip of the last code word of the lattice 2x3 (a sector-2 code word; the 24 wires), by a multi-controlled Z: invalid in mode trial,
    only the case 2x3 is wrong."""
    flip = """
    if ctx.case == '2x3':
        p, k = int(ctx.states[-1]), ctx.n_data
        zeros = [i for i in range(k) if not (p >> i) & 1]
        for i in zeros:
            b.x(i)
        b.h(k - 1)
        b.mcx(list(range(k - 1)), k - 1)
        b.h(k - 1)
        for i in zeros:
            b.x(i)
    """
    body = SEED.replace("    qc = ctx.baseline()\n", textwrap.indent(textwrap.dedent(flip), "    ").lstrip("\n").rstrip(" ") + "    qc = ctx.baseline()\n")
    r = evaluate.evaluate_program(_prog(tmp_path, body), "lsh-diag", "trial")
    assert r["valid"] is False and r["reason"] == "inexact" and r["error"] >= 1e-3, (r["reason"], r["message"])
    err = {c["key"]: c["error"] for c in r["cases"]}
    assert err["2x3"] >= 1e-3 and err["2x2"] <= 1e-10 and r["lattice"] == []


def test_embedded_terms_of_the_lsh_tasks(tmp_path):
    p = _prog(tmp_path)
    terms = evaluate.embedded_terms(p, "lsh-diag", "trial")
    assert [(t["case"], t["Lx"], t["kind"], t["index"], t["g2"], t["m"]) for t in terms] == [("2x2", 2, "diag", 0, 4.0, 0.75), ("2x3", 3, "diag", 0, 4.0, 0.75)]
    assert all(t["tc"].qubits == list(range(get_codec("lsh", t["Lx"]).n_qubits)) for t in terms)
    terms = evaluate.embedded_terms(p, "lsh-transcoder", "trial")
    assert {t["kind"] for t in terms} == {"transcoder", "hop", "plaq"} and all(t["case"] == "all" and t["theta"] == 0.37 for t in terms)

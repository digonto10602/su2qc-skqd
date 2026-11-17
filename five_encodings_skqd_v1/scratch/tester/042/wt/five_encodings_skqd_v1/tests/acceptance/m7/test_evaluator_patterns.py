"""M7 -- the evaluator of the hopping-compression loop and the data patterns of the sectors (plan prompts/004, audit 003
N1; extends test_evaluator.py, whose tests are unchanged).

What must hold, in BOTH modes of `fenc.compress.evaluate.evaluate_program` (plan 004 section 3.3):
  * the local problem a program is checked on is pattern complete: `case.local()` returns basis states that contain every
    bit pattern which the physical states of the sectors 2B = 0, 2 show on the case's wires (spinnet-hop: the patterns of
    `ctx.support`, wire i = qubit support[i]; twelve-hop: the patterns of the 7 local qubits, wires as `ctx.wires`), so a
    program that is wrong on a pattern which the LABEL cover of the lattice term does not show is `inexact` already in
    mode "trial";
  * mode "full" runs every embedded lattice term on the production pattern-complete cover `fenc.verify.pattern_cover`
    (not on the label cover) and records it: result key `lattice` = [{case, encoding, Lx, term, cover, n_columns,
    n_label_cover, error}], one entry per lattice term (twelve-hop: the links of 2x2 and 2x3; spinnet-hop: the 21 links);
    `lattice` == [] in mode "trial".
  * `fenc.compress.evaluate.embedded_terms(path, task_id, mode="full", theta=None)` returns the lattice term circuits built
    from a program -- [{case, encoding, Lx, kind, index, theta, g2, m, tc}], one per lattice term of the cases of `mode`
    (theta None = the task's first angle) -- so that the tester can repeat the lattice run with the locked helpers.
Also (note of reports/tests/021): an unknown task id is a ValueError, in `tasks.get` and in `evaluate_program`.
Programs are written by the tests into a temporary folder.  Tolerances: plan 003 T17 and plan 004 T20-T22.
"""
import textwrap

import numpy as np
import pytest

from conftest import (POINTS, TOL_EXACT, corrupt_on_pattern, data_patterns, exact_reference, fenc, local_cover, pattern_cover,
                      sector_indices, skqd_model, term_error)

G2, MASS = POINTS[0]
HEAD = '"""SUMMARY: {summary}\n"""\nFAMILY = "test"\nPARENT = None\n'
SEED_BODY = '''
def build(ctx):
    b = ctx.new_builder()
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''
# the seed preceded, on ONE spin-network case, by a sign flip of ONE pattern of the data wires (x, ccx, cz; clean ancillas)
FLIP_BODY = '''
def build(ctx):
    b = ctx.new_builder()
    if ctx.Lx == {Lx} and ctx.link == {link}:
        p, k = {pattern}, ctx.n_data
        zeros = [i for i in range(k) if not (p >> i) & 1]
        a = b.alloc(k - 2)
        ladder = [(0, 1, a[0])] + [(i, a[i - 2], a[i - 1]) for i in range(2, k - 1)]
        for i in zeros:
            b.x(i)
        for u, v, t in ladder:
            b.ccx(u, v, t)
        b.cz(a[k - 3], k - 1)
        for u, v, t in reversed(ladder):
            b.ccx(u, v, t)
        for i in zeros:
            b.x(i)
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
'''


def _program(tmp_path, name, body, summary="test program"):
    p = tmp_path / name
    p.write_text(HEAD.format(summary=summary) + textwrap.dedent(body))
    return p


def _eval(path, task, mode="trial"):
    return fenc("compress.evaluate").evaluate_program(path, task, mode)


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def test_M7_E0b_unknown_task_id_is_a_value_error(tmp_path):
    tasks = fenc("compress.tasks")
    for bad in ("no-such-task", "", "Twelve-Hop", "twelve"):
        with pytest.raises(ValueError):
            tasks.get(bad)
    with pytest.raises(ValueError):
        _eval(_program(tmp_path, "000-seed.py", SEED_BODY), "no-such-task")


def test_M7_E10_spinnet_local_problems_are_pattern_complete():
    """Trial cases (the 11 links of 2x2 and 2x3): the local basis states contain every pattern of `ctx.support` that the
    spin-network code words of the sectors 2B = 0, 2 show; the support is a list of distinct register qubits."""
    task = fenc("compress.tasks").get("spinnet-hop")
    cases = {c.key: c for c in task.cases("trial")}
    for Lx in (2, 3):
        codec = _codec("spinnet", Lx)
        for l in range(3 * Lx - 2):
            case = cases[f"2x{Lx}-hop{l}"]
            ctx = case.context(task.thetas[0])
            support = [int(q) for q in ctx.support]
            assert ctx.Lx == Lx and ctx.link == l and len(support) == len(set(support)) == case.n_data
            assert max(support) < codec.n_qubits
            states, h = case.local()
            states = set(int(s) for s in states)
            assert len(states) == np.asarray(h).shape[0]
            want = data_patterns(codec, support, sector_indices(Lx))
            assert want <= states, f"2x{Lx} hop{l}: {len(want - states)} patterns of the sectors are not local basis states"


@pytest.mark.slow
def test_M7_E10_spinnet_local_problems_are_pattern_complete_2x4():
    task = fenc("compress.tasks").get("spinnet-hop")
    cases = {c.key: c for c in task.cases("full")}
    codec = _codec("spinnet", 4)
    for l in range(10):
        case = cases[f"2x4-hop{l}"]
        ctx = case.context(task.thetas[0])
        states = set(int(s) for s in case.local()[0])
        assert data_patterns(codec, [int(q) for q in ctx.support], sector_indices(4)) <= states, f"2x4 hop{l}"


def test_M7_E10_twelve_local_problem_contains_every_local_string():
    """Every pattern which the bit strings of the physical states (2x2 and 2x3, sectors 2B = 0, 2) show on the 7 local
    qubits of a hopping link -- wires x0, x1, y0, y1, qmp, qm, qj as `ctx.wires` -- is one of the 80 local basis states
    of every case."""
    task = fenc("compress.tasks").get("twelve-hop")
    want = set()
    for Lx in (2, 3):
        codec = _codec("twelve", Lx); lay = codec.layout(); lat = skqd_model(Lx).lat
        for l in range(lat.n_links):
            x, y, _ = lat.links[l]
            qubits = lay["sites"][x]["modes"] + lay["sites"][y]["modes"] + [lay["links"][l][k] for k in ("qmp", "qm", "qj")]
            want |= data_patterns(codec, qubits, sector_indices(Lx))
    for case in task.cases("full"):
        ctx = case.context(task.thetas[0])
        assert ctx.wires == {"x0": 0, "x1": 1, "y0": 2, "y1": 3, "qmp": 4, "qm": 5, "qj": 6}
        states = set(int(s) for s in case.local()[0])
        assert len(states) == 80 and want <= states, case.key


def test_M7_E11_wrong_on_a_pattern_the_label_cover_misses_is_inexact_in_trial_mode(tmp_path):
    """The spin-network hop 2x3 link 2 jumps over a 3-valent site; its label cover shows 85 of the 156 data patterns of
    the sectors (numbers recomputed here, not assumed).  A program that equals the seed except for a sign flip of one
    pattern the label cover does NOT show is invalid in mode "trial" -- although the embedded circuit passes the locked
    lattice check on the label cover (which is why the evaluator must not rely on that cover)."""
    Lx, link = 3, 2
    codec = _codec("spinnet", Lx); task = fenc("compress.tasks").get("spinnet-hop")
    case = {c.key: c for c in task.cases("trial")}[f"2x{Lx}-hop{link}"]
    support = [int(q) for q in case.context(task.thetas[0]).support]
    label = local_cover(Lx, "hop", link)
    missed = sorted(data_patterns(codec, support, sector_indices(Lx)) - data_patterns(codec, support, label))
    assert missed, "the label cover shows every pattern: not a control"
    p = missed[len(missed) // 2]
    r = _eval(_program(tmp_path, "012-flip.py", FLIP_BODY.format(Lx=Lx, link=link, pattern=p)), "spinnet-hop")
    assert r["valid"] is False and r["reason"] == "inexact" and r["error"] >= 1e-3, r["message"]
    worst = {c["key"]: c["error"] for c in r["cases"]}
    assert worst[f"2x{Lx}-hop{link}"] >= 1e-3
    assert all(e <= TOL_EXACT for key, e in worst.items() if key != f"2x{Lx}-hop{link}")
    assert r["lattice"] == []
    # the same circuit on the lattice: blind on the label cover, caught on the pattern cover (locked helpers only)
    theta = float(exact_reference(Lx, G2, 0).dt)
    tc = fenc("terms").build_term("spinnet", Lx, "hop", link, theta, G2)
    assert [int(q) for q in tc.qubits] == support
    bad = corrupt_on_pattern(tc, p)
    assert term_error(codec, bad, Lx, "hop", link, theta, G2, MASS, label)[0] <= TOL_EXACT
    assert term_error(codec, bad, Lx, "hop", link, theta, G2, MASS, pattern_cover(codec, support, Lx, "hop", link))[0] >= 1e-3
    # a seed evaluated next to it is valid, and a sign flip of a pattern that is NOT a local basis state changes nothing
    states = set(int(s) for s in case.local()[0])
    free = next(q for q in range(1 << case.n_data) if q not in states)
    r = _eval(_program(tmp_path, "013-flip-dontcare.py", FLIP_BODY.format(Lx=Lx, link=link, pattern=free)), "spinnet-hop")
    assert r["valid"] is True and r["reason"] == "ok", r["message"]


@pytest.mark.slow
@pytest.mark.parametrize("task", ("twelve-hop", "spinnet-hop"))
def test_M7_E12_full_mode_runs_the_lattice_terms_on_the_pattern_cover(tmp_path, task):
    """Full mode on the seed: `lattice` lists every embedded lattice term once, checked on the pattern-complete cover
    (its size is that of the locked helper's cover, larger than the label cover for the links that jump over a site)."""
    r = _eval(_program(tmp_path, "000-seed.py", SEED_BODY), task, "full")
    assert r["valid"] is True and r["reason"] == "ok", r["message"]
    name, lattices = ("twelve", (2, 3)) if task == "twelve-hop" else ("spinnet", (2, 3, 4))
    rows = {(row["Lx"], row["term"]): row for row in r["lattice"]}
    assert len(rows) == len(r["lattice"]) == sum(3 * L - 2 for L in lattices)
    theta = fenc("compress.tasks").get(task).thetas[0]
    grew = 0
    for Lx in lattices:
        codec = _codec(name, Lx)
        for l in range(3 * Lx - 2):
            row = rows[(Lx, f"hop{l}")]
            qubits = fenc("terms").build_term(name, Lx, "hop", l, theta, G2).qubits
            assert row["encoding"] == name and row["cover"] == "pattern"
            assert row["n_label_cover"] == len(local_cover(Lx, "hop", l))
            assert row["n_columns"] == len(pattern_cover(codec, qubits, Lx, "hop", l)), f"2x{Lx} hop{l}"
            assert row["error"] <= TOL_EXACT
            grew += row["n_columns"] > row["n_label_cover"]
    assert grew >= 2
    assert max(row["error"] for row in r["lattice"]) <= r["error"] <= TOL_EXACT


@pytest.mark.parametrize("task", ("twelve-hop", "spinnet-hop"))
def test_M7_E13_embedded_terms_pass_the_locked_lattice_check_on_the_pattern_cover(tmp_path, task):
    """`embedded_terms` of the seed, cases of mode "trial" (twelve-hop: the x-links of 2x2 and 2x3, eta = i, with the
    Jordan-Wigner CZ layers added by the evaluator; spinnet-hop: the 11 links of 2x2 and 2x3): each circuit sits on the
    data qubits of the production term and is exact on the pattern cover, by the locked helpers.  For the spin network,
    the program of E11 (sign flip of one pattern the label cover misses): its embedded term passes the label cover and
    fails the pattern cover -- the check the tester repeats after every round (plan 004 step 7.4)."""
    ev = fenc("compress.evaluate"); theta = fenc("compress.tasks").get(task).thetas[0]
    name = "twelve" if task == "twelve-hop" else "spinnet"
    want = [(Lx, l) for Lx in (2, 3) for l, (_, _, d) in enumerate(skqd_model(Lx).lat.links) if name == "spinnet" or d == "x"]
    terms = ev.embedded_terms(_program(tmp_path, "000-seed.py", SEED_BODY), task, "trial")
    assert sorted((t["Lx"], t["index"]) for t in terms) == sorted(want)
    for t in terms:
        Lx, l, tc = t["Lx"], t["index"], t["tc"]
        codec = _codec(name, Lx)
        assert t["encoding"] == name and t["kind"] == "hop" and t["theta"] == theta
        assert sorted(int(q) for q in tc.qubits) == sorted(int(q) for q in fenc("terms").build_term(name, Lx, "hop", l, theta, G2).qubits)
        assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits <= 62
        cols = pattern_cover(codec, tc.qubits, Lx, "hop", l)
        err, _ = term_error(codec, tc, Lx, "hop", l, t["theta"], t["g2"], t["m"], cols)
        assert err <= TOL_EXACT, f"{name} 2x{Lx} hop{l}: {err:.3e}"
    if task != "spinnet-hop":
        return
    Lx, link = 3, 2
    codec = _codec("spinnet", Lx)
    tc = fenc("terms").build_term("spinnet", Lx, "hop", link, theta, G2)
    label = local_cover(Lx, "hop", link)
    missed = sorted(data_patterns(codec, tc.qubits, sector_indices(Lx)) - data_patterns(codec, tc.qubits, label))
    bad = ev.embedded_terms(_program(tmp_path, "012-flip.py", FLIP_BODY.format(Lx=Lx, link=link, pattern=missed[len(missed) // 2])),
                            task, "trial")
    t = next(t for t in bad if (t["Lx"], t["index"]) == (Lx, link))
    assert [int(q) for q in t["tc"].qubits] == [int(q) for q in tc.qubits]
    args = (Lx, "hop", link, t["theta"], t["g2"], t["m"])
    assert term_error(codec, t["tc"], *args, label)[0] <= TOL_EXACT
    assert term_error(codec, t["tc"], *args, pattern_cover(codec, tc.qubits, Lx, "hop", link))[0] >= 1e-3

"""M7 -- the circuits adopted from the hopping-compression loop (variant "m7"), plan prompts/003 section 5 (M7, step
7.6).  Whatever the evaluator of the loop said, an adopted circuit must pass the same locked lattice-level checks as
the circuits of M3 / M4.

Interface (plan 003 section 4.3):
    fenc.terms.build_term(name, Lx, kind, index, theta, g2, m=None, variant="m7") -> TermCircuit
    fenc.terms.build_step(name, Lx, theta, g2, m=None, variant="m7") -> list[TermCircuit]
        plaquette: as variant "compressed";  hopping (and, for lsh, the transcoder / diagonal): the best VALID entry of
        compress/archive/<task>/ if it has fewer CX than the circuit of variant "compressed", else that circuit.
        meta["m7"] = None, or {"task", "entry", "program", "program_sha256"} naming the archive entry used
        ("program" relative to the study folder).
Tolerances: plan 002 section 7 (T7, T8), unchanged.
"""
import hashlib
import json

import pytest

from conftest import ENCODINGS, POINTS, STUDY, TOL_EXACT, exact_reference, fenc, local_cover, skqd_model, step_error, term_error, term_list

G2, MASS = POINTS[0]
CAP = {2: None, 3: None, 4: 400}


def _dt(Lx, g2=G2, twoB=0):
    return float(exact_reference(Lx, g2, twoB).dt)


def _term_params():
    out = []
    for Lx in (2, 3, 4):
        for kind, index in term_list(Lx):
            out.append(pytest.param(Lx, kind, index, id=f"2x{Lx}-{kind}{index}", marks=[pytest.mark.slow] if Lx == 4 else []))
    return out


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,kind,index", _term_params())
def test_M7_W1_m7_term_exact_on_the_local_cover(name, Lx, kind, index):
    theta = _dt(Lx); codec = fenc("codecs").get_codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2, variant="m7")
    assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits <= 62 and max(tc.qubits) < codec.n_qubits
    err, _ = term_error(codec, tc, Lx, kind, index, theta, G2, MASS, local_cover(Lx, kind, index, cap=CAP[Lx]))
    assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index} m7: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M7_W2_m7_terms_at_a_second_angle_and_coupling(name, Lx):
    g2, m = POINTS[1]
    theta = 2.5 * _dt(Lx, g2); codec = fenc("codecs").get_codec(name, Lx)
    for kind, index in term_list(Lx):
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, g2, variant="m7")
        err, _ = term_error(codec, tc, Lx, kind, index, theta, g2, m, local_cover(Lx, kind, index))
        assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,ks,nref", [(2, (1, 4), None), (3, (1,), None), pytest.param(4, (1,), 1, marks=pytest.mark.slow)])
def test_M7_W3_m7_step_equals_the_package_coarse_state(name, Lx, ks, nref):
    from skqd.krylov import references
    M = skqd_model(Lx)
    for twoB in (0, 2):
        refs = [int(r) for r in references(M.basis, twoB)][:nref]
        err = step_error(name, Lx, twoB, refs, ks, G2, MASS, variant="m7")
        assert err <= TOL_EXACT, f"{name} 2x{Lx} B={twoB // 2}: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_M7_W4_m7_is_never_worse_and_names_its_archive_entries(name, Lx):
    """CX of the m7 step <= CX of the compressed step (a loop result is adopted only if it is cheaper); every circuit
    that comes from the loop names a VALID archive entry whose program file still has the recorded sha256."""
    theta = _dt(Lx); counts = fenc("counts")
    sc = fenc("terms").build_step(name, Lx, theta, G2, variant="compressed")
    sm = fenc("terms").build_step(name, Lx, theta, G2, variant="m7")
    assert sum(counts.logical(tc.circuit)["cx"] for tc in sm) <= sum(counts.logical(tc.circuit)["cx"] for tc in sc)
    for tc in sm:
        info = tc.meta.get("m7")
        if info is None:
            continue
        entry = json.loads((STUDY / "compress" / "archive" / info["task"] / "entries" / f"{info['entry']}.json").read_text())
        assert entry["valid"] is True and entry["reason"] == "ok" and entry["mode"] == "full"
        assert entry["program_sha256"] == info["program_sha256"]
        assert hashlib.sha256((STUDY / info["program"]).read_bytes()).hexdigest() == info["program_sha256"]

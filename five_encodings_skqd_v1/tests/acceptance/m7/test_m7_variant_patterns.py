"""M7 -- the circuits adopted from the hopping-compression loop (variant "m7") on PATTERN-COMPLETE covers, plan
prompts/004 (audit 003 N1); extends test_m7_variant.py, whose tests are unchanged.

A circuit written by the proposer is not built from the local label, so the label cover of W1 / W2 does not show every
input it can meet (for hops that jump over a site), and at 2x4 W1 keeps a seeded subset of 400 columns.  Whatever the
evaluator said, an adopted circuit must also pass, with the locked helpers only:

  W5  every hopping and plaquette term of variant "m7" on its whole pattern cover (`conftest.pattern_cover`; 2x4: all
      columns, in chunks, one global phase), both sectors, theta = dt, g^2 = 4;
  W6  every hopping term at the second parameter point and theta = 2.5 dt on its pattern cover (2x2, 2x3);
  W7  the diagonal term of variant "m7" on EVERY basis state of both sectors at 2x4 (21777 states, in chunks, one global
      phase) -- the diagonal circuit reads the whole register, so its pattern cover is the whole sector; W1 checks 400.

Interface: `fenc.terms.build_term(name, Lx, kind, index, theta, g2, m=None, variant="m7")` (plan 003 section 4.3).
Tolerance 1e-10 (T7 / T10, unchanged); plan 004 section 7 (T20).
"""
import numpy as np
import pytest

from conftest import (ENCODINGS, POINTS, TOL_EXACT, exact_reference, fenc, pattern_cover, sector_indices, term_error,
                      term_error_chunked, term_list)

G2, MASS = POINTS[0]


def _dt(Lx, g2=G2, twoB=0):
    return float(exact_reference(Lx, g2, twoB).dt)


def _one_phase(err, phis):
    """Error with ONE global phase for all chunks (each chunk is within `err` at its own phase; moving a unit vector
    from phase phi_i to phi_0 costs at most |phi_i - phi_0|)."""
    d = [abs((p - phis[0] + np.pi) % (2 * np.pi) - np.pi) for p in phis]
    return err + max(d)


def _term_params():
    out = []
    for Lx in (2, 3, 4):
        for kind, index in term_list(Lx):
            if kind != "diag":
                out.append(pytest.param(Lx, kind, index, id=f"2x{Lx}-{kind}{index}", marks=[pytest.mark.slow] if Lx == 4 else []))
    return out


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,kind,index", _term_params())
def test_M7_W5_m7_term_exact_on_every_pattern(name, Lx, kind, index):
    theta = _dt(Lx); codec = fenc("codecs").get_codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2, variant="m7")
    assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits <= 62 and max(tc.qubits) < codec.n_qubits
    cols = pattern_cover(codec, tc.qubits, Lx, kind, index)
    err = _one_phase(*term_error_chunked(codec, tc, Lx, kind, index, theta, G2, MASS, cols))
    assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index} m7: {err:.3e} on {len(cols)} columns"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M7_W6_m7_hops_on_every_pattern_at_a_second_angle_and_coupling(name, Lx):
    g2, m = POINTS[1]
    theta = 2.5 * _dt(Lx, g2); codec = fenc("codecs").get_codec(name, Lx)
    for kind, index in term_list(Lx):
        if kind != "hop":
            continue
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, g2, variant="m7")
        err, _ = term_error(codec, tc, Lx, kind, index, theta, g2, m, pattern_cover(codec, tc.qubits, Lx, kind, index))
        assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e}"


@pytest.mark.slow
@pytest.mark.parametrize("name", ENCODINGS)
def test_M7_W7_m7_diagonal_term_on_every_basis_state_at_2x4(name):
    Lx = 4; theta = _dt(Lx); codec = fenc("codecs").get_codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, "diag", 0, theta, G2, variant="m7")
    cols = sorted(sector_indices(Lx))
    err = _one_phase(*term_error_chunked(codec, tc, Lx, "diag", 0, theta, G2, MASS, cols))
    assert err <= TOL_EXACT, f"{name} 2x4 diag m7: {err:.3e} on {len(cols)} columns"

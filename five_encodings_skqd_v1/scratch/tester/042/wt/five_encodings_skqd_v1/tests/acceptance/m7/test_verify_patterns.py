"""M7 step 7.0 (plan prompts/004, audit 003 N1) -- the production pattern-complete cover.

Interface under test (plan 004 section 4):
    fenc.verify.pattern_cover(codec, tc, Lx, kind, index, twoBs=(0, 2), limit=None) -> list[int]
        ascending basis indices of the sectors `twoBs`:
          kind "diag"                 every basis state of the sectors;
          unit codecs, "hop"/"plaq"   fenc.verify.local_cover(Lx, kind, index, twoBs) plus, for every bit pattern of
                                      tc.qubits that the code words of the sectors show and the states taken so far do
                                      not, the first basis state that shows it (sectors in the order of twoBs, ascending
                                      index inside a sector);
          twelve, "hop"               the first basis state of every (sector, local labels of the two end vertices,
                                      occupation n_z of every site strictly between them);
          twelve, "plaq"              fenc.verify.local_cover(Lx, kind, index, twoBs);
        `limit` (dry runs only): the first `limit` of them;  ValueError for an unknown kind.
    fenc.verify.data_patterns(codec, qubits, indices) -> set[int]
        the bit patterns the encoded basis states `indices` show on `qubits` (bit i = qubit qubits[i]; twelve: of every
        bit string of every state).
The references are the independent helpers of conftest.py (`pattern_cover`, `data_patterns`, `between_occupation_key`,
`corrupt_on_pattern`).  The production function need not return the same states as the helper; it must have the same
properties (V1) and the same power (V3).  Tolerances: plan 004 section 7 (T20-T22).
"""
import numpy as np
import pytest

from conftest import (ENCODINGS, POINTS, TOL_EXACT, between_occupation_key, corrupt_on_pattern, data_patterns, exact_reference, fenc,
                      local_cover, pattern_cover, sector_indices, skqd_model, term_error, term_list)

G2, MASS = POINTS[0]
CONTROL_MIN = 1e-3
LATTICES = [2, 3, pytest.param(4, marks=pytest.mark.slow)]
CONTROLS = [("spinnet", 3, 2), ("lsh", 2, 0), ("lsh", 3, 3), ("twelve", 2, 2), ("twelve", 3, 5),
            pytest.param("spinnet", 4, 3, marks=pytest.mark.slow), pytest.param("lsh", 4, 5, marks=pytest.mark.slow),
            pytest.param("twelve", 4, 3, marks=pytest.mark.slow)]


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def _dt(Lx, g2=G2, twoB=0):
    return float(exact_reference(Lx, g2, twoB).dt)


def _spread(items, n=9):
    items = list(items)
    step = max(1, (len(items) - 1) // (n - 1)) if len(items) > 1 else 1
    return sorted(set(items[::step]) | {items[-1]})


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", LATTICES)
def test_M7_V1_production_pattern_cover_is_pattern_complete(name, Lx):
    """Every hopping and plaquette term of the lattice: the production cover is an ascending list of basis indices of
    the two sectors, contains the production label cover (so every column verified before plan 004 is still verified),
    shows every data pattern of the sectors, and has no state beyond those the rule asks for."""
    verify = fenc("verify"); codec = _codec(name, Lx); theta = _dt(Lx)
    M = skqd_model(Lx)
    everything = sector_indices(Lx)
    sector_of = {int(k): t for t in (0, 2) for k in M.basis.sector(t)}
    for kind, index in term_list(Lx):
        tag = f"{name} 2x{Lx} {kind}{index}"
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
        prod = verify.pattern_cover(codec, tc, Lx, kind, index)
        assert isinstance(prod, list) and all(isinstance(k, int) for k in prod), tag
        assert prod == sorted(set(prod)) and set(prod) <= set(everything), tag
        if kind == "diag":
            assert prod == sorted(everything), tag
            continue
        label = verify.local_cover(Lx, kind, index, (0, 2))
        assert set(label) == set(local_cover(Lx, kind, index)), tag          # production twin of the locked label cover
        assert set(label) <= set(prod), tag
        want = data_patterns(codec, tc.qubits, everything)
        assert data_patterns(codec, tc.qubits, prod) == want, f"{tag}: a data pattern of the sectors is not shown"
        assert verify.data_patterns(codec, tc.qubits, prod) == want, tag
        assert verify.data_patterns(codec, tc.qubits, label) == data_patterns(codec, tc.qubits, label), tag
        if codec.unit:
            assert len(prod) == len(label) + len(want - data_patterns(codec, tc.qubits, label)), tag
        elif kind == "hop":
            keys = lambda idx: {(sector_of[k],) + between_occupation_key(Lx, index, k) for k in idx}
            assert keys(prod) == keys(everything), f"{tag}: an occupation of a site between the ends is not shown"
            assert len(prod) == len(keys(everything)), tag
        else:
            assert prod == sorted(label), tag
        assert len(prod) == len(pattern_cover(codec, tc.qubits, Lx, kind, index)), tag


def test_M7_V2_arguments():
    """`limit` keeps the first states; `twoBs` restricts the sectors (and the cover is then complete for those);
    an unknown kind is a ValueError."""
    verify = fenc("verify"); Lx = 3; name = "lsh"; codec = _codec(name, Lx); theta = _dt(Lx)
    tc = fenc("terms").build_term(name, Lx, "hop", 2, theta, G2)
    full = verify.pattern_cover(codec, tc, Lx, "hop", 2)
    assert verify.pattern_cover(codec, tc, Lx, "hop", 2, limit=4) == full[:4]
    assert verify.pattern_cover(codec, tc, Lx, "hop", 2, (0, 2)) == full
    only0 = verify.pattern_cover(codec, tc, Lx, "hop", 2, twoBs=(0,))
    sector0 = sector_indices(Lx, (0,))
    assert set(only0) <= set(sector0)
    assert data_patterns(codec, tc.qubits, only0) == data_patterns(codec, tc.qubits, sector0)
    with pytest.raises(ValueError):
        verify.pattern_cover(codec, tc, Lx, "nope", 0)


@pytest.mark.parametrize("name,Lx,index", CONTROLS)
def test_M7_V3_production_verification_sees_a_sign_error_on_an_unreached_pattern(name, Lx, index):
    """The production pair (pattern_cover, term_error) on the hopping circuit preceded by a sign flip of ONE data pattern
    that the label cover does not show: the label cover passes it (the gap of audit 003 N1), the pattern cover fails
    it, with the same error as the locked helper on the same columns; the unmodified circuit passes."""
    verify = fenc("verify"); theta = _dt(Lx); codec = _codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, "hop", index, theta, G2)
    label = verify.local_cover(Lx, "hop", index, (0, 2))
    prod = verify.pattern_cover(codec, tc, Lx, "hop", index)
    args = (Lx, "hop", index, theta, G2, MASS)
    assert verify.term_error(codec, tc, *args, prod) <= TOL_EXACT
    missed = sorted(data_patterns(codec, tc.qubits, prod) - data_patterns(codec, tc.qubits, label))
    assert missed, f"{name} 2x{Lx} hop{index}: not a control"
    for p in _spread(missed, 9 if Lx <= 3 else 3):
        bad = corrupt_on_pattern(tc, p)
        assert verify.term_error(codec, bad, *args, label) <= TOL_EXACT, f"pattern {p:#x}"
        e_prod = verify.term_error(codec, bad, *args, prod)
        e_help, _ = term_error(codec, bad, *args, prod)
        assert e_prod >= CONTROL_MIN, f"pattern {p:#x}: not detected ({e_prod:.3e})"
        assert abs(e_prod - e_help) <= 1e-9, f"pattern {p:#x}: production {e_prod!r}, helper {e_help!r}"

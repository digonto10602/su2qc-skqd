"""M3, added by plan prompts/004 (audit 003 N1) -- the general term circuits on PATTERN-COMPLETE covers.

Why.  The tests of test_circuits.py check a term circuit on a LABEL cover (`conftest.local_cover`): one basis state per
distinct local label of the term.  The operator depends on that label only, but the circuit reads every qubit of
`tc.qubits`, and for a hopping term that jumps over a site some of them are not fixed by the label: the individual bits
of the site in between (only their parity enters the operator) and, for `lsh`, the transcoded wires of the sites
x..y.  A circuit can therefore be exact on the label cover and wrong on a data pattern that the cover does not show.
`conftest.pattern_cover` adds one basis state for every such pattern (unit codecs) or for every occupation of the sites
in between (`twelve`); this file locks

  P1  the encoded term is local on `tc.qubits` (unit codecs): bits outside are untouched, matrix elements depend on the
      two patterns only, the set of code words is closed under the term -- the three facts that turn "exact on every
      data pattern" into "exact on the sector";
  P2  the pattern cover contains the label cover and shows every data pattern of the sectors 2B = 0, 2; for plaquettes
      and for hops between neighbouring sites the label cover already does, for the other hops (from 2x3 on) it does not;
  P3  every general hopping and plaquette circuit is exact on its pattern cover (2x4: uncapped, in chunks, one phase);
  P4  the same at the second parameter point and another angle (2x2, 2x3);
  P5  negative control: `tc` preceded by a sign flip of ONE data pattern that the label cover does not show passes on
      the label cover and fails on the pattern cover; a sign flip of a pattern the label cover shows fails there;
  P6  direct confirmation where it is cheap: the hops that jump over a site, on ALL basis states of both sectors (2x2, 2x3);
  P7  2x4: a seeded sample of 300 basis states outside the pattern cover, interior x-links.

Interface under test: `fenc.terms.build_term(name, Lx, kind, index, theta, g2)` (variant "general"), `fenc.codecs.get_codec`;
simulation and references by the locked helpers of conftest.py only.  All tests are green on the code of
`fenc-milestone-6`; they need no new production code.  Tolerances: plan 004 section 7 (T20-T22), 1e-10 as T7.
"""
import numpy as np
import pytest

from conftest import (ENCODINGS, POINTS, SEED, TOL_EXACT, corrupt_on_pattern, data_patterns, exact_reference, fenc, local_cover,
                      pattern_cover, sector_indices, skqd_model, term_error, term_error_chunked, term_list, term_locality)

G2, MASS = POINTS[0]
UNIT = ("spinnet", "lsh")
CONTROL_MIN = 1e-3
LATTICES = [2, 3, pytest.param(4, marks=pytest.mark.slow)]
# hopping links that jump over a site and whose label cover misses data patterns (computed in P2, not assumed there)
CONTROLS = [("spinnet", 3, 2), ("lsh", 2, 0), ("lsh", 3, 3), ("twelve", 2, 2), ("twelve", 3, 5),
            pytest.param("spinnet", 4, 3, marks=pytest.mark.slow), pytest.param("lsh", 4, 5, marks=pytest.mark.slow),
            pytest.param("twelve", 4, 3, marks=pytest.mark.slow)]


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def _dt(Lx, g2=G2, twoB=0):
    return float(exact_reference(Lx, g2, twoB).dt)


def _jumps(Lx, kind, index):
    """True for a hopping term with at least one site strictly between its ends."""
    if kind != "hop":
        return False
    x, y, _ = skqd_model(Lx).lat.links[index]
    return y - x > 1


def _one_phase(err, phis):
    """Error with ONE global phase for all chunks: each chunk is within `err` of the reference at its own phase, and
    moving a unit vector from phase phi_i to phi_0 costs at most |phi_i - phi_0|."""
    d = [abs((p - phis[0] + np.pi) % (2 * np.pi) - np.pi) for p in phis]
    return err + max(d)


def _term_params(kinds=("hop", "plaq")):
    out = []
    for Lx in (2, 3, 4):
        for kind, index in term_list(Lx):
            if kind in kinds:
                out.append(pytest.param(Lx, kind, index, id=f"2x{Lx}-{kind}{index}", marks=[pytest.mark.slow] if Lx == 4 else []))
    return out


def _spread(items, n=9):
    """At most about n items, evenly spaced, first and last included (deterministic)."""
    items = list(items)
    step = max(1, (len(items) - 1) // (n - 1)) if len(items) > 1 else 1
    return sorted(set(items[::step]) | {items[-1]})


@pytest.mark.parametrize("name", UNIT)
@pytest.mark.parametrize("Lx", LATTICES)
def test_M3_P1_encoded_terms_are_local_on_the_circuit_wires(name, Lx):
    """Unit codecs, every hopping and plaquette term: the encoded operator never changes a bit outside tc.qubits, its
    matrix elements are a function of the two data patterns, and the code words are closed under it."""
    codec = _codec(name, Lx); theta = _dt(Lx)
    for kind, index in term_list(Lx):
        if kind == "diag":
            continue
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
        info = term_locality(codec, tc.qubits, Lx, kind, index)
        assert info["patterns"] == len(data_patterns(codec, tc.qubits, sector_indices(Lx))), f"{name} 2x{Lx} {kind}{index}"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", LATTICES)
def test_M3_P2_pattern_cover_shows_every_data_pattern_of_the_sectors(name, Lx):
    codec = _codec(name, Lx); theta = _dt(Lx)
    everything = sector_indices(Lx)
    gaps = 0
    for kind, index in term_list(Lx):
        if kind == "diag":
            assert sorted(pattern_cover(codec, range(codec.n_qubits), Lx, kind, index)) == sorted(everything)   # all states
            continue
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
        label = local_cover(Lx, kind, index)
        cover = pattern_cover(codec, tc.qubits, Lx, kind, index)
        want = data_patterns(codec, tc.qubits, everything)
        shown = data_patterns(codec, tc.qubits, label)
        tag = f"{name} 2x{Lx} {kind}{index}"
        assert cover == sorted(set(cover)) and set(label) <= set(cover) <= set(everything), tag
        assert data_patterns(codec, tc.qubits, cover) == want, tag
        if _jumps(Lx, kind, index):
            gaps += shown != want
            if codec.unit:                      # one added state per missing pattern, nothing else
                assert len(cover) == len(label) + len(want - shown), tag
        else:                                   # the label fixes every data qubit: nothing to add
            assert shown == want and cover == label, tag
    if Lx >= 3:
        assert gaps >= 1, f"{name} 2x{Lx}: no label cover misses a pattern -- the premise of plan 004 does not hold"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,kind,index", _term_params())
def test_M3_P3_general_term_exact_on_every_pattern(name, Lx, kind, index):
    """theta = dt(B = 0), g^2 = 4, m = 0.75; the whole pattern cover (no cap); one global phase; ancillas clean."""
    theta = _dt(Lx); codec = _codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
    cols = pattern_cover(codec, tc.qubits, Lx, kind, index)
    err = _one_phase(*term_error_chunked(codec, tc, Lx, kind, index, theta, G2, MASS, cols))
    assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e} on {len(cols)} columns"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M3_P4_every_pattern_at_a_second_angle_and_coupling(name, Lx):
    """g^2 = 2, m = 0.375, theta = 2.5 dt: every hopping term on its pattern cover."""
    g2, m = POINTS[1]
    theta = 2.5 * _dt(Lx, g2); codec = _codec(name, Lx)
    for kind, index in term_list(Lx):
        if kind != "hop":
            continue
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, g2)
        err, _ = term_error(codec, tc, Lx, kind, index, theta, g2, m, pattern_cover(codec, tc.qubits, Lx, kind, index))
        assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e}"


@pytest.mark.parametrize("name,Lx,index", CONTROLS)
def test_M3_P5_sign_error_on_a_pattern_the_label_cover_misses(name, Lx, index):
    """The gap of audit 003 N1, made concrete.  `corrupt_on_pattern(tc, p)` is the production hopping circuit preceded by
    a sign flip of the single data pattern p.  (a) p shown by the label cover: the label cover reports it.  (b) p not
    shown by the label cover (about 9 such patterns at 2x2 and 2x3, 3 at 2x4; evenly spaced, first and last included):
    the label cover reports NOTHING (error <= 1e-10) and the pattern cover reports it (>= 1e-3)."""
    theta = _dt(Lx); codec = _codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, "hop", index, theta, G2)
    label = local_cover(Lx, "hop", index)
    cover = pattern_cover(codec, tc.qubits, Lx, "hop", index)
    shown = sorted(data_patterns(codec, tc.qubits, label))
    missed = sorted(data_patterns(codec, tc.qubits, cover) - set(shown))
    assert missed, f"{name} 2x{Lx} hop{index}: the label cover shows every pattern -- not a control"
    args = (Lx, "hop", index, theta, G2, MASS)
    err, _ = term_error(codec, corrupt_on_pattern(tc, shown[len(shown) // 2]), *args, label)
    assert err >= CONTROL_MIN, f"a sign flip on a shown pattern is not detected: {err:.3e}"
    for p in _spread(missed, 9 if Lx <= 3 else 3):
        bad = corrupt_on_pattern(tc, p)
        e_label, _ = term_error(codec, bad, *args, label)
        e_pattern, _ = term_error(codec, bad, *args, cover)
        assert e_label <= TOL_EXACT, f"pattern {p:#x}: label cover {e_label:.3e}"
        assert e_pattern >= CONTROL_MIN, f"pattern {p:#x}: the pattern cover does not detect the sign flip ({e_pattern:.3e})"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M3_P6_hops_over_a_site_on_all_basis_states(name, Lx):
    """Direct confirmation at the sizes where it is cheap: every hopping term that jumps over a site, on ALL basis states
    of the sectors 2B = 0, 2 (58 at 2x2, 1103 at 2x3)."""
    theta = _dt(Lx); codec = _codec(name, Lx)
    everything = sorted(sector_indices(Lx))
    for kind, index in term_list(Lx):
        if not _jumps(Lx, kind, index):
            continue
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
        err, _ = term_error(codec, tc, Lx, kind, index, theta, G2, MASS, everything)
        assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e}"


@pytest.mark.slow
@pytest.mark.parametrize("name", ENCODINGS)
def test_M3_P7_seeded_sample_outside_the_pattern_cover_at_2x4(name):
    """2x4, the two interior x-links (both ends 3-valent): 300 basis states that are NOT in the pattern cover, drawn with
    the fixed seed -- they must be exact as well (they show no new pattern)."""
    Lx = 4; theta = _dt(Lx); codec = _codec(name, Lx)
    everything = sector_indices(Lx)
    rng = np.random.default_rng(SEED)
    for index in (3, 5):
        tc = fenc("terms").build_term(name, Lx, "hop", index, theta, G2)
        cover = set(pattern_cover(codec, tc.qubits, Lx, "hop", index))
        outside = np.array(sorted(set(everything) - cover), dtype=np.int64)
        sample = sorted(int(k) for k in rng.choice(outside, 300, replace=False))
        assert data_patterns(codec, tc.qubits, sample) <= data_patterns(codec, tc.qubits, sorted(cover))
        err, _ = term_error(codec, tc, Lx, "hop", index, theta, G2, MASS, sample)
        assert err <= TOL_EXACT, f"{name} 2x4 hop{index}: {err:.3e}"

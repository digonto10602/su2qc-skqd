"""Step 1.2: fenc.ks is a thin wrapper of skqd.exact / skqd.krylov (no stored numbers)."""
import numpy as np
import pytest
import scipy.sparse as sp

import fenc.ks as ks
from fenc.params import POINTS


def test_model_is_cached():
    assert ks.model(2) is ks.model(2)


def test_reference_keys_and_default_mass():
    r = ks.reference(2, 4.0, 0)
    assert set(r) == {"dim", "energies", "E0", "emax", "W", "dt"}
    assert r["dim"] == 38 and len(r["energies"]) == 6
    assert r["E0"] == r["energies"][0] and abs(r["W"] - (r["emax"] - r["E0"])) < 1e-14
    assert abs(r["dt"] - np.pi / r["W"]) < 1e-14
    assert ks.reference(2, 4.0, 0, m=POINTS[4.0]) == r
    assert ks.reference(2, 4.0, 0, m=0.5)["E0"] != r["E0"]


def test_unknown_point_needs_explicit_mass():
    with pytest.raises(KeyError):
        ks.reference(2, 3.0, 0)
    assert ks.reference(2, 3.0, 0, m=0.5)["dim"] == 38


def test_group_names_and_groups():
    names = ks.group_names(2)
    assert names == ["diag", "hop0", "hop1", "hop2", "hop3", "plaq0"]
    g = ks.groups(2, 2.0)
    assert len(g) == len(names) and all(sp.issparse(x) for x in g)


def test_step_zero_angle_and_norm():
    M = ks.model(2)
    idx = M.basis.sector(0)
    psi = np.zeros(M.basis.dim, dtype=complex); psi[idx[3]] = 1.0
    assert np.allclose(ks.step(2, 4.0, psi, 0.0), psi, atol=1e-14)
    out = ks.step(2, 4.0, psi, 0.7)
    assert abs(np.linalg.norm(out) - 1) < 1e-12


def test_coarse_states_shapes_and_kmax():
    refs, st = ks.coarse_states(2, 4.0, 2, kmax=2)
    assert len(refs) == 2 and set(st) == {(r, k) for r in refs for k in (1, 2)}
    dt = ks.reference(2, 4.0, 2)["dt"]
    M = ks.model(2)
    e = np.zeros(M.basis.dim, dtype=complex); e[refs[0]] = 1
    assert np.allclose(st[(refs[0], 2)], ks.step(2, 4.0, e, 2 * dt), atol=1e-14)

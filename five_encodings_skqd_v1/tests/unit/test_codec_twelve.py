"""Step 2.3: twelve codec layout and encode (decoder is step 2.4)."""
import numpy as np
import pytest

import fenc.ks as ks
from fenc.codecs import get_codec


def test_attributes_and_layout():
    for Lx, nq in ((2, 20), (3, 33), (4, 46)):
        c = get_codec("twelve", Lx)
        assert (c.name, c.Lx, c.n_qubits, c.unit) == ("twelve", Lx, nq, False)
        assert c.reasons == ("code", "sector", "gauss")
        assert c.basis is ks.model(Lx).basis
    c = get_codec("twelve", 2)
    lay = c.layout()
    assert lay["links"][3] == {"qmp": 9, "qm": 10, "qj": 11}
    assert lay["sites"][2] == {"modes": [12 + 4, 12 + 5]}
    qs = [q for l in lay["links"].values() for q in l.values()] + [q for s in lay["sites"].values() for q in s["modes"]]
    assert sorted(qs) == list(range(20))


def test_decoder_still_a_stub():
    c = get_codec("twelve", 2)
    with pytest.raises(NotImplementedError):
        c.decode(0)
    with pytest.raises(NotImplementedError):
        c.accepts(np.array([0]))
    with pytest.raises(NotImplementedError):
        c.support_count(0)


def test_encode_normalised_distinct_sorted_and_orthonormal_2x2():
    c = get_codec("twelve", 2)
    M = ks.model(2)
    mats = []
    for k in range(M.basis.dim):
        keys, amps = c.encode(k)
        assert keys.dtype == np.int64 and amps.dtype == np.complex128
        assert np.all(np.diff(keys) > 0)                       # sorted, distinct
        assert abs(np.sum(np.abs(amps) ** 2) - 1) < 1e-12
        mats.append((keys, amps))
    allk = np.unique(np.concatenate([k for k, _ in mats]))
    V = np.zeros((len(allk), len(mats)), dtype=complex)
    for j, (k, a) in enumerate(mats):
        V[np.searchsorted(allk, k), j] = a
    assert np.abs(V.conj().T @ V - np.eye(len(mats))).max() < 1e-12


def test_flux_bits_and_mode_occupation_2x2():
    """qj bit = flux; per-site mode occupation = n on every component; link end bits only where j = 1/2."""
    c = get_codec("twelve", 2)
    M = ks.model(2)
    for k in range(0, M.basis.dim, 3):
        j2, n, _ = M.basis.labels[k]
        keys, _ = c.encode(k)
        for l in range(M.lat.n_links):
            assert np.all(((keys >> (3 * l + 2)) & 1) == j2[l])
            if j2[l] == 0:
                assert np.all(((keys >> (3 * l)) & 3) == 0)
        for s in range(M.lat.n_sites):
            occ = ((keys >> (12 + 2 * s)) & 1) + ((keys >> (12 + 2 * s + 1)) & 1)
            assert np.all(occ == n[s])


def test_encode_is_deterministic_and_cache_does_not_alias():
    c = get_codec("twelve", 2)
    a1 = c.encode(5)
    k, a = c.encode(5)
    a[:] = 0                                                   # caller mutates its copy
    a2 = c.encode(5)
    assert np.array_equal(a1[0], a2[0]) and np.array_equal(a1[1], a2[1])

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


# ---------------------------------------------------------------- step 2.4: decoder
from fenc.codecs import Reject  # noqa: E402

REASONS = ("code", "sector", "gauss")


def _sample_keys(c, n, seed):
    rng = np.random.default_rng(seed)
    M = ks.model(c.Lx)
    ks_ = rng.choice(M.basis.dim, min(n, M.basis.dim), replace=False)
    good = np.concatenate([c.encode(int(k))[0] for k in ks_])
    flips = good[rng.integers(0, len(good), 3000)] ^ (np.int64(1) << rng.integers(0, c.n_qubits, 3000))
    rand = rng.integers(0, 1 << c.n_qubits, 3000, dtype=np.int64)
    # random strings with valid link codes: draw each link as 000 or 1xx
    return np.unique(np.concatenate([good, flips, rand]))


@pytest.mark.parametrize("Lx", (2, 3))
@pytest.mark.parametrize("target", (None, 0, 2))
def test_classify_equals_decode(Lx, target):
    c = get_codec("twelve", Lx)
    keys = _sample_keys(c, 40, 20261116)
    cls = c.classify(keys, target)
    assert set(np.unique(cls)) <= {0, 1, 2, 3}
    for key, r in zip(keys.tolist(), cls):
        try:
            d = c.decode(key, target)
            assert r == 0 and len(d.indices) >= 1
        except Reject as e:
            assert REASONS[r - 1] == str(e)
    assert np.array_equal(c.accepts(keys, target), cls == 0)


def test_all_three_reasons_occur_and_decode_range():
    c = get_codec("twelve", 2)
    cls = c.classify(_sample_keys(c, 38, 1), 0)
    assert {1, 2, 3} <= set(np.unique(cls))
    with pytest.raises(ValueError):
        c.decode(1 << c.n_qubits)
    with pytest.raises(ValueError):
        c.decode(-1)


@pytest.mark.parametrize("Lx", (2, 3))
def test_decode_of_an_encoded_string_contains_the_state_with_its_amplitude(Lx):
    c = get_codec("twelve", Lx)
    M = ks.model(Lx)
    for k in range(0, M.basis.dim, max(1, M.basis.dim // 40)):
        keys, amps = c.encode(k)
        for key, a in list(zip(keys.tolist(), amps))[:50]:
            d = c.decode(key, int(M.basis.twoB[k]))
            assert list(d.indices) == sorted(d.indices) and k in d.indices
            assert abs(d.overlaps[d.indices.index(k)] - a.real) < 1e-12


def test_support_count_equals_enumeration_and_accepts_over_the_whole_2x2_register():
    c = get_codec("twelve", 2)
    M = ks.model(2)
    allk = np.arange(1 << 20, dtype=np.int64)
    for twoB in (0, 2):
        strings = np.unique(np.concatenate([c.encode(int(k))[0] for k in M.basis.sector(twoB)]))
        assert c.support_count(twoB) == len(strings)
        acc = c.accepts(allk, twoB)
        assert int(acc.sum()) == len(strings) and np.array_equal(allk[acc], strings)
    # the target-free acceptance is the union over sectors
    assert int(c.accepts(allk).sum()) >= c.support_count(0) + c.support_count(2)


def test_support_counts_equal_the_measured_research_values():
    """R001 section a.4 (prototype, exhaustive), a regression check of the counts, not a source of numbers."""
    want = {2: (358, 180), 3: (30460, 18351), 4: (2704486, 1795632)}
    for Lx, (b0, b1) in want.items():
        c = get_codec("twelve", Lx)
        assert (c.support_count(0), c.support_count(2)) == (b0, b1)


def test_accepts_on_the_46_qubit_register_and_chunking():
    from fenc.codecs import twelve as mod
    c = get_codec("twelve", 4)
    rng = np.random.default_rng(3)
    ks_ = rng.choice(ks.model(4).basis.sector(0), 5, replace=False)
    good = np.unique(np.concatenate([c.encode(int(k))[0] for k in ks_]))
    assert good.max() < (1 << 46) and c.accepts(good, 0).all()
    flips = (good[:, None] ^ (np.int64(1) << np.arange(46, dtype=np.int64))[None, :]).ravel()
    assert not c.accepts(flips, 0).any()
    ref = c.classify(flips[:5000], 0)
    old = mod.CHUNK
    try:
        mod.CHUNK = 777
        assert np.array_equal(c.classify(flips[:5000], 0), ref)
    finally:
        mod.CHUNK = old

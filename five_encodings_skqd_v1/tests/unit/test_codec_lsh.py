"""Step 2.2: the lsh codec; vectorised classification == scalar decode, rules alone accept exactly the codewords."""
import numpy as np
import pytest

import fenc.ks as ks
from fenc.codecs import Reject, get_codec
from fenc.codecs.lsh import REASONS


def test_attributes_and_layout():
    c = get_codec("lsh", 2)
    assert (c.name, c.Lx, c.unit) == ("lsh", 2, True)
    assert [get_codec("lsh", L).n_qubits for L in (2, 3, 4)] == [12, 24, 36]
    assert c.reasons == REASONS == ("site", "agl_virtual", "agl_link", "sector", "unknown")
    assert c.basis is ks.model(2).basis
    lay = c.layout()["sites"]
    assert all(v["kind"] == "corner" for v in lay.values())
    assert get_codec("lsh", 3).layout()["sites"][2]["kind"] == "interior"


@pytest.mark.parametrize("target", (None, 0, 2, -2))
def test_classify_equals_decode_all_strings_2x2(target):
    c = get_codec("lsh", 2)
    keys = np.arange(1 << c.n_qubits, dtype=np.int64)
    cls = c.classify(keys, target)
    for key in keys:
        try:
            c.decode(int(key), target)
            assert cls[key] == 0
        except Reject as e:
            assert REASONS[cls[key] - 1] == str(e)
    assert np.array_equal(c.accepts(keys, target), cls == 0)


def test_rules_alone_accept_exactly_the_codewords_2x2():
    c = get_codec("lsh", 2)
    keys = np.arange(1 << c.n_qubits, dtype=np.int64)
    acc = keys[c.rules_accept(keys)]
    assert np.array_equal(acc, np.sort(c._codes))
    for t in (0, 2):
        want = np.sort(c._codes[c.basis.sector(t)])
        assert np.array_equal(keys[c.rules_accept(keys, t)], want)
        assert c.support_count(t) == len(want)


def test_classify_equals_decode_sample_2x3_and_chunking():
    from fenc.codecs import lsh as mod
    c = get_codec("lsh", 3)
    rng = np.random.default_rng(20261116)
    keys = np.concatenate([rng.integers(0, 1 << c.n_qubits, 3000), c._codes[:300], c._codes[:300] ^ (1 << 5)])
    old = mod.CHUNK
    try:
        mod.CHUNK = 1000
        cls = c.classify(keys, 0)
    finally:
        mod.CHUNK = old
    assert np.array_equal(cls, c.classify(keys, 0))
    for key, r in zip(keys.tolist(), cls):
        try:
            c.decode(key, 0)
            assert r == 0
        except Reject as e:
            assert REASONS[r - 1] == str(e)


@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_round_trip_and_range(Lx):
    c = get_codec("lsh", Lx)
    for k in range(0, c.basis.dim, max(1, c.basis.dim // 500)):
        key = int(c.encode(k)[0][0])
        assert c.decode(key).indices == (k,)
        assert c.accepts(np.array([key]))[0]
    with pytest.raises(ValueError):
        c.decode(1 << c.n_qubits)

"""Step 2.1: the spinnet codec is the package's DedupCodec; accepts == decode on every string (2x2, 2x3)."""
import numpy as np
import pytest

from fenc.codecs import Reject, get_codec
from fenc.codecs.base import Decoded
import fenc.ks as ks


def test_attributes():
    c = get_codec("spinnet", 2)
    assert (c.name, c.Lx, c.n_qubits, c.unit) == ("spinnet", 2, 8, True)
    assert c.reasons == ("flag", "sector", "unknown")
    assert c.basis is ks.model(2).basis
    assert c.layout() == {"links": {l: l for l in range(4)}, "sites": {s: 4 + s for s in range(4)}}
    assert get_codec("spinnet", 2) is c


@pytest.mark.parametrize("Lx", (2, 3))
@pytest.mark.parametrize("target", (None, 0, 2))
def test_accepts_equals_decode_on_all_strings(Lx, target):
    c = get_codec("spinnet", Lx)
    keys = np.arange(1 << c.n_qubits, dtype=np.int64)
    acc = c.accepts(keys, target)
    reasons = {}
    for key in keys:
        try:
            d = c.decode(int(key), target)
            assert acc[key] and isinstance(d, Decoded) and d.overlaps == (1.0,)
        except Reject as e:
            assert not acc[key]
            reasons[str(e)] = reasons.get(str(e), 0) + 1
    assert set(reasons) <= set(c.reasons)
    n_acc = int(acc.sum())
    if target is None:
        assert n_acc == c.basis.dim
    else:
        assert n_acc == c.support_count(target) == len(c.basis.sector(target))
    assert n_acc + sum(reasons.values()) == len(keys)


def test_accepts_chunking_and_dtype():
    from fenc.codecs import spinnet as mod
    c = get_codec("spinnet", 2)
    old = mod.CHUNK
    try:
        mod.CHUNK = 7
        keys = np.arange(256)
        assert np.array_equal(c.accepts(keys, 0), np.array([c.accepts([k], 0)[0] for k in keys]))
    finally:
        mod.CHUNK = old


def test_each_reason_occurs_and_decode_range():
    c = get_codec("spinnet", 2)
    seen = set()
    for key in range(1 << c.n_qubits):
        try:
            c.decode(key, 0)
        except Reject as e:
            seen.add(str(e))
    assert "sector" in seen and "flag" in seen and seen <= set(c.reasons)
    with pytest.raises(ValueError):
        c.decode(1 << c.n_qubits)
    with pytest.raises(ValueError):
        c.decode(-1)


def test_support_count_of_empty_sector():
    c = get_codec("spinnet", 2)
    assert c.support_count(100) == 0
    assert not c.accepts(np.array([0, 1]), 100).any()

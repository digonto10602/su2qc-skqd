"""Step 2.5: decoder_stats.single_flip -- definition, consistency across codecs, determinism."""
import numpy as np
import pytest

import fenc.ks as ks
from fenc.codecs import get_codec
from fenc.decoder_stats import single_flip

KEYS = {"n_qubits", "dim", "n_strings", "flips", "detected", "detected_by", "detected_fraction", "random_acceptance",
        "sample", "seed"}


@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
def test_keys_and_internal_consistency_2x2(name):
    c = get_codec(name, 2)
    for twoB in (0, 2):
        s = single_flip(name, 2, twoB)
        assert KEYS <= set(s) and s["sample"] is None
        assert set(s["detected_by"]) == set(c.reasons)
        assert s["detected"] == sum(s["detected_by"].values()) <= s["flips"]
        assert s["flips"] == s["n_strings"] * c.n_qubits == s["strings_tested"] * c.n_qubits
        assert s["n_strings"] == c.support_count(twoB)
        assert s["dim"] == len(ks.model(2).basis.sector(twoB))
        assert s["random_acceptance"] == s["n_strings"] / 2 ** c.n_qubits
        assert s["detected_fraction"] == s["detected"] / s["flips"]


def test_unit_codec_matches_a_hand_loop():
    """spinnet 2x2 B=0, independent loop over codewords and flips with the scalar decoder."""
    from fenc.codecs import Reject
    c = get_codec("spinnet", 2)
    by = {r: 0 for r in c.reasons}
    for k in ks.model(2).basis.sector(0):
        key = int(c.encode(int(k))[0][0])
        for q in range(c.n_qubits):
            try:
                c.decode(key ^ (1 << q), 0)
            except Reject as e:
                by[str(e)] += 1
    assert single_flip("spinnet", 2, 0)["detected_by"] == by


@pytest.mark.parametrize("name", ("twelve", "lsh", "spinnet"))
def test_vectorised_and_scalar_reason_counts_agree(name):
    from fenc.codecs import Reject
    from fenc.decoder_stats import _reason_counts
    c = get_codec(name, 2)
    rng = np.random.default_rng(5)
    flips = rng.integers(0, 1 << c.n_qubits, 600, dtype=np.int64)
    by = {r: 0 for r in c.reasons}
    for key in flips.tolist():
        try:
            c.decode(key, 0)
        except Reject as e:
            by[str(e)] += 1
    assert _reason_counts(c, flips, 0) == by


def test_sampling_is_seeded_and_counts():
    a = single_flip("twelve", 2, 0, sample=50, seed=11)
    b = single_flip("twelve", 2, 0, sample=50, seed=11)
    assert a == b and a["sample"] == 50 and a["seed"] == 11 and a["flips"] == 50 * 20
    assert a["n_strings"] == get_codec("twelve", 2).support_count(0)

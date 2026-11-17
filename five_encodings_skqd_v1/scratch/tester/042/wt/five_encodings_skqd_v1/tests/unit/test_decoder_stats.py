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


# ---------------------------------------------------------------- step 2.7 (audit 002 N2, N4)
def test_exhaustive_has_mode_weighting_and_no_stderr():
    s = single_flip("lsh", 2, 0)
    assert s["mode"] == "exhaustive" and s["detected_fraction_stderr"] is None and s["detected_fraction_stderr_binomial"] is None
    assert all(v is None for v in s["detected_by_stderr"].values())
    assert s["detected_by_weighting"].startswith("per support string")
    assert abs(sum(s["detected_by_fraction"].values()) - s["detected_fraction"]) < 1e-15


def test_sampled_stderr_is_the_string_level_standard_error():
    from fenc.decoder_stats import _reason_codes, _strings_sampled
    c = get_codec("spinnet", 3)
    s = single_flip("spinnet", 3, 0, sample=400, seed=7)
    assert s["mode"] == "sampled" and s["detected_by_weighting"].startswith("per sampled string")
    strings = _strings_sampled(c, 0, 400, 7)
    bits = np.int64(1) << np.arange(c.n_qubits, dtype=np.int64)
    codes = _reason_codes(c, (strings[:, None] ^ bits[None, :]).reshape(-1), 0).reshape(400, c.n_qubits)
    per = (codes > 0).mean(axis=1)
    assert abs(s["detected_fraction"] - per.mean()) < 1e-15
    assert abs(s["detected_fraction_stderr"] - per.std(ddof=1) / np.sqrt(400)) < 1e-15
    p = s["detected_fraction"]
    assert abs(s["detected_fraction_stderr_binomial"] - np.sqrt(p * (1 - p) / s["flips"])) < 1e-15
    assert s["detected_fraction_stderr"] > 0 and s["detected_fraction_stderr_binomial"] > 0   # different estimators, both reported
    for i, r in enumerate(c.reasons, start=1):
        assert abs(s["detected_by_stderr"][r] - (codes == i).mean(axis=1).std(ddof=1) / np.sqrt(400)) < 1e-15
        assert abs(s["detected_by_fraction"][r] - (codes == i).mean()) < 1e-15


def test_sampled_value_is_consistent_with_the_exhaustive_one_within_five_stderr():
    for name, Lx in (("spinnet", 3), ("spinnet", 4)):
        ex = single_flip(name, Lx, 0)
        sm = single_flip(name, Lx, 0, sample=2000, seed=20261116)
        assert abs(sm["detected_fraction"] - ex["detected_fraction"]) <= 5 * sm["detected_fraction_stderr"]


def test_complete_detection_has_zero_stderr_and_one_string_gives_none():
    s = single_flip("twelve", 2, 0, sample=30, seed=3)
    assert s["detected_fraction"] == 1.0 and s["detected_fraction_stderr"] == 0.0
    assert single_flip("lsh", 2, 0, sample=1, seed=3)["detected_fraction_stderr"] is None


@pytest.mark.parametrize("name", ("spinnet", "lsh"))
def test_unit_codecs_are_exhaustive_at_2x4(name):
    c = get_codec(name, 4)
    for twoB in (0, 2):
        s = single_flip(name, 4, twoB)
        n = len(ks.model(4).basis.sector(twoB))
        assert s["mode"] == "exhaustive" and s["strings_tested"] == s["n_strings"] == n and s["flips"] == n * c.n_qubits
        assert 0.0 <= s["detected_fraction"] <= 1.0 and s["detected"] == sum(s["detected_by"].values())
        if name == "lsh":
            assert s["detected_fraction"] == 1.0


def test_locked_d3_call_pattern_still_works():
    s = single_flip("spinnet", 4, 0, sample=500, seed=20261116)
    assert s["sample"] == 500 and s["seed"] == 20261116 and s["flips"] == 500 * 18


def test_script_modes(tmp_path, monkeypatch):
    import importlib.util
    import json
    import pathlib
    real = pathlib.Path(__file__).resolve().parents[2] / "scripts" / "m2_decoder.py"
    spec = importlib.util.spec_from_file_location("m2_decoder_modes", real)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    calls = []

    def dummy(name, Lx, twoB, sample=None, seed=0, sector_known=True):
        calls.append((name, Lx, sample))
        return {"n_qubits": 1, "strings_tested": 1, "flips": 1, "detected": 1, "detected_fraction": 1.0,
                "random_acceptance": 0.5, "detected_by": {"x": 1}, "n_strings": 1}

    monkeypatch.setattr(mod, "single_flip", dummy)
    monkeypatch.setattr(mod, "OUT", tmp_path)
    mod.main()
    sampled = {(n, L) for n, L, smp in calls if smp is not None}
    assert sampled == {("twelve", 4)} and all(smp == 2000 for n, L, smp in calls if smp is not None)
    for f in tmp_path.glob("*.json"):
        d = json.load(open(f))
        assert d["mode"] == ("sampled" if f.name.startswith("twelve_2x4") else "exhaustive")
        assert d["provenance"]["parameters"]["mode"] == d["mode"]


def test_static_charge_lattices_are_rejected(monkeypatch):
    from skqd.exact import Model
    from fenc.codecs.twelve import TwelveCodec
    from fenc.codecs.lsh import LshCodec
    M = Model(2, static_sites=(0,))
    monkeypatch.setattr(ks, "model", lambda Lx: M)
    with pytest.raises(ValueError):
        TwelveCodec(2)
    with pytest.raises(ValueError):
        LshCodec(2)
    monkeypatch.undo()
    assert get_codec("twelve", 2).n_qubits == 20


# ---- plan 003 step 5.1: sector_known=False -------------------------------------------------------------------------------
@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
def test_sector_known_key_and_default(name):
    a = single_flip(name, 2, 0)
    assert a["sector_known"] is True
    b = single_flip(name, 2, 0, sector_known=True)
    assert a == b


@pytest.mark.parametrize("name", ("twelve", "spinnet", "lsh"))
def test_no_sector_hand_loop_2x2(name):
    """Independent loop: strings of the sector, each flip decoded with target_twoB=None through the scalar decoder."""
    from fenc.codecs import Reject
    c = get_codec(name, 2)
    all_sectors = sorted(set(int(t) for t in ks.model(2).basis.twoB))
    assert {0, 2} < set(all_sectors)                       # the lattice has more sectors than the two that are studied
    for twoB in (0, 2):
        out = single_flip(name, 2, twoB, sector_known=False)
        assert out["sector_known"] is False and set(out["detected_by"]) == set(c.reasons)
        assert out["detected_by"].get("sector", 0) == 0
        assert out["n_strings"] == c.support_count(twoB)
        assert out["random_acceptance"] == sum(c.support_count(t) for t in all_sectors) / 2 ** c.n_qubits
        assert out["random_acceptance"] >= single_flip(name, 2, twoB)["random_acceptance"]
        if name == "spinnet":
            by = {r: 0 for r in c.reasons}
            for k in ks.model(2).basis.sector(twoB):
                key = int(c.encode(int(k))[0][0])
                for q in range(c.n_qubits):
                    try:
                        c.decode(key ^ (1 << q), None)
                    except Reject as e:
                        by[str(e)] += 1
            assert out["detected_by"] == by
    # the sector-knowledge statistic can only detect more (a rejection with sector known includes every one without)
    for twoB in (0, 2):
        assert single_flip(name, 2, twoB)["detected"] >= single_flip(name, 2, twoB, sector_known=False)["detected"]


def test_no_sector_sampled_is_a_subset_of_the_known_draw():
    """Sampled mode: same seed draws the same strings; the two statistics differ only in the decoding target."""
    a = single_flip("spinnet", 3, 0, sample=200, seed=1)
    b = single_flip("spinnet", 3, 0, sample=200, seed=1, sector_known=False)
    assert a["strings_tested"] == b["strings_tested"] == 200 and a["flips"] == b["flips"]
    assert b["detected"] <= a["detected"] and b["detected_by"].get("sector", 0) == 0
    assert b["detected_fraction_stderr"] is not None

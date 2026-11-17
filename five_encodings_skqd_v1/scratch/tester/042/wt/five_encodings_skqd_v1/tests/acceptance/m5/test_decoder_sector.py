"""M5 -- decoder strength WITHOUT knowledge of the target sector, plan prompts/003 section 5 (step 5.1) and section 6
(change C3; audit 002 note N2): every decoder statistic of M2 (METHODS section 10) and the SKQD subspace of M5 decode
with the target sector 2B given.  This file locks the companion numbers for a decoder that is not told the sector.

Interface (plan 003 section 4.2):
    fenc.decoder_stats.single_flip(name, Lx, twoB, sample=None, seed=20261116, sector_known=True) -> dict
        sector_known=True : unchanged (every flip is decoded with target_twoB = twoB); the dict gains "sector_known": True
        sector_known=False: every flip is decoded with target_twoB = None; "detected_by" has no "sector" rejections;
                            "random_acceptance" = (sum over ALL sectors of codec.support_count) / 2^n_qubits.
Expected values are computed here by brute force from the codewords (unit codecs) or follow from plan 002 T6 (twelve,
lsh: a single flip always breaks a code, Gauss-law or site rule, never only the sector).  Exact integers.
"""
import numpy as np
import pytest

from conftest import ENCODINGS, fenc, skqd_model


def _stats(name, Lx, twoB, **kw):
    return fenc("decoder_stats").single_flip(name, Lx, twoB, **kw)


def _codewords(name, Lx):
    """(all codewords of the unit codec as a set, {twoB: [codewords of the sector]})."""
    codec = fenc("codecs").get_codec(name, Lx)
    M = skqd_model(Lx)
    allw, per = set(), {}
    for k in range(M.basis.dim):
        key = int(np.asarray(codec.encode(k)[0])[0])
        allw.add(key)
        per.setdefault(int(M.basis.twoB[k]), []).append(key)
    assert len(allw) == M.basis.dim
    return codec, allw, per


@pytest.mark.parametrize("name", ("spinnet", "lsh"))
@pytest.mark.parametrize("Lx", (2, 3))
def test_M5_D1_unit_codecs_without_sector_knowledge(name, Lx):
    """A flip is undetected iff the flipped string is a codeword of ANY sector (brute force over all codewords)."""
    codec, allw, per = _codewords(name, Lx)
    for twoB in (0, 2):
        flips = [w ^ (1 << q) for w in per[twoB] for q in range(codec.n_qubits)]
        undetected = sum(1 for f in flips if f in allw)
        out = _stats(name, Lx, twoB, sector_known=False)
        assert out["sector_known"] is False
        assert out["flips"] == len(flips) and out["detected"] == len(flips) - undetected
        assert out["detected_by"].get("sector", 0) == 0
        assert out["random_acceptance"] == len(allw) / 2 ** codec.n_qubits
        known = _stats(name, Lx, twoB)
        assert known["sector_known"] is True
        in_sector = set(per[twoB])
        assert known["detected"] == len(flips) - sum(1 for f in flips if f in in_sector)
        assert known["detected"] >= out["detected"]
        if name == "lsh":
            assert out["detected"] == len(flips)          # LSH detects every single flip without the sector too


@pytest.mark.parametrize("Lx", (2, pytest.param(3, marks=pytest.mark.slow)))
def test_M5_D2_twelve_detects_every_flip_without_sector_knowledge(Lx):
    """12-qubit code: exhaustive over every support string of the sector and every qubit; detection stays exactly 1
    when the sector is not given (a mode-qubit flip changes the occupation parity of its vertex, which no vertex
    singlet of the same fluxes carries)."""
    codec = fenc("codecs").get_codec("twelve", Lx)
    twoBs = sorted(set(int(t) for t in skqd_model(Lx).basis.twoB))
    for twoB in (0, 2):
        out = _stats("twelve", Lx, twoB, sector_known=False)
        assert out["sector_known"] is False and out["mode"] == "exhaustive"
        assert out["flips"] == codec.support_count(twoB) * codec.n_qubits
        assert out["detected"] == out["flips"] and out["detected_fraction"] == 1.0
        assert out["detected_by"].get("sector", 0) == 0
        assert out["random_acceptance"] == sum(codec.support_count(t) for t in twoBs) / 2 ** codec.n_qubits


@pytest.mark.parametrize("name", ENCODINGS)
def test_M5_D3_default_is_unchanged(name):
    """sector_known defaults to True and reproduces the M2 numbers (same counts as the call without the keyword)."""
    a = _stats(name, 2, 0)
    b = _stats(name, 2, 0, sector_known=True)
    for key in ("flips", "detected", "detected_by", "random_acceptance", "n_strings"):
        assert a[key] == b[key]

"""M2 -- decoder strength (plan 002 section 4.2, METHODS section 10) -- step 2.5.

Single-flip detection: the strings tested are
  exhaustive (sample=None): every accepted string of the sector -- unit codecs: the codeword of each state; `twelve`: every
                            string in the support of some state of the sector (unique strings, count = codec.support_count);
  sampled (sample=N):       N strings drawn with replacement by `numpy.random.default_rng(seed)`: a uniform state of the
                            sector, then (non-unit codecs) a string of its encoded vector with its Born probability |amp|^2.
Every one of the n_qubits single-bit flips of each string is decoded with target_twoB = twoB; a flip is *detected* iff the
decoder rejects it (the reason is counted); a flip that decodes to any state (the same or another) is not detected -- the
convention of gate ENC_compare (scripts/gate_ENC_compare.py::detection).
random_acceptance = codec.support_count(twoB) / 2^n_qubits: the exact fraction of uniform bit strings that the decoder
accepts in the sector (not an estimate).
"""
from __future__ import annotations

import numpy as np

from .codecs import Reject, get_codec
from .params import SEED


def _strings_exhaustive(c, twoB: int) -> np.ndarray:
    idx = c.basis.sector(twoB)
    if c.unit:
        return np.array(sorted(int(c.encode(int(k))[0][0]) for k in idx), dtype=np.int64)
    return np.unique(np.concatenate([np.asarray(c.encode(int(k))[0], dtype=np.int64) for k in idx]))


def _strings_sampled(c, twoB: int, sample: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    states = rng.choice(c.basis.sector(twoB), int(sample), replace=True)
    out = []
    for k in states:
        keys, amps = c.encode(int(k))
        keys = np.asarray(keys, dtype=np.int64)
        if len(keys) == 1:
            out.append(int(keys[0]))
        else:
            p = np.abs(np.asarray(amps)) ** 2
            out.append(int(rng.choice(keys, p=p / p.sum())))
    return np.array(out, dtype=np.int64)


def _reason_counts(c, flips: np.ndarray, twoB: int) -> dict:
    """{reason: number of flips rejected for that reason} (all reasons present, zeros included)."""
    by = {r: 0 for r in c.reasons}
    if hasattr(c, "classify"):                                  # vectorised decoders (twelve, lsh)
        codes = c.classify(flips, twoB)
        for i, r in enumerate(c.reasons, start=1):
            by[r] = int(np.count_nonzero(codes == i))
        if int(np.count_nonzero(codes > len(c.reasons))):
            raise AssertionError("classify returned a code outside codec.reasons")
        return by
    for key in flips.tolist():                                  # scalar decoder (spinnet)
        try:
            c.decode(key, twoB)
        except Reject as e:
            by[str(e)] += 1
    return by


def single_flip(name: str, Lx: int, twoB: int, sample=None, seed: int = SEED) -> dict:
    """Single-bit-flip detection of the accepted strings of a sector.  Keys: n_qubits, dim, n_strings, flips, detected,
    detected_by {reason: n}, detected_fraction, random_acceptance, sample, seed (see the module docstring)."""
    c = get_codec(name, Lx)
    n_strings = int(c.support_count(twoB))
    if sample is None:
        strings = _strings_exhaustive(c, twoB)
        if len(strings) != n_strings:
            raise AssertionError(f"{name} 2x{Lx} 2B={twoB}: enumerated {len(strings)} strings but support_count = {n_strings}")
    else:
        strings = _strings_sampled(c, twoB, int(sample), int(seed))
    bits = np.int64(1) << np.arange(c.n_qubits, dtype=np.int64)
    flips = (strings[:, None] ^ bits[None, :]).reshape(-1)
    by = _reason_counts(c, flips, twoB)
    detected = int(sum(by.values()))
    n_flips = int(len(flips))
    if n_flips != len(strings) * c.n_qubits:
        raise AssertionError("flip count")
    return {
        "name": name, "Lx": int(Lx), "twoB": int(twoB),
        "n_qubits": int(c.n_qubits),
        "dim": int(len(c.basis.sector(twoB))),
        "n_strings": n_strings,
        "strings_tested": int(len(strings)),
        "flips": n_flips,
        "detected": detected,
        "detected_by": by,
        "detected_fraction": detected / n_flips,
        "random_acceptance": n_strings / 2 ** c.n_qubits,
        "random_acceptance_definition": "support_count(twoB) / 2^n_qubits (exact count of accepted strings)",
        "sample": None if sample is None else int(sample),
        "seed": int(seed),
    }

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

Modes and uncertainties.  mode = "exhaustive": every accepted string once (no sampling error; stderr fields are None).
mode = "sampled": N strings drawn with replacement; every number is then an estimate.  The flips of one string are NOT
independent, so the standard errors are taken at the string level: with d_i the detected fraction of the n_qubits flips of
string i, `detected_fraction` = mean(d_i) and `detected_fraction_stderr` = std(d_i, ddof=1) / sqrt(N); the same for each reason
(`detected_by_stderr`, on the per-string fraction of flips rejected for that reason, of the total number of flips).  The naive
binomial value sqrt(p (1 - p) / flips) treats all flips as independent and is given as `detected_fraction_stderr_binomial`
for comparison only.  `detected_by_weighting` states what each count is weighted by: an exhaustive twelve row weights every
support string equally, a sampled row weights by uniform state x Born probability, so the reason splits of the two modes
(and of different lattices) are not comparable.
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


def _reason_codes(c, flips: np.ndarray, twoB: int) -> np.ndarray:
    """int16 array, one entry per flip: 0 = accepted (not detected), i = rejected for reason c.reasons[i - 1]."""
    if hasattr(c, "classify"):                                  # vectorised decoders (twelve, lsh)
        codes = np.asarray(c.classify(flips, twoB), dtype=np.int16)
        if int(codes.max(initial=0)) > len(c.reasons) or int(codes.min(initial=0)) < 0:
            raise AssertionError("classify returned a code outside codec.reasons")
        return codes
    index = {r: i for i, r in enumerate(c.reasons, start=1)}
    codes = np.zeros(len(flips), dtype=np.int16)
    for n, key in enumerate(flips.tolist()):                    # scalar decoder (spinnet)
        try:
            c.decode(key, twoB)
        except Reject as e:
            codes[n] = index[str(e)]
    return codes


def _reason_counts(c, flips: np.ndarray, twoB: int) -> dict:
    """{reason: number of flips rejected for that reason} (all reasons present, zeros included)."""
    codes = _reason_codes(c, flips, twoB)
    return {r: int(np.count_nonzero(codes == i)) for i, r in enumerate(c.reasons, start=1)}


def _string_stderr(per_string: np.ndarray):
    """Standard error of the mean of per-string values (N >= 2), else None."""
    n = len(per_string)
    if n < 2:
        return None
    return float(np.std(per_string, ddof=1) / np.sqrt(n))


def single_flip(name: str, Lx: int, twoB: int, sample=None, seed: int = SEED, sector_known: bool = True) -> dict:
    """Single-bit-flip detection of the accepted strings of a sector (see the module docstring).  Keys: n_qubits, dim,
    n_strings, flips, detected, detected_by {reason: n}, detected_fraction, random_acceptance, sample, seed; plus mode,
    detected_by_weighting, detected_by_fraction, and for mode "sampled" detected_fraction_stderr (string level),
    detected_fraction_stderr_binomial, detected_by_stderr, sector_known.
    sector_known=True (default): every flip is decoded with target_twoB = twoB (the committed behaviour, METHODS section 10).
    sector_known=False (plan 003 step 5.1, METHODS section 10 "Sector knowledge"): the strings tested are the same (those of
    sector twoB) but every flip is decoded with target_twoB=None, so a flip is undetected iff it is accepted as a state of ANY
    sector (no "sector" rejections), and random_acceptance = (sum over all sectors of support_count) / 2^n_qubits."""
    sector_known = bool(sector_known)
    c = get_codec(name, Lx)
    target = int(twoB) if sector_known else None
    n_strings = int(c.support_count(twoB))
    if sample is None:
        strings = _strings_exhaustive(c, twoB)
        if len(strings) != n_strings:
            raise AssertionError(f"{name} 2x{Lx} 2B={twoB}: enumerated {len(strings)} strings but support_count = {n_strings}")
    else:
        strings = _strings_sampled(c, twoB, int(sample), int(seed))
    nq = c.n_qubits
    bits = np.int64(1) << np.arange(nq, dtype=np.int64)
    flips = (strings[:, None] ^ bits[None, :]).reshape(-1)
    codes = _reason_codes(c, flips, target)
    by = {r: int(np.count_nonzero(codes == i)) for i, r in enumerate(c.reasons, start=1)}
    detected = int(sum(by.values()))
    n_flips = int(len(flips))
    if n_flips != len(strings) * nq or detected != int(np.count_nonzero(codes)):
        raise AssertionError("flip count")
    mode = "exhaustive" if sample is None else "sampled"
    if sector_known:
        n_accept = n_strings
        acc_def = "support_count(twoB) / 2^n_qubits (exact count of accepted strings)"
    else:
        sectors = sorted(int(t) for t in np.unique(np.asarray(c.basis.twoB)))
        n_accept = int(sum(int(c.support_count(t)) for t in sectors))
        acc_def = ("sum over all sectors of support_count(2B') / 2^n_qubits (exact count of strings accepted with "
                   f"target_twoB=None; sectors 2B' = {sectors})")
    out = {
        "name": name, "Lx": int(Lx), "twoB": int(twoB),
        "sector_known": sector_known,
        "mode": mode,
        "n_qubits": int(nq),
        "dim": int(len(c.basis.sector(twoB))),
        "n_strings": n_strings,
        "strings_tested": int(len(strings)),
        "flips": n_flips,
        "detected": detected,
        "detected_by": by,
        "detected_fraction": detected / n_flips,
        "detected_by_fraction": {r: by[r] / n_flips for r in c.reasons},
        "detected_by_weighting": ("per support string: every accepted string of the sector once" if mode == "exhaustive" else
                                  "per sampled string: uniform state of the sector, then a string with Born probability, "
                                  "N drawn with replacement"),
        "random_acceptance": n_accept / 2 ** nq,
        "random_acceptance_definition": acc_def,
        "sample": None if sample is None else int(sample),
        "seed": int(seed),
    }
    if mode == "sampled":
        per = (codes.reshape(len(strings), nq) > 0).mean(axis=1)
        p = detected / n_flips
        out["detected_fraction_stderr"] = _string_stderr(per)
        out["detected_fraction_stderr_binomial"] = float(np.sqrt(p * (1.0 - p) / n_flips))
        out["detected_by_stderr"] = {r: _string_stderr((codes.reshape(len(strings), nq) == i).mean(axis=1))
                                     for i, r in enumerate(c.reasons, start=1)}
    else:
        out["detected_fraction_stderr"] = None
        out["detected_fraction_stderr_binomial"] = None
        out["detected_by_stderr"] = {r: None for r in c.reasons}
    return out

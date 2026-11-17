"""M2 -- decoder strength (plan 002 section 4.2, METHODS section 10) -- step 2.5."""
from __future__ import annotations

from .params import SEED


def single_flip(name: str, Lx: int, twoB: int, sample=None, seed: int = SEED) -> dict:
    """Single-bit-flip detection of the accepted strings of a sector.  Keys: n_qubits, dim, n_strings, flips, detected,
    detected_by {reason: n}, detected_fraction, random_acceptance, sample, seed."""
    raise NotImplementedError("fenc.decoder_stats.single_flip: plan 002 step 2.5")

"""Spin-network encoding = skqd.codec_dedup.DedupCodec, bit for bit (METHODS section 5) -- plan 002 step 2.1.

Register (qubit k = bit k of the key): link bit l at qubit l (flux j_l = 1/2 <=> 1), vertex bit of site s at qubit
N_l + s.  One bit string per physical state (unit codec).  The decoder is the package's: reasons "flag", "sector",
"unknown" (skqd.codec_dedup.REASONS).  Accepted strings are exactly the codewords of the basis labels (a codeword is
fixed by its label and a string with no flagged vertex decodes to the label it encodes), so `accepts` is membership in
the sorted codeword array; this equivalence is checked against `decode` on all strings at 2x2 and 2x3 in tests/unit.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

from .. import ks
from .base import Codec, Decoded, Reject

CHUNK = 1 << 20


class SpinnetCodec(Codec):
    name = "spinnet"
    unit = True

    def __init__(self, Lx: int):
        from skqd.codec import Reject as PackageReject
        from skqd.codec_dedup import REASONS, DedupCodec
        from skqd.reference_sim import bits_to_int

        self.Lx = int(Lx)
        self.basis = ks.model(self.Lx).basis
        self.dedup = DedupCodec(self.basis)
        self.n_qubits = int(self.dedup.n_qubits)
        self.n_links = int(self.dedup.n_links)
        self.reasons = tuple(REASONS)
        self._PackageReject = PackageReject
        codes = np.array([bits_to_int(self.dedup.encode(lab)) for lab in self.basis.labels], dtype=np.int64)
        if len(np.unique(codes)) != len(codes):
            raise AssertionError("DedupCodec codewords are not injective")
        self._codes = codes                      # codeword of basis state k
        self._order = np.argsort(codes)
        self._sorted = codes[self._order]        # sorted codewords (membership test)

    # ------------------------------------------------------------------ layout
    def layout(self) -> dict:
        nl = self.n_links
        ns = self.basis.lat.n_sites
        return {"links": {l: l for l in range(nl)}, "sites": {s: nl + s for s in range(ns)}}

    # ------------------------------------------------------------------ encode / decode
    def encode(self, k: int):
        return np.array([self._codes[int(k)]], dtype=np.int64), np.array([1.0 + 0.0j], dtype=np.complex128)

    def decode(self, key: int, target_twoB: Optional[int] = None) -> Decoded:
        key = int(key)
        if not 0 <= key < (1 << self.n_qubits):
            raise ValueError(f"key {key} outside the {self.n_qubits}-qubit register")
        bits = tuple((key >> q) & 1 for q in range(self.n_qubits))
        try:
            idx, _label = self.dedup.decode(bits, target_twoB)
        except self._PackageReject as e:
            raise Reject(str(e)) from None
        return Decoded(indices=(int(idx),), overlaps=(1.0,))

    # ------------------------------------------------------------------ vectorised acceptance
    def _codewords(self, target_twoB: Optional[int]) -> np.ndarray:
        if target_twoB is None:
            return self._sorted
        keep = self.basis.twoB[self._order] == int(target_twoB)
        return self._sorted[keep]

    def accepts(self, keys: np.ndarray, target_twoB: Optional[int] = None) -> np.ndarray:
        keys = np.asarray(keys, dtype=np.int64).ravel()
        cw = self._codewords(target_twoB)
        out = np.zeros(len(keys), dtype=bool)
        if len(cw) == 0:
            return out
        for lo in range(0, len(keys), CHUNK):
            k = keys[lo:lo + CHUNK]
            pos = np.searchsorted(cw, k)
            pos[pos == len(cw)] = len(cw) - 1
            out[lo:lo + CHUNK] = cw[pos] == k
        return out

    def support_count(self, twoB: int) -> int:
        """Number of accepted strings with baryon number 2B = twoB (= number of basis states: unit codec)."""
        return int(len(self._codewords(twoB)))

"""Loop-string-hadron encoding with quarks on the ladder, METHODS section 6 -- plan 002 step 2.2.

Sources: Raychowdhury-Stryker arXiv:1912.06133 Eqs. (45)-(48), (53) and Sec. V; reports/research/001 section c.

Register (qubit k = bit k of the key), sites in index order:
  corner (2 link ends e1 < e2):    (n_l, n_i, n_o)                              3 qubits
  interior (3 link ends e1<e2<e3): (l12, l2v, lv1) gluonic, (n_l, n_i, n_o) matter    6 qubits
  N_q = 12 + 6 (N_s - 4) = 12 / 24 / 36.
Matter site: N_L = n_l + n_o (1 - n_i), N_R = n_l + n_i (1 - n_o), n = n_i + n_o.  Corner: N_L, N_R = fluxes (2j) of
e1, e2.  Interior: N_1 = lv1 + l12 = flux of e1, N_2 = l12 + l2v = flux of e2, N_v = l2v + lv1 = N_L (virtual-link
Abelian Gauss law), N_R = flux of e3; iota = [N_v = 2].
Decoder rules and reasons, checked in this order (the first failing check names the reason):
  "site"        flux cap: corner N_L, N_R <= 1; interior N_1, N_2, N_R <= 1                       (per site, in site order)
  "agl_virtual" interior N_v != N_L                                                           (same loop, same site)
  "agl_link"    the two ends of a physical link carry different fluxes
  "sector"      baryon number 2B = sum_x (n_x - n_vac(x)) differs from target_twoB
  "unknown"     (flux, n, iota) is not a label of the basis
The accepted strings are exactly the codewords of the labels (tests: exhaustive at 2x2 and 2x3).  `rules_accept` applies
only the first four checks (no label lookup); `accepts` adds the lookup.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

from .. import ks
from .base import Codec, Decoded, Reject

CHUNK = 1 << 20
REASONS = ("site", "agl_virtual", "agl_link", "sector", "unknown")
_CODE = {r: i + 1 for i, r in enumerate(REASONS)}


def _matter_bits(NL: int, NR: int, n: int) -> tuple:
    """(n_l, n_i, n_o) of the matter site with end fluxes (N_L, N_R) and quark number n."""
    if n in (0, 2):
        if NL != NR:
            raise ValueError("matter site with even n needs N_L = N_R")
        return (NL, n // 2, n // 2)
    try:
        return {(0, 1): (0, 1, 0), (1, 0): (0, 0, 1), (2, 1): (1, 0, 1)}[(NL, NR)]
    except KeyError:
        raise ValueError(f"no matter site with n = 1, N_L = {NL}, N_R = {NR}") from None


class LshCodec(Codec):
    name = "lsh"
    unit = True
    reasons = REASONS

    def __init__(self, Lx: int):
        from skqd.reference_sim import bits_to_int

        self.Lx = int(Lx)
        self.basis = ks.model(self.Lx).basis
        lat = self.basis.lat
        if any(lat.is_static(s) for s in range(lat.n_sites)):
            raise ValueError("LshCodec: static-charge vertices are not supported")
        self.lat = lat
        self.ends = lat.ends()
        self.n_sites = lat.n_sites
        self.n_links = lat.n_links
        self.n_vac = [int(lat.n_vac(s)) for s in range(self.n_sites)]
        self.offset, o = [], 0
        for s in range(self.n_sites):
            self.offset.append(o)
            o += {2: 3, 3: 6}[len(self.ends[s])]
        self.n_qubits = o
        codes = np.array([bits_to_int(self._encode_label(lab)) for lab in self.basis.labels], dtype=np.int64)
        if len(np.unique(codes)) != len(codes):
            raise AssertionError("LSH codewords are not injective")
        self._codes = codes
        self._order = np.argsort(codes)
        self._sorted = codes[self._order]

    # ------------------------------------------------------------------ layout
    def layout(self) -> dict:
        sites = {}
        for s in range(self.n_sites):
            o = self.offset[s]
            if len(self.ends[s]) == 2:
                sites[s] = {"kind": "corner", "qubits": {"n_l": o, "n_i": o + 1, "n_o": o + 2}}
            else:
                sites[s] = {"kind": "interior", "qubits": {"l12": o, "l2v": o + 1, "lv1": o + 2,
                                                           "n_l": o + 3, "n_i": o + 4, "n_o": o + 5}}
        return {"sites": sites}

    # ------------------------------------------------------------------ encode
    def _encode_label(self, label) -> list:
        j2, n, iota = label
        bits = []
        for s in range(self.n_sites):
            f = [int(j2[l]) for l, _ in self.ends[s]]
            if len(f) == 2:
                bits += list(_matter_bits(f[0], f[1], n[s]))
            else:
                if f[0] != f[1]:
                    Nv = 1
                elif f[0] == 0:
                    Nv = 0
                else:
                    Nv = 2 * int(iota[s]) if (f[2] == 1 and n[s] == 1) else 0
                bits += [(f[0] + f[1] - Nv) // 2, (f[1] + Nv - f[0]) // 2, (Nv + f[0] - f[1]) // 2]
                bits += list(_matter_bits(Nv, f[2], n[s]))
        return bits

    def encode(self, k: int):
        return np.array([self._codes[int(k)]], dtype=np.int64), np.array([1.0 + 0.0j], dtype=np.complex128)

    # ------------------------------------------------------------------ decode (scalar)
    def decode(self, key: int, target_twoB: Optional[int] = None) -> Decoded:
        key = int(key)
        if not 0 <= key < (1 << self.n_qubits):
            raise ValueError(f"key {key} outside the {self.n_qubits}-qubit register")

        def b(q):
            return (key >> q) & 1

        n, iota, seen = [], [], {}
        for s in range(self.n_sites):
            o, e = self.offset[s], self.ends[s]
            if len(e) == 2:
                nl, ni, no = b(o), b(o + 1), b(o + 2)
                NL, NR = nl + no * (1 - ni), nl + ni * (1 - no)
                if NL > 1 or NR > 1:
                    raise Reject("site")
                fl, io = (NL, NR), 0
            else:
                l12, l2v, lv1, nl, ni, no = (b(o + i) for i in range(6))
                N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
                NL, NR = nl + no * (1 - ni), nl + ni * (1 - no)
                if N1 > 1 or N2 > 1 or NR > 1:
                    raise Reject("site")
                if Nv != NL:
                    raise Reject("agl_virtual")
                fl, io = (N1, N2, NR), int(Nv == 2)
            n.append(ni + no)
            iota.append(io)
            for (l, _), f in zip(e, fl):
                seen.setdefault(l, []).append(f)
        for l in range(self.n_links):
            if seen[l][0] != seen[l][1]:
                raise Reject("agl_link")
        if target_twoB is not None and sum(n[s] - self.n_vac[s] for s in range(self.n_sites)) != target_twoB:
            raise Reject("sector")
        k = self.basis.index.get((tuple(seen[l][0] for l in range(self.n_links)), tuple(n), tuple(iota)))
        if k is None:
            raise Reject("unknown")
        return Decoded(indices=(int(k),), overlaps=(1.0,))

    # ------------------------------------------------------------------ decode (vectorised)
    def _classify_rules(self, keys: np.ndarray, target_twoB: Optional[int]) -> np.ndarray:
        """int8 array: 0 = passes site, agl_virtual, agl_link and sector checks; else 1..4 = index into REASONS + 1,
        with the priority of `decode`."""
        reason = np.zeros(len(keys), dtype=np.int8)

        def bit(q):
            return (keys >> q) & 1

        flux = {}
        ntot = np.zeros(len(keys), dtype=np.int64)
        for s in range(self.n_sites):
            o, e = self.offset[s], self.ends[s]
            if len(e) == 2:
                nl, ni, no = bit(o), bit(o + 1), bit(o + 2)
                NL, NR = nl + no * (1 - ni), nl + ni * (1 - no)
                bad_site = (NL > 1) | (NR > 1)
                bad_agl = np.zeros(len(keys), dtype=bool)
                fl = (NL, NR)
            else:
                l12, l2v, lv1, nl, ni, no = (bit(o + i) for i in range(6))
                N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
                NL, NR = nl + no * (1 - ni), nl + ni * (1 - no)
                bad_site = (N1 > 1) | (N2 > 1) | (NR > 1)
                bad_agl = Nv != NL
                fl = (N1, N2, NR)
            reason[(reason == 0) & bad_site] = _CODE["site"]
            reason[(reason == 0) & bad_agl] = _CODE["agl_virtual"]
            ntot += ni + no - self.n_vac[s]
            for (l, _), f in zip(e, fl):
                flux.setdefault(l, []).append(f)
        bad_link = np.zeros(len(keys), dtype=bool)
        for l in range(self.n_links):
            bad_link |= flux[l][0] != flux[l][1]
        reason[(reason == 0) & bad_link] = _CODE["agl_link"]
        if target_twoB is not None:
            reason[(reason == 0) & (ntot != target_twoB)] = _CODE["sector"]
        return reason

    def rules_accept(self, keys, target_twoB: Optional[int] = None) -> np.ndarray:
        """True iff the site, agl_virtual, agl_link (and sector) checks pass -- no label lookup."""
        keys = np.asarray(keys, dtype=np.int64).ravel()
        out = np.zeros(len(keys), dtype=bool)
        for lo in range(0, len(keys), CHUNK):
            out[lo:lo + CHUNK] = self._classify_rules(keys[lo:lo + CHUNK], target_twoB) == 0
        return out

    def classify(self, keys, target_twoB: Optional[int] = None) -> np.ndarray:
        """int8 array with 0 = accepted and 1..5 = index in `reasons` plus one, as `decode` would raise."""
        keys = np.asarray(keys, dtype=np.int64).ravel()
        out = np.zeros(len(keys), dtype=np.int8)
        for lo in range(0, len(keys), CHUNK):
            k = keys[lo:lo + CHUNK]
            r = self._classify_rules(k, target_twoB)
            pos = np.searchsorted(self._sorted, k)
            pos[pos == len(self._sorted)] = len(self._sorted) - 1
            r[(r == 0) & (self._sorted[pos] != k)] = _CODE["unknown"]
            out[lo:lo + CHUNK] = r
        return out

    def accepts(self, keys: np.ndarray, target_twoB: Optional[int] = None) -> np.ndarray:
        return self.classify(keys, target_twoB) == 0

    def support_count(self, twoB: int) -> int:
        """Accepted strings with 2B = twoB (= number of labels: unit codec; rules = codewords is tested at 2x2, 2x3)."""
        return int(np.count_nonzero(self.basis.twoB == int(twoB)))

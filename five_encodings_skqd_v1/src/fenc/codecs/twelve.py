"""12-qubit (Paulo) encoding with quarks, METHODS section 4 -- plan 002 steps 2.3 (layout, encode) and 2.4 (decoder).

Register (qubit k = bit k of the key):
  link l      -> qubits (q_m', q_m, q_j) = (3l, 3l+1, 3l+2)   [m' = end site, m = start site, j = flux 1/2]
  site s      -> mode qubits 3 N_l + 2 s + i, i = 0, 1        (occupation of colour i)
  N_q = 3 N_l + 2 N_s = 20 / 33 / 46.
Basis relation (METHODS section 4): package magnetic index m = -1/2 -> bit 1, amplitude sign +1;  m = +1/2 -> bit 0,
sign -1 (at the end of a link with j = 1/2; nothing is stored at a j = 0 end).  The start ('out') end of link l is q_m
(3l+1), the end ('in') end is q_m' (3l).  Fock index of the package matter index: c = 2 n_0 + n_1, i.e. bit of mode 0 =
c >> 1, bit of mode 1 = c & 1 (the matrices of skqd.fermions, not its docstring).  Jordan-Wigner order mu = 2x + i.

A physical state is NOT one bit string:
  |enc(b)> = (x)_{l: j_l = 1/2} |1>_{q_j(l)}  (x)  (x)_x |T_x^{(iota_x)}>
with |T_x> the vertex tensor of skqd.vertex.vertex_tensors written on the touched qubits above.  Vertices touch disjoint
qubits, so the full vector is the outer product of the per-vertex sparse vectors (bitwise OR of keys).
"""
from __future__ import annotations

import itertools
from typing import Optional

import numpy as np

from .. import ks
from .base import Codec, Decoded, Reject

CHUNK = 1 << 20

_TOL = 1e-14


class TwelveCodec(Codec):
    name = "twelve"
    unit = False
    reasons = ("code", "sector", "gauss")

    def __init__(self, Lx: int):
        self.Lx = int(Lx)
        M = ks.model(self.Lx)
        self.basis = M.basis
        self._builder = M.builder
        lat = M.lat
        if any(lat.is_static(s) for s in range(lat.n_sites)):
            raise ValueError("TwelveCodec: static-charge vertices are not supported (the vertex tensors would carry an extra "
                             "static index that this codec would read as the Fock index)")
        self.lat = lat
        self.ends = lat.ends()
        self.n_links, self.n_sites = lat.n_links, lat.n_sites
        self.mode0 = 3 * self.n_links                       # first mode qubit
        self.n_qubits = 3 * self.n_links + 2 * self.n_sites
        self._vertex_cache: dict = {}

    # ------------------------------------------------------------------ layout
    def layout(self) -> dict:
        nl = self.n_links
        return {
            "links": {l: {"qmp": 3 * l, "qm": 3 * l + 1, "qj": 3 * l + 2} for l in range(nl)},
            "sites": {s: {"modes": [3 * nl + 2 * s, 3 * nl + 2 * s + 1]} for s in range(self.n_sites)},
        }

    # ------------------------------------------------------------------ encode
    def _vertex_vector(self, s: int, loc: tuple):
        """Sparse vector (keys int64, amps float64) of the vertex tensor of site s with local label loc =
        (end fluxes 2j, n, iota): non-zero entries of T written on the qubits of its link ends and its two modes."""
        ck = (s, loc)
        hit = self._vertex_cache.get(ck)
        if hit is not None:
            return hit
        T = self._builder.tensor(s, loc)
        keys, amps = [], []
        for idx in zip(*np.nonzero(np.abs(T) > _TOL)):
            key, amp = 0, float(T[idx])
            for (l, role), twoj, mi in zip(self.ends[s], loc[0], idx[:-1]):
                if twoj == 0:
                    continue                                 # a j = 0 end carries a single trivial index
                m_negative = mi == 1                         # package m = 1/2 - mi
                amp *= 1.0 if m_negative else -1.0
                if m_negative:
                    key |= 1 << (3 * l + 1 if role == "out" else 3 * l)
            c = int(idx[-1])                                 # Fock index c = 2 n_0 + n_1
            if c >> 1:
                key |= 1 << (self.mode0 + 2 * s)
            if c & 1:
                key |= 1 << (self.mode0 + 2 * s + 1)
            keys.append(key)
            amps.append(amp)
        out = (np.array(keys, dtype=np.int64), np.array(amps, dtype=np.float64))
        self._vertex_cache[ck] = out
        return out

    def encode(self, k: int):
        """(keys, amps): the distinct bit strings (ascending) of |enc(b_k)> and their real amplitudes (complex128)."""
        label = self.basis.labels[int(k)]
        j2 = label[0]
        base = 0
        for l in range(self.n_links):
            if j2[l]:
                base |= 1 << (3 * l + 2)
        keys = np.array([base], dtype=np.int64)
        amps = np.array([1.0], dtype=np.float64)
        for s in range(self.n_sites):
            kk, aa = self._vertex_vector(s, self._builder.local_label(label, s))
            keys = (keys[:, None] | kk[None, :]).reshape(-1)
            amps = (amps[:, None] * aa[None, :]).reshape(-1)
        order = np.argsort(keys)
        return keys[order], amps[order].astype(np.complex128)

    # ================================================================== decoder (rule D-overlap, METHODS section 4)
    # A string fixes the fluxes j_l (the q_j bits) and the occupations n_x (mode bits), both gauge invariant, and one
    # local pattern per vertex (m bits at its link ends, colour bits).  Checks, in this order:
    #   "code"   some link has code (q_j q_m q_m') in {001, 010, 011}
    #   "sector" 2B = sum_x (n_x - n_vac(x)) differs from target_twoB
    #   "gauss"  at some vertex no vertex tensor of (fluxes, n) has the local pattern (G^z != 0, or no singlet)
    # Otherwise the string decodes to EVERY label (j, n, iotas) with <s|enc(b)> = prod_x T_x^(iota_x)(s_x) != 0.

    def _patterns(self, s: int, flux: tuple, n: int):
        """{local key (bits of the touched qubits): [(iota, amplitude), ...]} for vertex s with end fluxes `flux`
        (2j, in end order) and occupation n; empty if no singlet exists."""
        ck = ("pat", s, flux, n)
        hit = self._vertex_cache.get(ck)
        if hit is None:
            from skqd.vertex import vertex_tensors

            sig = tuple((f / 2, role) for f, (_, role) in zip(flux, self.ends[s]))
            pats: dict = {}
            for io in range(len(vertex_tensors(sig, n, False))):
                kk, aa = self._vertex_vector(s, (flux, n, io))
                for kx, a in zip(kk.tolist(), aa.tolist()):
                    pats.setdefault(kx, []).append((io, a))
            mask = (1 << (self.mode0 + 2 * s)) | (1 << (self.mode0 + 2 * s + 1))
            for (l, role), f in zip(self.ends[s], flux):
                if f:
                    mask |= 1 << (3 * l + 1 if role == "out" else 3 * l)
            hit = (mask, pats)
            self._vertex_cache[ck] = hit
        return hit

    def _n_of(self, key: int) -> tuple:
        return tuple(((key >> (self.mode0 + 2 * x)) & 1) + ((key >> (self.mode0 + 2 * x + 1)) & 1) for x in range(self.n_sites))

    def _twoB(self, n) -> int:
        return sum(int(n[s]) - int(self.lat.n_vac(s)) for s in range(self.n_sites))

    def decode(self, key: int, target_twoB: Optional[int] = None) -> Decoded:
        key = int(key)
        if not 0 <= key < (1 << self.n_qubits):
            raise ValueError(f"key {key} outside the {self.n_qubits}-qubit register")
        j2 = []
        for l in range(self.n_links):
            c = (key >> (3 * l)) & 7
            if c in (1, 2, 3):
                raise Reject("code")
            j2.append(1 if c >= 4 else 0)
        j2 = tuple(j2)
        n = self._n_of(key)
        if target_twoB is not None and self._twoB(n) != int(target_twoB):
            raise Reject("sector")
        per = []
        for s in range(self.n_sites):
            flux = tuple(j2[l] for l, _ in self.ends[s])
            mask, pats = self._patterns(s, flux, n[s])
            opts = pats.get(key & mask)
            if not opts:
                raise Reject("gauss")
            per.append(opts)
        idx, ov = [], []
        for combo in itertools.product(*per):
            idx.append(int(self.basis.index[(j2, n, tuple(c[0] for c in combo))]))
            ov.append(float(np.prod([c[1] for c in combo])))
        order = np.argsort(idx)
        return Decoded(indices=tuple(idx[i] for i in order), overlaps=tuple(ov[i] for i in order))

    # ------------------------------------------------------------------ vectorised acceptance
    def _gauss_table(self, s: int) -> np.ndarray:
        """Boolean table over the local index of vertex s (per end e: q_j | end bit << 1 at bits 2e, 2e+1; then the two
        mode bits): True iff a vertex tensor carries the pattern.  An end bit set at a j = 0 end is False (code check)."""
        ck = ("tab", s)
        hit = self._vertex_cache.get(ck)
        if hit is None:
            ends = self.ends[s]
            K = len(ends)
            tab = np.zeros(1 << (2 * K + 2), dtype=bool)
            for loc in range(len(tab)):
                flux = tuple((loc >> (2 * e)) & 1 for e in range(K))
                ebit = tuple((loc >> (2 * e + 1)) & 1 for e in range(K))
                m0, m1 = (loc >> (2 * K)) & 1, (loc >> (2 * K + 1)) & 1
                if any(b and not f for f, b in zip(flux, ebit)):
                    continue
                key = (m0 << (self.mode0 + 2 * s)) | (m1 << (self.mode0 + 2 * s + 1))
                for (l, role), b in zip(ends, ebit):
                    if b:
                        key |= 1 << (3 * l + 1 if role == "out" else 3 * l)
                mask, pats = self._patterns(s, flux, m0 + m1)
                tab[loc] = key in pats
            self._vertex_cache[ck] = tab
            hit = tab
        return hit

    def classify(self, keys, target_twoB: Optional[int] = None) -> np.ndarray:
        """int8 array: 0 accepted; 1 code, 2 sector, 3 gauss (index in `reasons` + 1), with the priority of `decode`.
        Works from the structure of the register (link codes, occupations, per-vertex tables), never by enumeration."""
        keys = np.asarray(keys, dtype=np.int64).ravel()
        out = np.zeros(len(keys), dtype=np.int8)
        tabs = [self._gauss_table(s) for s in range(self.n_sites)]
        for lo in range(0, len(keys), CHUNK):
            k = keys[lo:lo + CHUNK]
            code_bad = np.zeros(len(k), dtype=bool)
            for l in range(self.n_links):
                c = (k >> (3 * l)) & 7
                code_bad |= (c != 0) & ((c & 4) == 0)
            ntot = np.zeros(len(k), dtype=np.int64)
            gauss_bad = np.zeros(len(k), dtype=bool)
            for s in range(self.n_sites):
                m0, m1 = (k >> (self.mode0 + 2 * s)) & 1, (k >> (self.mode0 + 2 * s + 1)) & 1
                ntot += m0 + m1 - int(self.lat.n_vac(s))
                loc = np.zeros(len(k), dtype=np.int64)
                for e, (l, role) in enumerate(self.ends[s]):
                    qj = (k >> (3 * l + 2)) & 1
                    eb = (k >> (3 * l + 1 if role == "out" else 3 * l)) & 1
                    loc |= (qj | (eb << 1)) << (2 * e)
                loc |= (m0 | (m1 << 1)) << (2 * len(self.ends[s]))
                gauss_bad |= ~tabs[s][loc]
            r = np.zeros(len(k), dtype=np.int8)
            r[gauss_bad] = 3
            if target_twoB is not None:
                r[ntot != int(target_twoB)] = 2
            r[code_bad] = 1
            out[lo:lo + CHUNK] = r
        return out

    def accepts(self, keys: np.ndarray, target_twoB: Optional[int] = None) -> np.ndarray:
        return self.classify(keys, target_twoB) == 0

    def support_count(self, twoB: int) -> int:
        """Number of strings with non-zero overlap with some state of sector 2B = twoB: classes (j, n) of the sector are
        disjoint, and within one the strings are the product over vertices of the carried local patterns."""
        ck = ("support", int(twoB))
        hit = self._vertex_cache.get(ck)
        if hit is None:
            classes = {(b[0], b[1]) for b in self.basis.labels}
            hit = 0
            for j2, n in classes:
                if self._twoB(n) != int(twoB):
                    continue
                prod = 1
                for s in range(self.n_sites):
                    prod *= len(self._patterns(s, tuple(j2[l] for l, _ in self.ends[s]), n[s])[1])
                hit += prod
            hit = int(hit)
            self._vertex_cache[ck] = hit
        return hit

"""12-qubit (Paulo) encoding with quarks, METHODS section 4 -- plan 002 step 2.3 (layout, encode); decoder in step 2.4.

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

from typing import Optional

import numpy as np

from .. import ks
from .base import Codec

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

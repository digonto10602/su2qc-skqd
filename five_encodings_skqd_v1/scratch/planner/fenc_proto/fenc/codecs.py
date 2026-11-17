import functools, itertools
from collections import namedtuple
import numpy as np
from skqd.codec_dedup import DedupCodec
from skqd.codec import Reject as _SkReject
from skqd.reference_sim import bits_to_int
from skqd.vertex import vertex_tensors
from . import ks

class Reject(Exception):
    pass

Decoded = namedtuple("Decoded", "indices overlaps")

class _Base:
    def __init__(self, Lx):
        self.Lx = Lx; self.M = ks.model(Lx); self.basis = self.M.basis; self.lat = self.M.lat; self.ends = self.lat.ends()
    def _twoB(self, n):
        return sum(n[s] - self.lat.n_vac(s) for s in range(self.lat.n_sites))
    def accepts(self, keys, target_twoB=None):
        out = np.zeros(len(keys), dtype=bool)
        for i, k in enumerate(np.asarray(keys).tolist()):
            try:
                self.decode(int(k), target_twoB); out[i] = True
            except Reject:
                pass
        return out
    def support_count(self, twoB):
        return int(len(self.basis.sector(twoB)))

class SpinnetCodec(_Base):
    name = "spinnet"; unit = True; reasons = ("flag", "sector", "unknown")
    def __init__(self, Lx):
        super().__init__(Lx); self.D = DedupCodec(self.basis); self.n_qubits = self.D.n_qubits
        self._codes = [bits_to_int(self.D.encode(b)) for b in self.basis.labels]
    def layout(self):
        return {"n_qubits": self.n_qubits, "links": {l: l for l in range(self.lat.n_links)},
                "sites": {s: self.lat.n_links + s for s in range(self.lat.n_sites)}}
    def encode(self, k):
        return np.array([self._codes[k]], dtype=np.int64), np.array([1.0 + 0j])
    def decode(self, key, target_twoB=None):
        bits = tuple((int(key) >> q) & 1 for q in range(self.n_qubits))
        try:
            k, _ = self.D.decode(bits, target_twoB)
        except _SkReject as r:
            raise Reject(str(r))
        return Decoded((int(k),), (1.0,))

class LshCodec(_Base):
    name = "lsh"; unit = True; reasons = ("site", "agl_virtual", "agl_link", "sector", "unknown")
    def __init__(self, Lx):
        super().__init__(Lx)
        self.off = []; o = 0
        for s in range(self.lat.n_sites):
            self.off.append(o); o += 3 if len(self.ends[s]) == 2 else 6
        self.n_qubits = o
        self._codes = [self._encode_label(b) for b in self.basis.labels]
    def layout(self):
        sites = {}
        for s in range(self.lat.n_sites):
            o = self.off[s]
            if len(self.ends[s]) == 2:
                sites[s] = {"kind": "corner", "qubits": {"n_l": o, "n_i": o + 1, "n_o": o + 2}}
            else:
                sites[s] = {"kind": "interior", "qubits": {"l12": o, "l2v": o + 1, "lv1": o + 2, "n_l": o + 3, "n_i": o + 4, "n_o": o + 5}}
        return {"n_qubits": self.n_qubits, "sites": sites}
    @staticmethod
    def _matter(NL, NR, n):
        if n in (0, 2): return (NL, n // 2, n // 2)
        return {(0, 1): (0, 1, 0), (1, 0): (0, 0, 1), (2, 1): (1, 0, 1)}[(NL, NR)]
    def _encode_label(self, label):
        j2, n, iota = label; bits = []
        for s in range(self.lat.n_sites):
            f = [j2[l] for l, _ in self.ends[s]]
            if len(f) == 2:
                bits += list(self._matter(f[0], f[1], n[s]))
            else:
                if f[0] != f[1]: Nv = 1
                elif f[0] == 0: Nv = 0
                else: Nv = 2 * iota[s] if (f[2] == 1 and n[s] == 1) else 0
                bits += [(f[0] + f[1] - Nv) // 2, (f[1] + Nv - f[0]) // 2, (Nv + f[0] - f[1]) // 2] + list(self._matter(Nv, f[2], n[s]))
        return bits_to_int(bits)
    def encode(self, k):
        return np.array([self._codes[k]], dtype=np.int64), np.array([1.0 + 0j])
    def decode(self, key, target_twoB=None):
        key = int(key); seen = {}; n = []; iota = []
        b = lambda q: (key >> q) & 1
        for s in range(self.lat.n_sites):
            o = self.off[s]; e = self.ends[s]
            if len(e) == 2:
                nl, ni, no = b(o), b(o + 1), b(o + 2)
                NL = nl + no * (1 - ni); NR = nl + ni * (1 - no)
                if NL > 1 or NR > 1: raise Reject("site")
                fl = (NL, NR); io = 0
            else:
                l12, l2v, lv1, nl, ni, no = (b(o + i) for i in range(6))
                N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
                NL = nl + no * (1 - ni); NR = nl + ni * (1 - no)
                if N1 > 1 or N2 > 1 or NR > 1: raise Reject("site")
                if Nv != NL: raise Reject("agl_virtual")
                fl = (N1, N2, NR); io = 1 if Nv == 2 else 0
            n.append(ni + no); iota.append(io)
            for (l, _), f in zip(e, fl): seen.setdefault(l, []).append(f)
        for l in range(self.lat.n_links):
            if seen[l][0] != seen[l][1]: raise Reject("agl_link")
        if target_twoB is not None and self._twoB(n) != target_twoB: raise Reject("sector")
        k = self.basis.index.get((tuple(seen[l][0] for l in range(self.lat.n_links)), tuple(n), tuple(iota)))
        if k is None: raise Reject("unknown")
        return Decoded((int(k),), (1.0,))
    def accepts(self, keys, target_twoB=None):
        keys = np.asarray(keys, dtype=np.int64); ok = np.ones(len(keys), dtype=bool)
        b = lambda q: (keys >> q) & 1
        flux = {}; ntot = np.zeros(len(keys), dtype=np.int64)
        for s in range(self.lat.n_sites):
            o = self.off[s]; e = self.ends[s]
            if len(e) == 2:
                nl, ni, no = b(o), b(o + 1), b(o + 2)
                NL = nl + no * (1 - ni); NR = nl + ni * (1 - no)
                ok &= (NL <= 1) & (NR <= 1); fl = (NL, NR)
            else:
                l12, l2v, lv1, nl, ni, no = (b(o + i) for i in range(6))
                N1, N2, Nv = lv1 + l12, l12 + l2v, l2v + lv1
                NL = nl + no * (1 - ni); NR = nl + ni * (1 - no)
                ok &= (N1 <= 1) & (N2 <= 1) & (NR <= 1) & (Nv == NL); fl = (N1, N2, NR)
            ntot += ni + no - self.lat.n_vac(s)
            for (l, _), f in zip(e, fl):
                if l in flux: ok &= flux[l] == f
                else: flux[l] = f
        if target_twoB is not None: ok &= ntot == target_twoB
        return ok

def _s(m): return 1.0 if m < 0 else -1.0
def _bit(m): return 1 if m < 0 else 0

class TwelveCodec(_Base):
    name = "twelve"; unit = False; reasons = ("code", "sector", "gauss")
    def __init__(self, Lx):
        super().__init__(Lx); self.nl = self.lat.n_links; self.ns = self.lat.n_sites
        self.n_qubits = 3 * self.nl + 2 * self.ns; self.f0 = 3 * self.nl; self.hb = self.M.builder; self._vc = {}; self._pat = {}
    def layout(self):
        return {"n_qubits": self.n_qubits, "links": {l: {"qmp": 3 * l, "qm": 3 * l + 1, "qj": 3 * l + 2} for l in range(self.nl)},
                "sites": {s: {"modes": [self.f0 + 2 * s, self.f0 + 2 * s + 1]} for s in range(self.ns)}}
    def vertex_vector(self, s, loc):
        key = (s, loc)
        if key not in self._vc:
            T = self.hb.tensor(s, loc); keys, amps = [], []
            for idx in zip(*np.nonzero(np.abs(T) > 1e-14)):
                k, a = 0, T[idx]
                for (l, role), jj, mi in zip(self.ends[s], loc[0], idx[:-1]):
                    if jj == 0: continue
                    m = 0.5 - mi; a = a * _s(m)
                    if _bit(m): k |= 1 << (3 * l + 1 if role == "out" else 3 * l)
                c = idx[-1]
                if c >> 1: k |= 1 << (self.f0 + 2 * s)
                if c & 1: k |= 1 << (self.f0 + 2 * s + 1)
                keys.append(k); amps.append(a)
            self._vc[key] = (np.array(keys, dtype=np.int64), np.array(amps, dtype=float))
        return self._vc[key]
    def encode(self, k):
        b = self.basis.labels[k]; j2 = b[0]
        keys = np.array([sum(1 << (3 * l + 2) for l in range(self.nl) if j2[l])], dtype=np.int64); amps = np.array([1.0 + 0j])
        for s in range(self.ns):
            kk, aa = self.vertex_vector(s, self.hb.local_label(b, s))
            keys = (keys[:, None] | kk[None, :]).reshape(-1); amps = (amps[:, None] * aa[None, :]).reshape(-1)
        o = np.argsort(keys)
        return keys[o], amps[o]
    def _patterns(self, s, flux, n):
        key = (s, flux, n)
        if key not in self._pat:
            sig = tuple((f / 2, role) for f, (_, role) in zip(flux, self.ends[s]))
            pats = {}
            for io in range(len(vertex_tensors(sig, n, False))):
                kk, aa = self.vertex_vector(s, (flux, n, io))
                for kx, a in zip(kk.tolist(), aa.tolist()):
                    pats.setdefault(kx, []).append((io, a))
            mask = (1 << (self.f0 + 2 * s)) | (1 << (self.f0 + 2 * s + 1))
            for (l, role), f in zip(self.ends[s], flux):
                mask |= 1 << (3 * l + 1 if role == "out" else 3 * l)
            self._pat[key] = (mask, pats)
        return self._pat[key]
    def decode(self, key, target_twoB=None):
        key = int(key); j2 = []
        for l in range(self.nl):
            c = (key >> (3 * l)) & 7
            if c in (1, 2, 3): raise Reject("code")
            j2.append(1 if c >= 4 else 0)
        j2 = tuple(j2)
        n = tuple(((key >> (self.f0 + 2 * x)) & 1) + ((key >> (self.f0 + 2 * x + 1)) & 1) for x in range(self.ns))
        if target_twoB is not None and self._twoB(n) != target_twoB: raise Reject("sector")
        per = []
        for s in range(self.ns):
            flux = tuple(j2[l] for l, _ in self.ends[s])
            mask, pats = self._patterns(s, flux, n[s])
            opts = pats.get(key & mask)
            if not opts: raise Reject("gauss")
            per.append(opts)
        idx, ov = [], []
        for combo in itertools.product(*per):
            idx.append(self.basis.index[(j2, n, tuple(c[0] for c in combo))]); ov.append(float(np.prod([c[1] for c in combo])))
        o = np.argsort(idx)
        return Decoded(tuple(int(idx[i]) for i in o), tuple(ov[i] for i in o))
    @functools.lru_cache(maxsize=None)
    def support_count(self, twoB):
        tot = 0
        for (j2, n) in {(b[0], b[1]) for b in self.basis.labels}:
            if self._twoB(n) != twoB: continue
            p = 1
            for s in range(self.ns):
                p *= len(self._patterns(s, tuple(j2[l] for l, _ in self.ends[s]), n[s])[1])
            tot += p
        return tot

@functools.lru_cache(maxsize=None)
def get_codec(name, Lx):
    return {"twelve": TwelveCodec, "spinnet": SpinnetCodec, "lsh": LshCodec}[name](Lx)

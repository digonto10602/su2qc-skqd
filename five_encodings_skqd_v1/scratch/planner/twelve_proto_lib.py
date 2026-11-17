"""Planner prototype of the 12-qubit (Paulo) encoding on the ladder with quarks.  NOT production code.

Register (little-endian, qubit k = bit k):
  link l      -> qubits 3l (q_m'), 3l+1 (q_m), 3l+2 (q_j)     Paulo Eq. 31 codes (vendored TwelveQubit.LINK_CODE)
  site x      -> qubits 3 N_l + 2x (colour index 0 = +1/2), 3 N_l + 2x + 1 (colour index 1 = -1/2); bit = occupation
JW order = (site, colour) ascending = fermion-qubit order (skqd.fermions: psi_{x,i} = prod_{z<x} P_z psi^loc_i,
psi^loc_0 = a (x) 1, psi^loc_1 = P (x) a, Fock index c = 2 n_0 + n_1).
"""
import itertools
import numpy as np
from su2plaq.su2.algebra import PAULO_ORDER, paulo_adapter, LinkSpace
from su2plaq.encodings.twelve import TwelveQubit

LINK_CODE = TwelveQubit.LINK_CODE
_V = paulo_adapter()
_LS = LinkSpace(0.5)

def s_of_m(mcg):
    """sign factor of one CG index (m_CG = +-1/2): Paulo label m = -m_CG, s(m) = +1 for '+'."""
    return 1.0 if mcg < 0 else -1.0      # m_P = -m_CG ; s(+)=+1  -> m_CG = -1/2 gives +1

def bit_of_m(mcg):
    """Paulo bit of an index: 1 for Paulo '+', i.e. m_CG = -1/2."""
    return 1 if mcg < 0 else 0

# consistency of the two helper rules with the vendored adapter
for (j, mL, mR), c in _LS.index.items():
    if j == 0: continue
    p = int(np.nonzero(_V[:, c])[0][0])
    nm = PAULO_ORDER[p]
    assert nm == ("+" if mL < 0 else "-") + ("+" if mR < 0 else "-")
    assert abs(_V[p, c] - s_of_m(mL) * s_of_m(mR)) < 1e-15
    assert LINK_CODE[nm] == 4 + 2 * bit_of_m(mL) + bit_of_m(mR)


class Twelve:
    def __init__(self, model):
        self.M = model; self.lat = model.lat; self.basis = model.basis; self.hb = model.builder
        self.nl, self.ns = self.lat.n_links, self.lat.n_sites
        self.n_qubits = 3 * self.nl + 2 * self.ns
        self.f0 = 3 * self.nl
        self.ends = self.lat.ends()
        self._vcache = {}

    def qj(self, l): return 3 * l + 2
    def qm(self, l): return 3 * l + 1      # left (start-site) index
    def qmp(self, l): return 3 * l         # right (end-site) index
    def qf(self, x, i): return self.f0 + 2 * x + i

    def vertex_vector(self, s, loc):
        """Sparse local vector of vertex s for the local label loc = (flux tuple, n, iota):
        (keys: int array of bit patterns on the vertex's own qubits (global positions), amps)."""
        key = (s, loc)
        if key in self._vcache: return self._vcache[key]
        T = self.hb.tensor(s, loc)
        keys, amps = [], []
        for idx in zip(*np.nonzero(np.abs(T) > 1e-14)):
            k, a = 0, T[idx]
            for (l, role), jj, mi in zip(self.ends[s], loc[0], idx[:-1]):
                if jj == 0: continue
                m = 0.5 - mi                              # m_values(1/2) = [+1/2, -1/2]
                a = a * s_of_m(m)
                if bit_of_m(m): k |= 1 << (self.qm(l) if role == "out" else self.qmp(l))
            c = idx[-1]
            if c >> 1: k |= 1 << self.qf(s, 0)
            if c & 1: k |= 1 << self.qf(s, 1)
            keys.append(k); amps.append(a)
        out = (np.array(keys, dtype=np.int64), np.array(amps, dtype=float))
        self._vcache[key] = out
        return out

    def factors(self, b):
        j2, n, iota = b
        base = sum(1 << self.qj(l) for l in range(self.nl) if j2[l])
        return base, [self.vertex_vector(s, self.hb.local_label(b, s)) for s in range(self.ns)]

    def support_size(self, b):
        _, fac = self.factors(b)
        return int(np.prod([len(k) for k, _ in fac]))

    def vector(self, b):
        base, fac = self.factors(b)
        keys = np.array([base], dtype=np.int64); amps = np.array([1.0])
        for k, a in fac:
            keys = (keys[:, None] | k[None, :]).reshape(-1)
            amps = (amps[:, None] * a[None, :]).reshape(-1)
        return keys, amps

    # ---------------- decoding of one measured string
    def decode(self, key, target_twoB=None):
        """Returns (list of basis indices with non-zero overlap, list of overlaps) or (None, reason)."""
        j2 = []
        for l in range(self.nl):
            c = (key >> (3 * l)) & 7
            if c in (1, 2, 3): return None, "code"
            j2.append(1 if c >= 4 else 0)
        j2 = tuple(j2)
        n = tuple(((key >> self.qf(x, 0)) & 1) + ((key >> self.qf(x, 1)) & 1) for x in range(self.ns))
        if target_twoB is not None and sum(n[s] - self.lat.n_vac(s) for s in range(self.ns)) != target_twoB:
            return None, "sector"
        from skqd.vertex import vertex_tensors
        per_vertex = []
        for s in range(self.ns):
            flux = tuple(j2[l] for l, _ in self.ends[s])
            sig = tuple((f / 2, role) for f, (_, role) in zip(flux, self.ends[s]))
            k = len(vertex_tensors(sig, n[s], False))
            if k == 0: return None, "gauss"
            mask = 0
            for (l, role), f in zip(self.ends[s], flux):
                mask |= 1 << (self.qm(l) if role == "out" else self.qmp(l))
            mask |= (1 << self.qf(s, 0)) | (1 << self.qf(s, 1))
            loc = key & mask
            opts = []
            for io in range(k):
                kk, aa = self.vertex_vector(s, (flux, n[s], io))
                hit = np.nonzero(kk == loc)[0]
                if len(hit): opts.append((io, float(aa[hit[0]])))
            if not opts: return None, "gauss"
            per_vertex.append(opts)
        idxs, ovs = [], []
        for combo in itertools.product(*per_vertex):
            io = tuple(c[0] for c in combo)
            idxs.append(self.basis.index[(j2, n, io)]); ovs.append(float(np.prod([c[1] for c in combo])))
        return idxs, ovs


# ---------------- qubit-level operators acting on sparse vectors (keys, amps)
def _coalesce(keys, amps):
    if len(keys) == 0: return keys, amps
    o = np.argsort(keys, kind="stable"); keys, amps = keys[o], amps[o]
    u, start = np.unique(keys, return_index=True)
    a = np.add.reduceat(amps, start)
    nz = np.abs(a) > 1e-15
    return u[nz], a[nz]

def _parity_below(keys, f0, mu):
    """(-1)^(number of occupied fermion modes with index < mu); modes are bits f0 .. ."""
    mask = ((1 << mu) - 1) << f0
    x = keys & mask
    par = np.zeros(len(keys), dtype=np.int64)
    while np.any(x):
        par ^= x & 1; x = x >> 1
    return 1.0 - 2.0 * par

def apply_a(keys, amps, f0, mu, dagger):
    bit = 1 << (f0 + mu)
    occ = (keys & bit) != 0
    sel = ~occ if dagger else occ
    k, a = keys[sel], amps[sel]
    a = a * _parity_below(k, f0, mu)
    return k ^ bit, a

def apply_link_U(keys, amps, T, l, a, b, dagger=False):
    """Paulo link operator U~_ab (colour indices 0 = '+', 1 = '-') on link l, Paulo Eq. 28:
       U_ab |0> = (1/sqrt2) s(a) s(b) |abar bbar>,  U_ab |a b> = (1/sqrt2) |0>.   dagger: the adjoint."""
    r = 1 / np.sqrt(2)
    s = (1.0, -1.0)
    code = (keys >> (3 * l)) & 7
    clear = keys & ~(7 << (3 * l))
    lab = lambda x, y: 4 + 2 * (1 - x) + (1 - y)        # code of Paulo |x y> with 0 = '+': bits q_j q_m q_m'
    outk, outa = [], []
    if not dagger:
        sel = code == 0                                  # |0> -> |abar bbar>
        outk.append(clear[sel] | (lab(1 - a, 1 - b) << (3 * l))); outa.append(amps[sel] * r * s[a] * s[b])
        sel = code == lab(a, b)                          # |a b> -> |0>
        outk.append(clear[sel]); outa.append(amps[sel] * r)
    else:
        sel = code == lab(1 - a, 1 - b)                  # |abar bbar> -> |0>
        outk.append(clear[sel]); outa.append(amps[sel] * r * s[a] * s[b])
        sel = code == 0                                  # |0> -> |a b>
        outk.append(clear[sel] | (lab(a, b) << (3 * l))); outa.append(amps[sel] * r)
    return np.concatenate(outk), np.concatenate(outa)

def apply_hop(T, l, keys, amps):
    """H_hop,l = -(eta/2) sum_ab psi^dag_{x,a} U_ab(l) psi_{y,b} + h.c. on a sparse vector."""
    x, y, _ = T.lat.links[l]
    eta = T.lat.eta(l)
    ok, oa = [], []
    amps = amps.astype(complex)
    for a in range(2):
        for b in range(2):
            k1, a1 = apply_a(keys, amps, T.f0, 2 * y + b, False)
            k1, a1 = apply_link_U(k1, a1, T, l, a, b)
            k1, a1 = apply_a(k1, a1, T.f0, 2 * x + a, True)
            ok.append(k1); oa.append(-0.5 * eta * a1)
            k2, a2 = apply_a(keys, amps, T.f0, 2 * x + a, False)
            k2, a2 = apply_link_U(k2, a2, T, l, a, b, dagger=True)
            k2, a2 = apply_a(k2, a2, T.f0, 2 * y + b, True)
            ok.append(k2); oa.append(-0.5 * np.conj(eta) * a2)
    return _coalesce(np.concatenate(ok), np.concatenate(oa))

def apply_plaq(T, P, keys, amps):
    """(W_P + W_P^dag), W = sum U_ij(b) U_jk(r) U_lk(t)^dag U_il(l)^dag."""
    pl = T.lat.plaquettes[P]
    ok, oa = [], []
    amps = amps.astype(complex)
    for dag in (False, True):
        for i, j, k, l_ in itertools.product(range(2), repeat=4):
            kk, aa = keys, amps
            seq = [(pl["l"], i, l_, True), (pl["t"], l_, k, True), (pl["r"], j, k, False), (pl["b"], i, j, False)]
            for (lnk, a, b, dg) in seq:
                kk, aa = apply_link_U(kk, aa, T, lnk, a, b, dagger=(dg != dag))
            ok.append(kk); oa.append(aa)
    return _coalesce(np.concatenate(ok), np.concatenate(oa))

def overlap(k1, a1, k2, a2):
    i = np.intersect1d(k1, k2, return_indices=True)
    return np.sum(np.conj(a1[i[1]]) * a2[i[2]])

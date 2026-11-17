"""Independent qubit-level reference operators of the 12-qubit (Paulo) ladder encoding (plan prompts/002 section 3.1;
docs/METHODS.md section 4).  Used by the locked tests only; written from the definitions, not from `fenc`.

Register (qubit k = bit k):
    link l  : q_m' = 3l (right / end-site index), q_m = 3l+1 (left / start-site index), q_j = 3l+2
              Paulo Eq. 31 codes (bits q_j q_m q_m'): |0> 000, |++> 111, |+-> 110, |-+> 101, |--> 100; 001, 010, 011 invalid
    site x  : mode (x, 0) [colour index 0 = '+'] at 3 N_l + 2x, mode (x, 1) at 3 N_l + 2x + 1; bit = occupation
Jordan-Wigner order = mode index 2x + i ascending (skqd.fermions: psi_{x,i} = prod_{z<x} P_z psi^loc_i,
psi^loc_0 = a (x) 1, psi^loc_1 = P (x) a).
Link operator in Paulo's basis (notes Eq. 28; su2plaq.su2.algebra.paulo_U):
    U_ab |0> = (1/sqrt2) s(a) s(b) |abar bbar>,   U_ab |a b> = (1/sqrt2) |0>,   s(+) = +1, s(-) = -1, colour 0 = '+'.
"""
import itertools

import numpy as np


def _coalesce(keys, amps):
    if len(keys) == 0:
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.complex128)
    o = np.argsort(keys, kind="stable")
    keys, amps = keys[o], amps[o]
    u, start = np.unique(keys, return_index=True)
    return u, np.add.reduceat(amps, start)


def _parity_below(keys, f0, mu):
    x = (keys >> f0) & ((1 << mu) - 1)
    par = np.zeros(len(keys), dtype=np.int64)
    while np.any(x):
        par ^= x & 1
        x = x >> 1
    return 1.0 - 2.0 * par


def apply_mode(keys, amps, f0, mu, dagger):
    """a_mu or a_mu^dagger with the Jordan-Wigner sign of the modes below mu."""
    bit = np.int64(1) << (f0 + mu)
    occ = (keys & bit) != 0
    sel = ~occ if dagger else occ
    k, a = keys[sel], amps[sel]
    return k ^ bit, a * _parity_below(k, f0, mu)


def apply_link_U(keys, amps, l, a, b, dagger=False):
    r = 1.0 / np.sqrt(2.0)
    s = (1.0, -1.0)
    code = (keys >> (3 * l)) & 7
    clear = keys & ~(np.int64(7) << (3 * l))
    lab = lambda x, y: 4 + 2 * (1 - x) + (1 - y)        # 3-bit code of Paulo |x y>, 0 = '+'
    ok, oa = [], []
    if not dagger:
        sel = code == 0
        ok.append(clear[sel] | (np.int64(lab(1 - a, 1 - b)) << (3 * l))); oa.append(amps[sel] * r * s[a] * s[b])
        sel = code == lab(a, b)
        ok.append(clear[sel]); oa.append(amps[sel] * r)
    else:
        sel = code == lab(1 - a, 1 - b)
        ok.append(clear[sel]); oa.append(amps[sel] * r * s[a] * s[b])
        sel = code == 0
        ok.append(clear[sel] | (np.int64(lab(a, b)) << (3 * l))); oa.append(amps[sel] * r)
    return np.concatenate(ok), np.concatenate(oa)


def apply_hop(lat, l, keys, amps):
    """H_hop,l = -(eta_l / 2) sum_ab psi^dag_{x,a} U_ab(l) psi_{y,b} + h.c."""
    f0 = 3 * lat.n_links
    x, y, _ = lat.links[l]
    eta = lat.eta(l)
    keys = np.asarray(keys, dtype=np.int64); amps = np.asarray(amps, dtype=np.complex128)
    ok, oa = [], []
    for a in range(2):
        for b in range(2):
            k1, a1 = apply_mode(keys, amps, f0, 2 * y + b, False)
            k1, a1 = apply_link_U(k1, a1, l, a, b)
            k1, a1 = apply_mode(k1, a1, f0, 2 * x + a, True)
            ok.append(k1); oa.append(-0.5 * eta * a1)
            k2, a2 = apply_mode(keys, amps, f0, 2 * x + a, False)
            k2, a2 = apply_link_U(k2, a2, l, a, b, dagger=True)
            k2, a2 = apply_mode(k2, a2, f0, 2 * y + b, True)
            ok.append(k2); oa.append(-0.5 * np.conj(eta) * a2)
    return _coalesce(np.concatenate(ok), np.concatenate(oa))


def apply_plaq(lat, P, keys, amps):
    """W_P + W_P^dag,  W_P = sum_{ijkl} U_ij(b) U_jk(r) U_lk(t)^dag U_il(l)^dag."""
    pl = lat.plaquettes[P]
    keys = np.asarray(keys, dtype=np.int64); amps = np.asarray(amps, dtype=np.complex128)
    ok, oa = [], []
    for dag in (False, True):
        for i, j, k, l_ in itertools.product(range(2), repeat=4):
            kk, aa = keys, amps
            for (lnk, a, b, dg) in ((pl["l"], i, l_, True), (pl["t"], l_, k, True), (pl["r"], j, k, False), (pl["b"], i, j, False)):
                kk, aa = apply_link_U(kk, aa, lnk, a, b, dagger=(dg != dag))
            ok.append(kk); oa.append(aa)
    return _coalesce(np.concatenate(ok), np.concatenate(oa))


def mass_diag(lat, keys):
    f0 = 3 * lat.n_links
    out = np.zeros(len(keys))
    for x in range(lat.n_sites):
        sgn = 1.0 if lat.parity(x) == 0 else -1.0
        out += sgn * (((keys >> (f0 + 2 * x)) & 1) + ((keys >> (f0 + 2 * x + 1)) & 1))
    return out


def electric_diag(lat, keys):
    out = np.zeros(len(keys))
    for l in range(lat.n_links):
        out += 0.75 * ((keys >> (3 * l + 2)) & 1)
    return out


def gauss_z(lat, keys):
    """G^z_x on every component, shape (n_sites, len(keys)):  out ends contribute L^z = -m_L(CG) = +m(Paulo),
    in ends R^z = +m_R(CG) = -m'(Paulo), matter Q^z = (n_0 - n_1)/2;  Paulo bit 1 = '+' = +1/2."""
    f0 = 3 * lat.n_links
    ends = lat.ends()
    out = np.zeros((lat.n_sites, len(keys)))
    for x in range(lat.n_sites):
        for l, role in ends[x]:
            j = (keys >> (3 * l + 2)) & 1
            if role == "out":
                out[x] += j * (((keys >> (3 * l + 1)) & 1) - 0.5)
            else:
                out[x] -= j * (((keys >> (3 * l)) & 1) - 0.5)
        out[x] += 0.5 * (((keys >> (f0 + 2 * x)) & 1) - ((keys >> (f0 + 2 * x + 1)) & 1))
    return out


def sparse_diff_norm(k1, a1, k2, a2):
    k, a = _coalesce(np.concatenate([k1, k2]), np.concatenate([np.asarray(a1, dtype=np.complex128), -np.asarray(a2, dtype=np.complex128)]))
    return float(np.sqrt(np.sum(np.abs(a) ** 2)))

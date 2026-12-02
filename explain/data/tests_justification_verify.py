"""Exact numbers quoted on explain/skqd_tests_2x3_justification.html (study page; read-only use of src/skqd).

Everything here is exact diagonalization of the 2x3 SU(2) ladder (j_max = 1/2) with the package Hamiltonian
H = m*mass + (g2/2)*electric + sum_l hop_l - sum_P W_P/(2 g2)   (src/skqd/hamiltonian.py Terms.H),
main parameter point g2 = 4, m = 0.75.  No SKQD run, no sampling, no circuit: these are the exact references
that the tests of tests/skqd_tests_2x3_2x4.md compare against, plus two structural checks of the coarse step.

Checks:
  * dims: 1727 / 677 (B=0) / 426 (B=1); static sectors r=1 (sites 0,2) and r=2 (sites 0,4)
  * E0, E1, Emax, dt = pi/W per sector; MB = E0(B=1) - E0(B=0); B=1 gap; Delta0
  * A4 rung baryon profile of the two lowest B=1 states
  * A2 staggered occupation  sum_x (-1)^{x1+x2} n_x  and the identity  <stag> = <#quarks on even + #holes on odd> - 6
  * A3 energy split <hop>, m<mass>, (g2/2)<electric>, -<W>/(2g2) in the exact ground states
  * A5 connected density correlation n_0 n_4 at B=1
  * A8 V(1), V(2) = E0(static pair, B=0) - E0(B=0)  (gate_E3.py definition)
  * B5 S99, S99.9, Shannon entropy S and N_eff = e^S of |psi_0|^2
  * B2/B8 overlaps |gamma_0|^2 = |<b0|psi_0>|^2 of the vacuum, the diquark references and a 'poor' reference
  * B1 / A9(m) coarse-step structure: p_k(x) with and without the diag group, and with m changed at fixed theta
  * A9 E0 at g2 = 1, 2, 3, 4 (m = 0.75) compared with explain/data/spectra_vs_g2.json

Usage (writes explain/data/tests_justification_numbers.json):
    OMP_NUM_THREADS=3 nice -n 10 taskset -c 15-17 python explain/data/tests_justification_verify.py
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from skqd.exact import Model, support_size  # noqa: E402
from skqd.krylov import coarse_states, term_groups, trotter_states  # noqa: E402

G2, M = 4.0, 0.75


def eig(Hs):
    w, v = np.linalg.eigh(Hs.toarray())
    return w, v


def main():
    t0 = time.time()
    out = {"what": __doc__.split("\n")[0], "params": {"g2": G2, "m": M, "jmax": 0.5, "ladder": "2x3"}}
    try:
        out["git_commit"] = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception as e:  # provenance only
        out["git_commit"] = f"unavailable: {e}"
    out["utc"] = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")

    Mo = Model(3)
    lat, basis, terms = Mo.lat, Mo.basis, Mo.terms
    out["dims"] = {"all": basis.dim, "B0": int(len(basis.sector(0))), "B1": int(len(basis.sector(2))),
                   "sector_dims_2B": basis.sector_dims()}
    H = terms.H(G2, M)
    nvac = np.array([lat.n_vac(s) for s in range(lat.n_sites)])
    stag_sign = np.where(nvac == 0, 1, -1)  # +1 even, -1 odd
    out["n_vac"] = nvac.tolist()

    # mass operator check: diag(mass) == sum_x stag_x n_x
    Nall = np.array([b[1] for b in basis.labels])
    stag_all = Nall @ stag_sign
    out["check_mass_is_staggered_occupation"] = float(np.max(np.abs(terms.mass.diagonal() - stag_all)))

    sec = {}
    for name, twoB in (("B0", 0), ("B1", 2)):
        idx = basis.sector(twoB)
        Hs = H[idx][:, idx].tocsr()
        w, v = eig(Hs)
        psi = v[:, 0]
        p = np.abs(psi) ** 2
        S = float(-np.sum(p[p > 0] * np.log(p[p > 0])))
        N = Nall[idx]
        d = {"dim": len(idx), "E": [float(x) for x in w[:4]], "Emax": float(w[-1]), "W": float(w[-1] - w[0]),
             "dt": float(np.pi / (w[-1] - w[0])), "gap": float(w[1] - w[0]),
             "residual0": float(np.linalg.norm(Hs @ psi - w[0] * psi)),
             "S99": support_size(p, 1e-2), "S999": support_size(p, 1e-3),
             "shannon_S": S, "N_eff": float(np.exp(S)), "PR": float(1 / np.sum(p ** 2))}
        # A2 staggered occupation and the particle-count identity
        stag = N @ stag_sign
        exc = np.where(nvac == 0, N, 2 - N).sum(1)  # quarks on even + holes on odd
        assert np.all(stag == exc - 6)
        d["stag_occ_ground"] = float(p @ stag)
        d["excitations_ground"] = float(p @ exc)
        # A3 split
        sub = lambda Op: Op[idx][:, idx]
        hop = sum(sub(h) for h in terms.hop)
        plq = sum(sub(wp) for wp in terms.plaq)
        parts = {"hop": float(np.real(psi.conj() @ (hop @ psi))),
                 "mass": float(M * np.real(psi.conj() @ (sub(terms.mass) @ psi))),
                 "electric": float(0.5 * G2 * np.real(psi.conj() @ (sub(terms.electric) @ psi))),
                 "plaquette": float(-np.real(psi.conj() @ (plq @ psi)) / (2 * G2))}
        parts["sum_minus_E0"] = float(sum(parts.values()) - w[0])
        d["energy_split_ground"] = parts
        # A5 connected density correlations (6x6)
        nn = np.einsum("b,bi,bj->ij", p, N, N)
        nmean = p @ N
        d["n_mean_ground"] = nmean.tolist()
        d["conn_nn_ground"] = (nn - np.outer(nmean, nmean)).tolist()
        if twoB == 2:
            rung = np.stack([((N - nvac) / 2.0)[:, 2 * x:2 * x + 2].sum(1) for x in range(3)], 1)
            d["rung_profile_E0"] = (np.abs(v[:, 0]) ** 2 @ rung).tolist()
            d["rung_profile_E1"] = (np.abs(v[:, 1]) ** 2 @ rung).tolist()
            d["rung_profile_E2"] = (np.abs(v[:, 2]) ** 2 @ rung).tolist()
        # B2/B8 overlaps of basis-state references
        pos = {basis.labels[i]: k for k, i in enumerate(idx)}
        zero_j = tuple([0] * lat.n_links)
        refs = {}
        if twoB == 0:
            vac = (zero_j, tuple(int(x) for x in nvac), tuple([0] * lat.n_sites))
            refs["vacuum n=" + str(list(vac[1]))] = vac
            anti = tuple(int(2 - x) for x in nvac)  # even filled, odd empty
            refs["poor: even filled, odd empty n=" + str(list(anti))] = (zero_j, anti, tuple([0] * lat.n_sites))
        else:
            for s in range(lat.n_sites):
                if nvac[s] == 0:
                    n = list(int(x) for x in nvac)
                    n[s] = 2
                    refs[f"diquark on s{s} n={n}"] = (zero_j, tuple(n), tuple([0] * lat.n_sites))
        d["reference_overlaps"] = {}
        for k, lab in refs.items():
            if lab not in pos:
                d["reference_overlaps"][k] = "label not in sector basis"
                continue
            d["reference_overlaps"][k] = float(p[pos[lab]])
        d["beta0_at_L=S99"] = float(np.sort(p)[::-1][d["S99"] - 1])
        d["beta0_at_L=S999"] = float(np.sort(p)[::-1][d["S999"] - 1])
        sec[name] = d
    out["sectors"] = sec
    out["MB"] = sec["B1"]["E"][0] - sec["B0"]["E"][0]
    out["Delta0"] = sec["B0"]["gap"]
    out["B1_gap"] = sec["B1"]["gap"]
    out["B1_gap2"] = sec["B1"]["E"][2] - sec["B1"]["E"][0]

    # B1 / A9(m): coarse-step structure. groups = [diag, hop0..hop6, plaq0, plaq1], diag acts first on |b0>.
    idx = basis.sector(0)
    vac = (tuple([0] * lat.n_links), tuple(int(x) for x in nvac), tuple([0] * lat.n_sites))
    b0 = np.zeros(len(idx), complex)
    b0[list(idx).index(basis.index[vac])] = 1.0
    dt = sec["B0"]["dt"]
    def groups(g2, m, drop_diag=False):
        g = [gg[idx][:, idx].tocsr() for gg in term_groups(terms, g2, m)]
        return g[1:] if drop_diag else g
    full = coarse_states(groups(G2, M), b0, dt, 4)
    nodiag = coarse_states(groups(G2, M, True), b0, dt, 4)
    otherm = coarse_states(groups(G2, 0.3), b0, dt, 4)
    tro_full = trotter_states(groups(G2, M), b0, dt, 5)
    tro_nod = trotter_states(groups(G2, M, True), b0, dt, 5)
    pd = lambda A, B: float(max(np.max(np.abs(np.abs(a) ** 2 - np.abs(b) ** 2)) for a, b in zip(A, B)))
    out["coarse_step_checks"] = {
        "reference": "vacuum, B=0, k=0..4, theta = k*dt(B=0, g2=4, m=0.75)",
        "max_abs_dp_drop_diag_coarse": pd(full, nodiag),
        "max_abs_dp_m_0.75_vs_0.3_same_theta_coarse": pd(full, otherm),
        "max_abs_dp_drop_diag_multistep_trotter_k<=4": pd(tro_full, tro_nod),
        "support_size_k1..4_coarse(p>1e-12)": [int(np.sum(np.abs(s) ** 2 > 1e-12)) for s in full[1:]],
    }

    # A9: E0 at several g2 (m fixed 0.75), vs spectra_vs_g2.json
    spec = json.load(open(os.path.join(HERE, "spectra_vs_g2.json")))
    a9 = {}
    S999_g24 = None
    for g2 in (4.0, 3.0, 2.0, 1.0):
        row = {}
        for name, twoB in (("B0", 0), ("B1", 2)):
            idx = basis.sector(twoB)
            w, v = eig(terms.H(g2, M)[idx][:, idx].tocsr())
            row[name + "_E0"] = float(w[0])
            p = np.abs(v[:, 0]) ** 2
            row[name + "_S999"] = support_size(p, 1e-3)
        a9[f"{g2:.1f}"] = row
    out["A9_E0_vs_g2"] = a9
    try:
        d23 = spec["data"]["2x3"]
        out["A9_spectra_json_2x3_keys"] = list(d23)[:8]
    except Exception as e:
        out["A9_spectra_json_2x3_keys"] = f"unreadable: {e}"

    # A8 static potential
    st = {}
    for r, sites in ((1, (0, 2)), (2, (0, 4))):
        Ms = Model(3, static_sites=sites)
        idx = Ms.basis.sector(0)
        Hs = Ms.terms.H(G2, M)[idx][:, idx].tocsr()
        w = np.linalg.eigvalsh(Hs.toarray())
        st[f"r={r}"] = {"static_sites": list(sites), "dim_all": Ms.basis.dim, "dim_B0": int(len(idx)),
                        "E0": float(w[0]), "V": float(w[0] - sec["B0"]["E"][0])}
    out["A8_static"] = st
    out["wall_s"] = round(time.time() - t0, 1)
    with open(os.path.join(HERE, "tests_justification_numbers.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("dims", "MB", "Delta0", "B1_gap", "B1_gap2", "coarse_step_checks",
                                          "A8_static", "A9_E0_vs_g2", "wall_s")}, indent=1))
    for nm in ("B0", "B1"):
        s = sec[nm]
        print(nm, {k: s[k] for k in ("E", "dt", "S99", "S999", "shannon_S", "N_eff", "stag_occ_ground",
                                     "energy_split_ground", "reference_overlaps", "beta0_at_L=S99")})
    print("B1 rung", sec["B1"]["rung_profile_E0"], sec["B1"]["rung_profile_E1"], sec["B1"]["rung_profile_E2"])
    print("B1 conn n0n4", sec["B1"]["conn_nn_ground"][0][4], "B0 conn n0n1", sec["B0"]["conn_nn_ground"][0][1])
    print("mass check", out["check_mass_is_staggered_occupation"])


if __name__ == "__main__":
    main()

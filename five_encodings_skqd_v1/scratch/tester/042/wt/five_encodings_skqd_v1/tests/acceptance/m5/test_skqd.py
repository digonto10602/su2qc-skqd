"""M5 -- noiseless sample-based Krylov quantum diagonalization (SKQD) in the three encodings, plan prompts/003
section 5 (M5), METHODS section 11.

Interface under test (plan 003 section 4.2, module `fenc.skqd_run`):
    circuit_rng(seed, shots, c) -> numpy.random.Generator          = numpy.random.default_rng([seed, shots, c])
    sample(name, Lx, psi, shots, rng) -> {bit string (int): count}
        psi: normalised vector in the label basis (ValueError if | ||psi||^2 - 1 | > 1e-9).  The FIRST use of `rng` is
        draws = rng.multinomial(shots, |psi|^2 / sum) over the labels in index order (= skqd.krylov.sample_counts).
        Unit codecs (spinnet, lsh): the codeword of every drawn label.  twelve: the class counts n_C = sum_{b in C}
        draws[b], C = (fluxes, occupations), are kept; inside each class the strings are drawn with |A(s)|^2 / w_C,
        A(s) = sum_{b in C} psi_b <s|enc(b)>  (two-stage exact string sampling).
    subspace(name, Lx, counts, twoB, refs) -> (indices: ascending int64 array, info)
        indices = (labels decoded from the strings with codec.decode(key, twoB); twelve: every label with non-zero
        overlap) united with `refs`;  info = {"shots", "accepted", "rejected": {reason: shots}, "strings"}.
    solve(Lx, g2, twoB, indices, m=None) -> dict      projected diagonalisation + certification + support metrics
        keys ER, E0, E1, error (= ER - E0), size, dim, recall, captured_weight, false_positives, exact_support_size, rH,
        weinstein [ER - rH, ER], variational_ok, weinstein_contains_E0, gap_assumption_holds, indices_sha256
        (sha256 of the ascending indices as little-endian int64); ValueError for an index outside the sector.
    run_cell(name, Lx, g2, twoB, shots, seed, m=None, keep=False) -> dict
        circuits c = 4 i + (k - 1) for reference i (order of skqd.krylov.references) and coarse step k = 1..4; state c is
        sampled with circuit_rng(seed, shots, c); the counts of all circuits are merged, then subspace, then solve.
        Adds name, Lx, g2, m, twoB, shots, seed, n_circuits, shots_total, accepted, rejected, strings; with keep=True
        also "indices".  Without keep the dict is JSON-serialisable.
Tolerances: plan 003 section 7 (T12-T16).
"""
import hashlib
import json

import numpy as np
import pytest

from conftest import (ENCODINGS, POINTS, TOL_EXACT, exact_reference, fenc, hamiltonian, sector_spectrum, skqd_model,
                      string_probabilities)

G2, MASS = POINTS[0]
SEEDS = tuple(range(20261116, 20261121))
N_CIRCUITS = {2: {0: 20, 2: 8}, 3: {0: 32, 2: 12}, 4: {0: 44, 2: 16}}


def _run():
    return fenc("skqd_run")


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def _states(Lx, g2, twoB):
    """(refs, [state of circuit c]) from skqd.krylov directly: c = 4 i + (k - 1), state = apply_groups(e_ref_i, k dt)."""
    from skqd.krylov import apply_groups, basis_vector, references, term_groups
    M = skqd_model(Lx)
    dt = float(exact_reference(Lx, g2, twoB).dt)
    groups = term_groups(M.terms, g2, dict(POINTS)[g2])
    refs = [int(r) for r in references(M.basis, twoB)]
    return refs, [apply_groups(groups, basis_vector(M.basis.dim, r), k * dt) for r in refs for k in (1, 2, 3, 4)]


def _random_state(Lx, twoB, seed):
    M = skqd_model(Lx)
    idx = np.asarray(M.basis.sector(twoB))
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(len(idx)) + 1j * rng.standard_normal(len(idx))
    psi = np.zeros(M.basis.dim, dtype=complex)
    psi[idx] = v / np.linalg.norm(v)
    return psi


def _class_of_string(codec, key):
    """(fluxes, occupations) read from a 12-qubit string through the layout only."""
    lay = codec.layout()
    j2 = tuple((key >> lay["links"][l]["qj"]) & 1 for l in sorted(lay["links"]))
    n = tuple(sum((key >> q) & 1 for q in lay["sites"][s]["modes"]) for s in sorted(lay["sites"]))
    return j2, n


def _sha(indices):
    return hashlib.sha256(np.asarray(sorted(int(i) for i in indices), dtype="<i8").tobytes()).hexdigest()


# ------------------------------------------------------------------------------------------------ sampling
@pytest.mark.parametrize("name", ("spinnet", "lsh"))
@pytest.mark.parametrize("Lx", (2, 3))
def test_M5_U1_unit_sampler_is_the_package_sampler(name, Lx):
    """Unit codecs: sample() is skqd.krylov.sample_counts through the codec -- same generator, same draws, exactly."""
    from skqd.krylov import sample_counts
    codec = _codec(name, Lx)
    _, states = _states(Lx, G2, 0)
    for psi, shots, seed in ((states[1], 1000, 5), (states[-1], 37, 6), (_random_state(Lx, 2, 7), 2000, 8)):
        got = _run().sample(name, Lx, psi, shots, np.random.default_rng(seed))
        want = sample_counts(psi, shots, np.random.default_rng(seed))
        assert sum(got.values()) == shots
        dec = {}
        for key, n in got.items():
            d = codec.decode(int(key))
            assert len(d.indices) == 1
            dec[int(d.indices[0])] = dec.get(int(d.indices[0]), 0) + int(n)
        assert dec == {int(k): int(v) for k, v in want.items()}


@pytest.mark.parametrize("name", ENCODINGS)
def test_M5_U2_sampler_input_checks(name):
    """A state that is not normalised is refused; zero shots give no counts; keys and counts are Python/NumPy ints."""
    psi = _random_state(2, 0, 11)
    with pytest.raises(ValueError):
        _run().sample(name, 2, 1.01 * psi, 10, np.random.default_rng(1))
    assert _run().sample(name, 2, psi, 0, np.random.default_rng(1)) == {}
    got = _run().sample(name, 2, psi, 50, np.random.default_rng(1))
    assert sum(got.values()) == 50 and all(int(k) == k and int(v) == v and v > 0 for k, v in got.items())
    assert all(0 <= int(k) < 2 ** _codec(name, 2).n_qubits for k in got)


@pytest.mark.parametrize("Lx,shots", [(2, 500), (3, 5000), pytest.param(4, 3000, marks=pytest.mark.slow)])
def test_M5_T1_twelve_class_counts_are_the_label_draw(Lx, shots):
    """12-qubit encoding: the number of sampled strings in each class (fluxes, occupations) equals the number of labels
    of that class in skqd.krylov.sample_counts with the same generator -- exactly (the class is sampled by the label
    draw; sum_{s in C} p(s) = sum_{b in C} |psi_b|^2, R001 section a.5)."""
    from skqd.krylov import sample_counts
    codec = _codec("twelve", Lx); M = skqd_model(Lx)
    _, states = _states(Lx, G2, 0)
    for psi, seed in ((states[2], 21), (states[-1], 22)):
        got = _run().sample("twelve", Lx, psi, shots, np.random.default_rng(seed))
        want = sample_counts(psi, shots, np.random.default_rng(seed))
        a, b = {}, {}
        for key, n in got.items():
            c = _class_of_string(codec, int(key))
            a[c] = a.get(c, 0) + int(n)
        for k, n in want.items():
            c = M.basis.labels[int(k)][:2]
            b[c] = b.get(c, 0) + int(n)
        assert a == b


def _chi2(counts, probs, shots, min_expected=20.0):
    """Pearson statistic of `counts` against the distribution `probs` (dict key -> p), bins with expected count below
    `min_expected` pooled into one; returns (statistic, degrees of freedom)."""
    keys = list(probs)
    p = np.array([probs[k] for k in keys])
    o = np.array([counts.get(k, 0) for k in keys], dtype=float)
    e = shots * p
    big = e >= min_expected
    obs = list(o[big]); exp = list(e[big])
    if (~big).any():
        obs.append(o[~big].sum()); exp.append(e[~big].sum())
    obs, exp = np.array(obs), np.array(exp)
    keep = exp > 0
    return float(np.sum((obs[keep] - exp[keep]) ** 2 / exp[keep])), int(keep.sum() - 1)


@pytest.mark.parametrize("Lx,shots", [(2, 200_000), (3, 1_000_000)])
def test_M5_T2_twelve_string_distribution(Lx, shots):
    """12-qubit encoding: sampled strings follow p(s) = |<s|psi>|^2 = |sum_b psi_b <s|enc(b)>|^2 (computed here from
    codec.encode alone).  (i) no string outside the support; (ii) Pearson chi-square below the 1 - 1e-9 quantile;
    (iii) at 2x3, where vertices with two intertwiners exist, the same sample REJECTS the incoherent distribution
    sum_b |psi_b|^2 |<s|enc(b)>|^2: its statistic is at least twice that quantile (prototype: 3.9 times; the sampler adds
    amplitudes, not probabilities)."""
    from scipy.stats import chi2
    codec = _codec("twelve", Lx); M = skqd_model(Lx)
    psi = _random_state(Lx, 0, 31 + Lx)
    probs = string_probabilities(codec, psi)
    assert abs(sum(probs.values()) - 1.0) <= 1e-12
    got = _run().sample("twelve", Lx, psi, shots, np.random.default_rng(41 + Lx))
    got = {int(k): int(v) for k, v in got.items()}
    assert sum(got.values()) == shots
    assert all(probs.get(k, 0.0) > 1e-14 for k in got), "sampled a string outside the support of the state"
    stat, dof = _chi2(got, probs, shots)
    assert dof >= 50
    assert stat <= chi2.isf(1e-9, dof), f"chi2 {stat:.1f} for {dof} degrees of freedom"
    if Lx == 3:
        inc = {}
        for b in np.nonzero(np.abs(psi) > 0)[0]:
            keys, amps = codec.encode(int(b))
            w = abs(psi[b]) ** 2
            for k, a in zip(np.asarray(keys).tolist(), np.asarray(amps).tolist()):
                inc[k] = inc.get(k, 0.0) + w * abs(a) ** 2
        stat_inc, dof_inc = _chi2(got, inc, shots)
        assert stat_inc >= 2 * chi2.isf(1e-9, dof_inc)


# ------------------------------------------------------------------------------------------------ subspace
def _overlap_map(codec, sector):
    """{string: set of labels with non-zero overlap} from codec.encode of every label of the sector."""
    out = {}
    for b in sector:
        keys, amps = codec.encode(int(b))
        for k, a in zip(np.asarray(keys).tolist(), np.asarray(amps).tolist()):
            if abs(a) > 1e-12:
                out.setdefault(int(k), set()).add(int(b))
    return out


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M5_S1_subspace_is_decoded_labels_and_references(name, Lx):
    """subspace() = union over the measured strings of the labels they decode to (twelve: every label with non-zero
    overlap, computed here from codec.encode) united with the references; every noiseless shot is accepted."""
    codec = _codec(name, Lx); M = skqd_model(Lx)
    for twoB in (0, 2):
        refs, states = _states(Lx, G2, twoB)
        omap = _overlap_map(codec, M.basis.sector(twoB))
        counts = {}
        for c in (0, 3, len(states) - 2):
            for k, n in _run().sample(name, Lx, states[c], 400, np.random.default_rng([9, c])).items():
                counts[int(k)] = counts.get(int(k), 0) + int(n)
        idx, info = _run().subspace(name, Lx, counts, twoB, refs)
        want = set(refs)
        for k in counts:
            assert k in omap, "a noiseless shot fell outside the code space"
            want |= omap[k]
        idx = np.asarray(idx)
        assert idx.dtype == np.int64 and list(idx) == sorted(want)
        assert info["shots"] == info["accepted"] == 1200 and info["strings"] == len(counts)
        assert set(info["rejected"]) == set(codec.reasons) and sum(info["rejected"].values()) == 0


@pytest.mark.parametrize("name", ENCODINGS)
def test_M5_S2_rejected_shots_are_counted_not_used(name):
    """Strings of the other sector are all rejected with reason "sector"; single-bit-flipped strings are decoded with
    codec.decode(key, twoB) and either rejected (counted under the decoder's reason) or used; nothing is dropped
    silently: accepted + rejected = shots."""
    Lx = 3; codec = _codec(name, Lx)
    refs0, states0 = _states(Lx, G2, 0)
    refs2, states2 = _states(Lx, G2, 2)
    wrong = _run().sample(name, Lx, states2[1], 300, np.random.default_rng(3))
    idx, info = _run().subspace(name, Lx, wrong, 0, refs0)
    assert list(np.asarray(idx)) == sorted(refs0)
    assert info["rejected"]["sector"] == 300 and info["accepted"] == 0 and info["shots"] == 300
    good = _run().sample(name, Lx, states0[5], 300, np.random.default_rng(4))
    rng = np.random.default_rng(5)
    noisy = {}
    for k, n in good.items():
        kk = int(k) ^ (1 << int(rng.integers(codec.n_qubits)))
        noisy[kk] = noisy.get(kk, 0) + int(n)
    idx, info = _run().subspace(name, Lx, noisy, 0, refs0)
    Reject = fenc("codecs").Reject
    want, acc, rej = set(refs0), 0, {r: 0 for r in codec.reasons}
    for kk, n in noisy.items():
        try:
            want |= set(int(i) for i in codec.decode(kk, 0).indices); acc += n
        except Reject as e:
            rej[str(e)] += n
    assert list(np.asarray(idx)) == sorted(want)
    assert info["accepted"] == acc and info["rejected"] == rej and acc + sum(rej.values()) == 300
    if name in ("twelve", "lsh"):
        assert acc == 0           # every single flip is detected in these two codes (plan 002 T6)


# ------------------------------------------------------------------------------------------------ solve
@pytest.mark.parametrize("Lx", (2, 3))
def test_M5_V1_whole_sector_gives_the_exact_ground_energy(Lx):
    """solve() on the whole sector: E_R = E_0 (stored reference route and an independent dense spectrum), residual at
    rounding level, recall 1."""
    for g2, _m in POINTS:
        for twoB in (0, 2):
            idx, w, _ = sector_spectrum(Lx, g2, twoB)
            out = _run().solve(Lx, g2, twoB, idx)
            assert out["size"] == out["dim"] == len(idx)
            assert abs(out["ER"] - w[0]) <= TOL_EXACT and abs(out["E0"] - w[0]) <= TOL_EXACT
            assert abs(out["error"]) <= TOL_EXACT and out["variational_ok"] is True
            assert out["rH"] <= 1e-10
            assert out["recall"] == 1.0 and abs(out["captured_weight"] - 1.0) <= 1e-10
            assert out["indices_sha256"] == _sha(idx)


def _recall_bounds(B, prob, eps=1e-3):
    """(k, lowest, highest) number of members of B in a smallest set carrying 1 - eps of `prob`; the range is not a
    single number only when equal probabilities (lattice symmetry) straddle the cut."""
    order = np.argsort(prob)[::-1]
    cs = np.cumsum(prob[order])
    k = int(np.searchsorted(cs, 1.0 - eps, side="left") + 1)
    pc = prob[order[k - 1]]
    strict = np.nonzero(prob > pc * (1 + 1e-6))[0]
    tie = np.nonzero(np.abs(prob - pc) <= 1e-6 * pc)[0]
    Bs = set(int(b) for b in B)
    hit = len(Bs & set(strict.tolist()))
    free = k - len(strict)
    tie_in = len(Bs & set(tie.tolist()))
    return k, hit + max(0, free - (len(tie) - tie_in)), hit + min(free, tie_in)


@pytest.mark.parametrize("Lx", (2, 3))
def test_M5_V2_solve_against_an_independent_diagonalisation(Lx):
    """Random subspaces B (seeded) containing the references: E_R is the lowest eigenvalue of H restricted to B with H
    assembled here from the raw term matrices; r_H = ||(H - E_R) psi_R||; E_R >= E_0 (variational); an exact eigenvalue
    lies within r_H of E_R (Weinstein); if r_H < E_1 - E_R that eigenvalue is E_0; enlarging B never raises E_R; recall
    and captured weight follow the exact ground state."""
    M = skqd_model(Lx)
    rng = np.random.default_rng(20261117 + Lx)
    for g2, m in POINTS:
        H = hamiltonian(Lx, g2, m)
        for twoB in (0, 2):
            idx, w, v = sector_spectrum(Lx, g2, twoB)
            refs, _ = _states(Lx, g2, twoB)
            prob = np.zeros(M.basis.dim); prob[idx] = np.abs(v[:, 0]) ** 2
            prev = None
            for frac in (0.0, 0.2, 0.5, 0.8):
                extra = rng.choice(idx, int(frac * len(idx)), replace=False)
                B = np.array(sorted(set(refs) | set(int(i) for i in extra) | (set() if prev is None else set(prev))))
                out = _run().solve(Lx, g2, twoB, B)
                hb = H[B][:, B].toarray()
                wb, vb = np.linalg.eigh((hb + hb.conj().T) / 2)
                psi = np.zeros(M.basis.dim, dtype=complex); psi[B] = vb[:, 0]
                rH = float(np.linalg.norm(H @ psi - wb[0] * psi))
                assert abs(out["ER"] - wb[0]) <= TOL_EXACT and abs(out["E0"] - w[0]) <= TOL_EXACT
                assert abs(out["error"] - (wb[0] - w[0])) <= 2 * TOL_EXACT
                assert abs(out["rH"] - rH) <= 1e-8
                assert out["size"] == len(B) and out["dim"] == len(idx) and out["indices_sha256"] == _sha(B)
                assert out["ER"] >= w[0] - TOL_EXACT and out["variational_ok"] is True
                assert np.min(np.abs(w - out["ER"])) <= out["rH"] + TOL_EXACT
                assert abs(out["weinstein"][0] - (out["ER"] - out["rH"])) <= 1e-12 and abs(out["weinstein"][1] - out["ER"]) <= 1e-12
                assert out["weinstein_contains_E0"] == bool(out["ER"] - out["rH"] <= w[0] + TOL_EXACT)
                assert out["gap_assumption_holds"] == bool(out["rH"] < w[1] - out["ER"])
                if out["gap_assumption_holds"]:
                    assert out["weinstein_contains_E0"] is True
                k, lo, hi = _recall_bounds(B, prob)
                assert out["exact_support_size"] == k
                assert lo - 1e-9 <= out["recall"] * k <= hi + 1e-9
                assert abs(out["captured_weight"] - prob[B].sum()) <= 1e-9
                if prev is not None:
                    assert out["ER"] <= prev_ER + TOL_EXACT          # Cauchy interlacing: B grew
                prev, prev_ER = B, out["ER"]


def test_M5_V3_solve_refuses_indices_outside_the_sector():
    M = skqd_model(2)
    bad = [int(M.basis.sector(0)[0]), int(M.basis.sector(2)[0])]
    with pytest.raises(ValueError):
        _run().solve(2, G2, 0, bad)


# ------------------------------------------------------------------------------------------------ run_cell
def _expected_unit_subspace(Lx, g2, twoB, shots, seed):
    from skqd.krylov import sample_counts
    refs, states = _states(Lx, g2, twoB)
    B = set(refs)
    for c, psi in enumerate(states):
        B |= set(int(k) for k in sample_counts(psi, shots, np.random.default_rng([seed, shots, c])))
    return refs, np.array(sorted(B), dtype=np.int64)


@pytest.mark.parametrize("Lx,g2,twoB,shots", [(2, 4.0, 0, 30), (2, 2.0, 2, 100), (3, 4.0, 0, 100), (3, 4.0, 2, 1000),
                                               (3, 2.0, 0, 300), pytest.param(4, 4.0, 0, 300, marks=pytest.mark.slow),
                                               pytest.param(4, 2.0, 2, 1000, marks=pytest.mark.slow)])
def test_M5_R1_run_cell_spinnet_against_the_package_pipeline(Lx, g2, twoB, shots):
    """spinnet: the subspace of run_cell is the union, over the circuits c = 4 i + (k - 1) of the package's coarse
    family, of skqd.krylov.sample_counts(state_c, shots, default_rng([seed, shots, c])), plus the references; its Ritz
    value is the lowest eigenvalue of the independently assembled H on that subspace; E_0 is the stored reference."""
    seed = SEEDS[1]
    out = _run().run_cell("spinnet", Lx, g2, twoB, shots, seed, keep=True)
    refs, B = _expected_unit_subspace(Lx, g2, twoB, shots, seed)
    assert np.array_equal(np.asarray(out["indices"]), B)
    assert out["size"] == len(B) and out["indices_sha256"] == _sha(B)
    assert out["n_circuits"] == N_CIRCUITS[Lx][twoB] == 4 * len(refs)
    assert out["shots_total"] == out["accepted"] == shots * out["n_circuits"] and sum(out["rejected"].values()) == 0
    H = hamiltonian(Lx, g2, dict(POINTS)[g2])
    hb = H[B][:, B].toarray()
    ER = float(np.linalg.eigvalsh((hb + hb.conj().T) / 2)[0])
    E0 = float(exact_reference(Lx, g2, twoB).E0)
    assert abs(out["ER"] - ER) <= TOL_EXACT and abs(out["E0"] - E0) <= TOL_EXACT
    assert abs(out["error"] - (ER - E0)) <= 2 * TOL_EXACT and out["error"] >= -TOL_EXACT and out["variational_ok"] is True


@pytest.mark.parametrize("Lx,twoB,shots", [(2, 0, 100), (3, 0, 300), (3, 2, 1000), pytest.param(4, 0, 300, marks=pytest.mark.slow)])
def test_M5_R2_lsh_and_spinnet_give_the_same_subspace(Lx, twoB, shots):
    """Both unit codecs hold the same labels: identical seeds give identical subspaces, hence identical numbers."""
    for seed in SEEDS[:2]:
        a = _run().run_cell("spinnet", Lx, G2, twoB, shots, seed)
        b = _run().run_cell("lsh", Lx, G2, twoB, shots, seed)
        assert a["indices_sha256"] == b["indices_sha256"] and a["size"] == b["size"]
        assert abs(a["ER"] - b["ER"]) <= 1e-12 and abs(a["rH"] - b["rH"]) <= 1e-10 and a["recall"] == b["recall"]


@pytest.mark.parametrize("Lx,twoB,shots", [(2, 0, 30), (2, 2, 100), (3, 0, 300), (3, 2, 1000), pytest.param(4, 0, 300, marks=pytest.mark.slow)])
def test_M5_R3_twelve_is_coupled_to_the_unit_codecs_at_class_level(Lx, twoB, shots):
    """12-qubit encoding with the same seed: its subspace contains labels of exactly the classes (fluxes, occupations)
    of the spin-network subspace, and only labels of the sector; at 2x2, where every class has one label, the two
    subspaces are identical."""
    M = skqd_model(Lx)
    for seed in SEEDS[:2]:
        t = _run().run_cell("twelve", Lx, G2, twoB, shots, seed, keep=True)
        s = _run().run_cell("spinnet", Lx, G2, twoB, shots, seed, keep=True)
        ti, si = np.asarray(t["indices"]), np.asarray(s["indices"])
        assert np.all(M.basis.twoB[ti] == twoB)
        assert {M.basis.labels[int(k)][:2] for k in ti} == {M.basis.labels[int(k)][:2] for k in si}
        assert sum(t["rejected"].values()) == 0 and t["accepted"] == t["shots_total"] == shots * N_CIRCUITS[Lx][twoB]
        if Lx == 2:
            assert np.array_equal(ti, si) and abs(t["ER"] - s["ER"]) <= 1e-12


@pytest.mark.parametrize("name", ENCODINGS)
def test_M5_R4_energy_improves_with_shots_at_2x3(name):
    """2x3, B = 0, g^2 = 4, the five seeds of the study: E_R - E_0 is in [0, 2e-2] at 100 shots per circuit and in
    [0, 2e-4] at 10^4, at least 10 times smaller at 10^4 than at 100 for every seed, and the 99.9 % support is recalled
    to >= 0.99 at 10^4.  Bounds = planner prototype (scratch/planner/proto_m5_grid_2x3_g4.json: 3.6e-3..4.8e-3 and
    2.9e-5..6.7e-5 over the same seeds, recall 1.000) with a margin of 3-4 beyond the seed range (plan 003 T16)."""
    for seed in SEEDS:
        lo = _run().run_cell(name, 3, G2, 0, 100, seed)
        hi = _run().run_cell(name, 3, G2, 0, 10_000, seed)
        assert -TOL_EXACT <= lo["error"] <= 2e-2
        assert -TOL_EXACT <= hi["error"] <= 2e-4
        assert hi["error"] <= lo["error"] / 10
        assert hi["recall"] >= 0.99 and hi["size"] > lo["size"]


@pytest.mark.parametrize("name", ENCODINGS)
def test_M5_R5_run_cell_record(name):
    """The record of a cell carries its parameters and is JSON-serialisable; the same call twice gives the same record
    (the random stream is a function of (seed, shots, circuit) only); another seed gives another sample."""
    a = _run().run_cell(name, 3, 2.0, 2, 100, SEEDS[0])
    b = _run().run_cell(name, 3, 2.0, 2, 100, SEEDS[0])
    c = _run().run_cell(name, 3, 2.0, 2, 100, SEEDS[2])
    need = {"name", "Lx", "g2", "m", "twoB", "shots", "seed", "n_circuits", "shots_total", "accepted", "rejected", "strings",
            "ER", "E0", "E1", "error", "size", "dim", "recall", "captured_weight", "false_positives", "exact_support_size",
            "rH", "weinstein", "variational_ok", "weinstein_contains_E0", "gap_assumption_holds", "indices_sha256"}
    assert need <= set(a) and "indices" not in a
    json.dumps(a)
    assert (a["name"], a["Lx"], a["g2"], a["m"], a["twoB"], a["shots"], a["seed"]) == (name, 3, 2.0, 0.375, 2, 100, SEEDS[0])
    assert a["n_circuits"] == 12 and a["dim"] == 426
    assert a["indices_sha256"] == b["indices_sha256"] and a["ER"] == b["ER"]
    assert a["indices_sha256"] != c["indices_sha256"]

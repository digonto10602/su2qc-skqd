"""M2 -- the three codecs on the three lattices, plan prompts/002 section 5 (M2).

Interface under test (plan section 4.2):
    fenc.codecs.get_codec(name, Lx) -> codec,  name in ("twelve", "spinnet", "lsh")
        codec.name, codec.Lx, codec.n_qubits, codec.unit (True: one bit string per physical state), codec.basis (skqd Basis)
        codec.reasons                       tuple of rejection reasons
        codec.layout() -> dict              register map (keys checked below)
        codec.encode(k) -> (keys, amps)     sparse vector of basis state k over computational basis integers (qubit q = bit q)
        codec.decode(key, target_twoB=None) -> Decoded(indices, overlaps)  or raises fenc.codecs.Reject (str(e) = reason)
        codec.accepts(keys, target_twoB=None) -> bool array   (vectorised; True iff decode would not raise)
        codec.support_count(twoB) -> int    number of computational strings accepted in the sector
Tolerances: plan section 7 (T4-T6).
"""
import itertools

import numpy as np
import pytest

import qubit_ops as qo
from conftest import ENCODINGS, LATTICES, N_QUBITS, SEED, fenc, skqd_model

UNIT = ("spinnet", "lsh")


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def _sample(Lx, n, twoBs=(0, 2), seed=SEED):
    M = skqd_model(Lx)
    idx = np.concatenate([M.basis.sector(t) for t in twoBs])
    if len(idx) <= n:
        return [int(k) for k in idx]
    return sorted(int(k) for k in np.random.default_rng(seed).choice(idx, n, replace=False))


# ------------------------------------------------------------------------------------------------ registers
@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", LATTICES)
def test_M2_C1_qubit_counts(name, Lx):
    """twelve 3 N_l + 2 N_s = 20/33/46; spin network N_l + N_s = 8/13/18; LSH 3 * 4 + 6 (N_s - 4) = 12/24/36."""
    c = _codec(name, Lx); M = skqd_model(Lx)
    nl, ns = M.lat.n_links, M.lat.n_sites
    formula = {"twelve": 3 * nl + 2 * ns, "spinnet": nl + ns, "lsh": 12 + 6 * (ns - 4)}[name]
    assert c.n_qubits == formula == N_QUBITS[name][Lx]
    assert c.unit is (name in UNIT)
    assert c.basis.labels == M.basis.labels


@pytest.mark.parametrize("Lx", LATTICES)
def test_M2_C2_layouts(Lx):
    M = skqd_model(Lx); lat = M.lat; nl = lat.n_links; ends = lat.ends()
    lay = _codec("twelve", Lx).layout()
    for l in range(nl):
        assert lay["links"][l] == {"qmp": 3 * l, "qm": 3 * l + 1, "qj": 3 * l + 2}
    for s in range(lat.n_sites):
        assert list(lay["sites"][s]["modes"]) == [3 * nl + 2 * s, 3 * nl + 2 * s + 1]
    lay = _codec("spinnet", Lx).layout()
    for l in range(nl):
        assert lay["links"][l] == l
    for s in range(lat.n_sites):
        assert lay["sites"][s] == nl + s
    lay = _codec("lsh", Lx).layout()
    off = 0
    for s in range(lat.n_sites):
        site = lay["sites"][s]
        if len(ends[s]) == 2:
            assert site["kind"] == "corner" and site["qubits"] == {"n_l": off, "n_i": off + 1, "n_o": off + 2}
            off += 3
        else:
            assert site["kind"] == "interior"
            assert site["qubits"] == {"l12": off, "l2v": off + 1, "lv1": off + 2, "n_l": off + 3, "n_i": off + 4, "n_o": off + 5}
            off += 6


# ------------------------------------------------------------------------------------------------ unit codecs
@pytest.mark.parametrize("Lx", LATTICES)
def test_M2_S1_spinnet_is_the_package_dedup_codec(Lx):
    """Bit for bit the codewords of skqd.codec_dedup.DedupCodec (encoding E2 of the candidate list)."""
    from skqd.codec_dedup import DedupCodec
    from skqd.reference_sim import bits_to_int
    c = _codec("spinnet", Lx); M = skqd_model(Lx); D = DedupCodec(M.basis)
    for k in range(M.basis.dim):
        keys, amps = c.encode(k)
        assert len(keys) == 1 and int(keys[0]) == bits_to_int(D.encode(M.basis.labels[k])) and abs(amps[0] - 1.0) < 1e-15


@pytest.mark.parametrize("name", UNIT)
@pytest.mark.parametrize("Lx", LATTICES)
def test_M2_U1_unit_round_trip_and_injective(name, Lx):
    c = _codec(name, Lx); M = skqd_model(Lx)
    codes = []
    for k in range(M.basis.dim):
        keys, amps = c.encode(k)
        assert len(keys) == 1 and abs(amps[0] - 1.0) < 1e-15 and 0 <= int(keys[0]) < 2 ** c.n_qubits
        codes.append(int(keys[0]))
    assert len(set(codes)) == M.basis.dim
    for k in (range(M.basis.dim) if Lx < 4 else _sample(Lx, 4000)):
        d = c.decode(codes[k])
        assert tuple(d.indices) == (k,) and abs(d.overlaps[0] - 1.0) < 1e-15
        twoB = int(M.basis.twoB[k])
        assert tuple(c.decode(codes[k], twoB).indices) == (k,)
        with pytest.raises(fenc("codecs").Reject) as e:
            c.decode(codes[k], twoB + 2)
        assert str(e.value) == "sector"


@pytest.mark.parametrize("Lx", LATTICES)
def test_M2_L1_lsh_quantum_numbers(Lx):
    """Raychowdhury-Stryker numbers of every state (arXiv:1912.06133 Eqs. 45-48 and Sec. V):
    corner  |n_l, n_i, n_o>:            N_L = n_l + n_o (1 - n_i) = flux of end 1,  N_R = n_l + n_i (1 - n_o) = flux of end 2
    interior |l12, l2v, lv1> (x) |n_l, n_i, n_o>:  N_1 = lv1 + l12, N_2 = l12 + l2v, N_v = l2v + lv1 = N_L,  N_R = flux of end 3
    quark number n = n_i + n_o; intertwiner label iota = [N_v = 2]."""
    c = _codec("lsh", Lx); M = skqd_model(Lx); lat = M.lat; ends = lat.ends(); lay = c.layout()
    for k, (j2, n, iota) in enumerate(M.basis.labels):
        key = int(c.encode(k)[0][0])
        for s in range(lat.n_sites):
            q = lay["sites"][s]["qubits"]
            b = {nm: (key >> pos) & 1 for nm, pos in q.items()}
            NL = b["n_l"] + b["n_o"] * (1 - b["n_i"]); NR = b["n_l"] + b["n_i"] * (1 - b["n_o"])
            f = [j2[l] for l, _ in ends[s]]
            assert b["n_i"] + b["n_o"] == n[s]
            if len(f) == 2:
                assert (NL, NR) == (f[0], f[1])
            else:
                N1, N2, Nv = b["lv1"] + b["l12"], b["l12"] + b["l2v"], b["l2v"] + b["lv1"]
                assert (N1, N2, NR) == tuple(f) and Nv == NL
                if tuple(f) == (1, 1, 1):
                    assert n[s] == 1 and Nv == 2 * iota[s]


def _lsh_exhaustive(Lx):
    c = _codec("lsh", Lx); M = skqd_model(Lx)
    cw = np.sort(np.array([int(c.encode(k)[0][0]) for k in range(M.basis.dim)], dtype=np.int64))
    total = 0
    step = 1 << 20
    for lo in range(0, 2 ** c.n_qubits, step):
        keys = np.arange(lo, min(lo + step, 2 ** c.n_qubits), dtype=np.int64)
        acc = np.asarray(c.accepts(keys), dtype=bool)
        total += int(acc.sum())
        assert np.all(np.isin(keys[acc], cw))
    assert total == M.basis.dim


def test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x2():
    """Site rules + Abelian Gauss law on every physical and virtual link accept exactly the 82 codewords of 2^12."""
    _lsh_exhaustive(2)


@pytest.mark.slow
def test_M2_L2_lsh_valid_codes_are_exactly_the_labels_2x3():
    """... exactly the 1727 codewords of 2^24."""
    _lsh_exhaustive(3)


# ------------------------------------------------------------------------------------------------ 12-qubit codec
def _vec(c, k):
    keys, amps = c.encode(k)
    return np.asarray(keys, dtype=np.int64), np.asarray(amps, dtype=np.complex128)


@pytest.mark.parametrize("Lx,n", [(2, 10 ** 9), (3, 150), pytest.param(4, 40, marks=pytest.mark.slow)])
def test_M2_T1_twelve_vectors_carry_the_hamiltonian(Lx, n):
    """Physics check of every convention at once (link codes, V_P signs, colour order, Jordan-Wigner order): for basis
    states b, the qubit-level operators of qubit_ops (Paulo Eq. 28 + Jordan-Wigner) satisfy
        O_qubit |enc(b)> = sum_b' O[b', b] |enc(b')>      for every hopping and plaquette term (zero leak),
    the mass and electric operators are diagonal with the label values, G^z_x vanishes on every component, and the
    vectors are normalised."""
    c = _codec("twelve", Lx); M = skqd_model(Lx); lat = M.lat
    cols = _sample(Lx, n, twoBs=tuple(sorted(set(int(t) for t in M.basis.twoB)))) if Lx == 2 else _sample(Lx, n)
    cache = {}
    def vec(k):
        if k not in cache:
            cache[k] = _vec(c, k)
        return cache[k]
    mass = M.terms.mass.diagonal(); elec = M.terms.electric.diagonal()
    for k in cols:
        keys, amps = vec(k)
        assert len(np.unique(keys)) == len(keys)
        assert abs(np.sum(np.abs(amps) ** 2) - 1.0) <= 1e-12
        assert np.abs(qo.gauss_z(lat, keys)).max() == 0.0
        assert np.abs(qo.mass_diag(lat, keys) - mass[k]).max() <= 1e-12
        assert np.abs(qo.electric_diag(lat, keys) - elec[k]).max() <= 1e-12
    terms = [("hop", l, M.terms.hop[l].tocsc()) for l in range(lat.n_links)] + \
            [("plaq", p, M.terms.plaq[p].tocsc()) for p in range(len(lat.plaquettes))]
    for kind, i, O in terms:
        for k in cols:
            keys, amps = vec(k)
            ko, ao = (qo.apply_hop if kind == "hop" else qo.apply_plaq)(lat, i, keys, amps)
            lo, hi = O.indptr[k], O.indptr[k + 1]
            ek = [vec(int(b))[0] for b in O.indices[lo:hi]]
            ea = [v * vec(int(b))[1] for b, v in zip(O.indices[lo:hi], O.data[lo:hi])]
            ek = np.concatenate(ek) if ek else np.zeros(0, dtype=np.int64)
            ea = np.concatenate(ea) if ea else np.zeros(0, dtype=np.complex128)
            assert qo.sparse_diff_norm(ko, ao, ek, ea) <= 1e-12, (kind, i, k)


@pytest.mark.parametrize("Lx", (2, 3))
def test_M2_T2_twelve_gram_matrix(Lx):
    c = _codec("twelve", Lx)
    cols = _sample(Lx, 10 ** 9 if Lx == 2 else 250, twoBs=(0,) if Lx == 3 else (0, 2))
    K, C, A = [], [], []
    for j, k in enumerate(cols):
        keys, amps = _vec(c, k)
        K.append(keys); C.append(np.full(len(keys), j)); A.append(amps)
    K, C, A = np.concatenate(K), np.concatenate(C), np.concatenate(A)
    import scipy.sparse as sp
    u, inv = np.unique(K, return_inverse=True)
    Psi = sp.csr_matrix((A, (np.asarray(inv).ravel(), C)), shape=(len(u), len(cols)))
    G = (Psi.conj().T @ Psi).toarray()
    assert np.abs(G - np.eye(len(cols))).max() <= 1e-12


def _class_members(M):
    cls = {}
    for k, (j2, n, io) in enumerate(M.basis.labels):
        cls.setdefault((j2, n), []).append(k)
    return cls


@pytest.mark.parametrize("Lx,n", [(2, 10 ** 9), (3, 120)])
def test_M2_T3_twelve_decode_is_the_overlap_rule(Lx, n):
    """decode(string) returns EVERY basis state with non-zero overlap with the measured string, with the overlaps
    <string|enc(b)>, and nothing else (plan section 3.1, rule D-overlap)."""
    c = _codec("twelve", Lx); M = skqd_model(Lx)
    cls = _class_members(M)
    for k in _sample(Lx, n):
        j2, nn, _ = M.basis.labels[k]
        members = cls[(j2, nn)]
        vecs = {b: dict(zip(_vec(c, b)[0].tolist(), _vec(c, b)[1].tolist())) for b in members}
        for key in vecs[k]:
            want = {b: vecs[b][key] for b in members if abs(vecs[b].get(key, 0.0)) > 1e-14}
            d = c.decode(int(key), int(M.basis.twoB[k]))
            assert set(int(i) for i in d.indices) == set(want)
            for i, ov in zip(d.indices, d.overlaps):
                assert abs(ov - want[int(i)]) <= 1e-12


def _twelve_support_count(Lx, twoB):
    """Independent count: sum over (j2, n) classes of prod_x (number of local index patterns carried by at least one
    intertwiner tensor of the vertex)."""
    from skqd.vertex import vertex_tensors
    M = skqd_model(Lx); lat = M.lat; ends = lat.ends()
    total = 0
    for (j2, n) in _class_members(M):
        if sum(n[s] - lat.n_vac(s) for s in range(lat.n_sites)) != twoB:
            continue
        prod = 1
        for s in range(lat.n_sites):
            sig = tuple((j2[l] / 2, role) for l, role in ends[s])
            T = vertex_tensors(sig, n[s], False)
            prod *= int(np.count_nonzero(sum(np.abs(t) for t in T) > 1e-14))
        total += prod
    return total


@pytest.mark.parametrize("Lx", LATTICES)
def test_M2_T4_twelve_support_count(Lx):
    c = _codec("twelve", Lx); M = skqd_model(Lx)
    for twoB in (0, 2):
        assert c.support_count(twoB) == _twelve_support_count(Lx, twoB)
    if Lx == 2:
        for twoB in (0, 2):
            keys = np.unique(np.concatenate([_vec(c, int(k))[0] for k in M.basis.sector(twoB)]))
            assert c.support_count(twoB) == len(keys)
            assert bool(np.all(c.accepts(keys, twoB)))
        allk = np.arange(2 ** 20, dtype=np.int64)
        assert int(np.asarray(c.accepts(allk, 0)).sum()) == c.support_count(0)


@pytest.mark.parametrize("Lx,n", [(2, 10 ** 9), (3, 60)])
def test_M2_T5_twelve_single_flips_are_rejected(Lx, n):
    """Every single bit flip of every support string is rejected (invalid link code, wrong sector, or G^z != 0 /
    no singlet: zero overlap with the physical space) -- the measured fact of research 001 section a.4.  All flips are
    checked through the vectorised `accepts`; a seeded subsample of 400 flips also through `decode` (reason strings)."""
    c = _codec("twelve", Lx); M = skqd_model(Lx); Reject = fenc("codecs").Reject
    assert set(c.reasons) == {"code", "sector", "gauss"}
    rng = np.random.default_rng(SEED)
    seen = {r: 0 for r in c.reasons}
    for twoB in (0, 2):
        cols = [k for k in _sample(Lx, n) if int(M.basis.twoB[k]) == twoB]
        keys = np.unique(np.concatenate([_vec(c, k)[0] for k in cols]))
        assert bool(np.all(c.accepts(keys, twoB)))
        flips = (keys[:, None] ^ (np.int64(1) << np.arange(c.n_qubits, dtype=np.int64))[None, :]).reshape(-1)
        assert not bool(np.any(c.accepts(flips, twoB)))
        for key in rng.choice(flips, 200, replace=False):
            with pytest.raises(Reject) as e:
                c.decode(int(key), twoB)
            seen[str(e.value)] += 1
    assert all(v > 0 for v in seen.values())


# ------------------------------------------------------------------------------------------------ decoder statistics
@pytest.mark.parametrize("Lx", (2, 3))
def test_M2_D1_spinnet_statistics_equal_gate_ENC_compare(Lx):
    """Golden values with provenance: data/enc_compare/detect.json (gate ENC_compare, commit 3e7251e), dedup rows."""
    import json
    from conftest import REPO
    with open(REPO / "data" / "enc_compare" / "detect.json") as fh:
        gold = json.load(fh)["lattices"][f"2x{Lx}"]["dedup"]
    ds = fenc("decoder_stats")
    for twoB in (0, 2):
        g = gold[f"B={twoB // 2}"]
        s = ds.single_flip("spinnet", Lx, twoB)
        assert (s["n_qubits"], s["dim"], s["flips"], s["detected"]) == (g["n_qubits"], g["dim"], g["single_flips"], g["detected"])
        assert {k: int(v) for k, v in s["detected_by"].items() if v} == g["detected_by"]
        assert abs(s["random_acceptance"] - g["random_acceptance"]) <= 1e-15
        assert abs(s["detected_fraction"] - g["detected_fraction"]) <= 1e-15


@pytest.mark.parametrize("name", ("twelve", "lsh"))
@pytest.mark.parametrize("Lx", [2, pytest.param(3, marks=pytest.mark.slow)])
def test_M2_D2_exhaustive_single_flip_detection(name, Lx):
    """Exhaustive over (accepted string of the sector, qubit): detection is complete for the 12-qubit and LSH codes;
    random acceptance = accepted strings / 2^n."""
    ds = fenc("decoder_stats"); c = _codec(name, Lx); M = skqd_model(Lx)
    for twoB in (0, 2):
        s = ds.single_flip(name, Lx, twoB)
        n_strings = c.support_count(twoB)
        if name == "lsh":
            assert n_strings == len(M.basis.sector(twoB))
        assert s["n_strings"] == n_strings and s["flips"] == n_strings * c.n_qubits
        assert s["detected"] == s["flips"] and s["detected_fraction"] == 1.0
        assert sum(s["detected_by"].values()) == s["detected"] and set(s["detected_by"]) <= set(c.reasons)
        assert abs(s["random_acceptance"] - n_strings / 2 ** c.n_qubits) <= 1e-18


@pytest.mark.parametrize("name", ENCODINGS)
def test_M2_D3_sampled_statistics_at_2x4(name):
    """2x4: seeded sample of 500 accepted strings per sector; fields present, sample recorded, fractions in [0, 1];
    the unit codecs' random acceptance is dim / 2^n exactly."""
    ds = fenc("decoder_stats"); c = _codec(name, 4); M = skqd_model(4)
    for twoB in (0, 2):
        s = ds.single_flip(name, 4, twoB, sample=500, seed=SEED)
        assert s["sample"] == 500 and s["seed"] == SEED and s["flips"] == 500 * c.n_qubits
        assert 0.0 <= s["detected_fraction"] <= 1.0 and s["detected"] == sum(s["detected_by"].values())
        assert abs(s["random_acceptance"] - c.support_count(twoB) / 2 ** c.n_qubits) <= 1e-18
        if name in UNIT:
            assert c.support_count(twoB) == len(M.basis.sector(twoB))
        if name in ("twelve", "lsh"):
            assert s["detected_fraction"] == 1.0

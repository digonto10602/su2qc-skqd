"""M4 -- the compressed circuits of the su2qc-encoding archive on the ladder (variant "compressed"), plan prompts/003
section 5 (M4).

Interface under test (plan 003 section 4.1):
    fenc.terms.build_term(name, Lx, kind, index, theta, g2, m=None, variant="compressed") -> TermCircuit
        kind "plaq":  twelve  = archive entry r05-F4-005 at (alpha, beta) = (0, theta / 2 g^2) on the 12 link qubits of the
                                plaquette (wires 0..11 = the program's data wires, then its ancillas; its 16 outer wires,
                                which carry no gate, are removed);
                      spinnet = archive entry r02-F1-002 at (0, -theta / 2 g^2) inside the wrapper V_P of plan 002 (step 3.5);
                                meta["inner_span"] = [start, stop) instruction indices of the inner circuit,
                                meta["inner_wires"][i] = circuit wire of the i-th inner wire (4 links b, r, t, l; 4 corner
                                qubits; the program's ancillas);
                      lsh     = T^dag (spinnet compressed) T  -- a derived row, not an archive entry;
        kind "diag", "hop": the circuit of variant "general", gate for gate.
        meta["archive_id"], meta["program_sha256"] (twelve, spinnet);  meta["derived"] is True (lsh).
    fenc.terms.build_step(name, Lx, theta, g2, m=None, variant="compressed") -> list[TermCircuit]
    fenc.terms.twelve.plaquette_archive(Lx, index, theta, g2, m=None, entry_id="r05-F4-005", outer="none") -> TermCircuit
        outer = "none":  outer wires removed; ValueError if the program has a gate on an outer wire;
                "zero":  the program unchanged, its outer wires kept as ancilla wires in |0>;
                "gauss": every read cx(outer q_j, target) of corners c00 / c11 replaced by reads of the Gauss-law parity
                         n_{x,0} xor n_{x,1} xor j_third (mode qubits of the corner site and q_j of its third link, if any),
                         which become extra data qubits after the 12 link qubits.
Every circuit is simulated through conftest.apply_term_circuit (exact dirty-ancilla norm).  Tolerances: plan 003
section 7 (T7-T9 of plan 002 unchanged; T10-T11 new).
"""
import numpy as np
import pytest

from conftest import (ENCODINGS, POINTS, TOL_EXACT, archive_circuit, archive_entry, circuit_ops, exact_reference, fenc,
                      local_cover, same_ops, skqd_model, step_error, term_error, term_list)

G2, MASS = POINTS[0]
CAP = {2: None, 3: None, 4: 400}          # 2x4: seeded subset of the local cover (plan 002 section 7, T8)
ARCHIVE = {"twelve": "r05-F4-005", "spinnet": "r02-F1-002"}
GENERAL_INNER_CX = {"twelve": 294, "spinnet": 54}       # vendored build_UB (results/twelve/UB.json, results/spinnet/UB.json)
ARCHIVE_CX = {"twelve": 111, "spinnet": 31}             # archive entries' metrics_raw["cx"]


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def _dt(Lx, g2=G2, twoB=0):
    return float(exact_reference(Lx, g2, twoB).dt)


def _build(name, Lx, kind, index, theta, g2=G2, variant="compressed"):
    return fenc("terms").build_term(name, Lx, kind, index, theta, g2, variant=variant)


def _plaq_params():
    out = []
    for Lx in (2, 3, 4):
        for p in range(Lx - 1):
            out.append(pytest.param(Lx, p, id=f"2x{Lx}-plaq{p}", marks=[pytest.mark.slow] if Lx == 4 else []))
    return out


def _n_three_valent(Lx, P):
    M = skqd_model(Lx); pl = M.lat.plaquettes[P]; ends = M.lat.ends()
    return sum(1 for c in ("c00", "c10", "c11", "c01") if len(ends[pl[c]]) == 3)


# ------------------------------------------------------------------------------------------------ exactness
@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,P", _plaq_params())
def test_M4_C1_compressed_plaquette_exact_on_the_local_cover(name, Lx, P):
    """exp(-i theta H_plaq_P), theta = dt(B = 0), g^2 = 4, on a cover of every local label of the plaquette in the
    sectors B = 0 and B = 1; one global phase; ancillas clean on the encoded states."""
    theta = _dt(Lx); codec = _codec(name, Lx)
    tc = _build(name, Lx, "plaq", P, theta)
    assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits and max(tc.qubits) < codec.n_qubits
    assert tc.meta["variant"] == "compressed"
    err, _ = term_error(codec, tc, Lx, "plaq", P, theta, G2, MASS, local_cover(Lx, "plaq", P, cap=CAP[Lx]))
    assert err <= TOL_EXACT, f"{name} 2x{Lx} plaq{P} compressed: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M4_C2_second_angle_and_coupling(name, Lx):
    """Angles are computed from (theta, g^2): g^2 = 2, m = 0.375, theta = 2.5 dt, every plaquette."""
    g2, m = POINTS[1]
    theta = 2.5 * _dt(Lx, g2); codec = _codec(name, Lx)
    for P in range(Lx - 1):
        tc = _build(name, Lx, "plaq", P, theta, g2)
        err, _ = term_error(codec, tc, Lx, "plaq", P, theta, g2, m, local_cover(Lx, "plaq", P))
        assert err <= TOL_EXACT, f"{name} 2x{Lx} plaq{P}: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
def test_M4_C3_negative_controls(name):
    """The measure rejects the compressed circuit against a wrong angle and a wrong sign (2x2 and 2x3, plaquette 0)."""
    for Lx in (2, 3):
        theta = _dt(Lx); codec = _codec(name, Lx)
        cols = local_cover(Lx, "plaq", 0)
        tc = _build(name, Lx, "plaq", 0, theta)
        assert term_error(codec, tc, Lx, "plaq", 0, 1.5 * theta, G2, MASS, cols)[0] >= 1e-3
        assert term_error(codec, tc, Lx, "plaq", 0, -theta, G2, MASS, cols)[0] >= 1e-3


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,ks,nref", [(2, (1, 4), None), (3, (1,), None), pytest.param(4, (1,), 1, marks=pytest.mark.slow)])
def test_M4_S1_compressed_step_equals_the_package_coarse_state(name, Lx, ks, nref):
    """The step assembled with variant "compressed" on the encoded references equals the encoding of
    skqd.krylov.apply_groups (as test_M3_S1 for the general variant)."""
    from skqd.krylov import references
    M = skqd_model(Lx)
    for twoB in (0, 2):
        refs = [int(r) for r in references(M.basis, twoB)][:nref]
        err = step_error(name, Lx, twoB, refs, ks, G2, MASS, variant="compressed")
        assert err <= TOL_EXACT, f"{name} 2x{Lx} B={twoB // 2}: {err:.3e}"


# ------------------------------------------------------------------------------------------------ provenance
@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_M4_A1_twelve_compressed_is_archive_r05_F4_005(Lx):
    """12-qubit encoding: the compressed plaquette IS the archive program (sha256 of the archive entry) built at
    (0, theta / 2 g^2), gate for gate, on the 12 link qubits; 111 CX, 9 rotations, 104 fixed T, 4 ancillas, 16 wires
    on every plaquette of every lattice (archive metrics_raw: cx 111, t_fixed 104, 13 rotations at the nominal pair,
    4 of them the electric phases that vanish at alpha = 0; scratch/planner/proto_m4_*.json)."""
    from su2plaq.metrics.logical import logical_metrics
    e = archive_entry("twelve", ARCHIVE["twelve"])
    assert e["metrics_raw"]["cx"] == 111 and e["metrics_raw"]["t_fixed"] == 104
    theta = _dt(Lx); M = skqd_model(Lx)
    qc, nd, no = archive_circuit("twelve", ARCHIVE["twelve"], 0.0, theta / (2 * G2))
    assert (nd, no) == (12, 16)
    ops = circuit_ops(qc)
    assert all(q < nd or q >= nd + no for _, qs, _ in ops for q in qs), "r05-F4-005 must be outer-blind"
    want = [(n, tuple(q if q < nd else q - no for q in qs), p) for n, qs, p in ops]
    lm = logical_metrics(qc)
    assert (lm["cx"], lm["n_rot"], lm["t_fixed"]) == (111, 9, 104)
    for P in range(len(M.lat.plaquettes)):
        tc = _build("twelve", Lx, "plaq", P, theta)
        pl = M.lat.plaquettes[P]
        assert list(tc.qubits) == [3 * pl[k] + i for k in "brtl" for i in range(3)]
        assert tc.n_anc == 4 and tc.circuit.num_qubits == 16
        assert same_ops(circuit_ops(tc.circuit), want), f"2x{Lx} plaq{P}: not the archive circuit"
        got = fenc("counts").logical(tc.circuit)
        assert (got["cx"], got["n_rot"], got["t_fixed"]) == (111, 9, 104)
        assert tc.meta["archive_id"] == ARCHIVE["twelve"] and tc.meta["program_sha256"] == e["program_sha256"]


@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_M4_A2_spinnet_compressed_is_wrapped_archive_r02_F1_002(Lx):
    """Spin network: inside the wrapper the inner circuit IS the archive program built at (0, -theta / 2 g^2), gate for
    gate (its 8 outer wires carry no gate); links b, r, t, l on the plaquette's link qubits, corner qubits on ancilla
    wires; CX = (general wrapped circuit) - 54 + 31, not above 35 / 105 / 175 for 0 / 2 / 4 three-valent corners."""
    e = archive_entry("spinnet", ARCHIVE["spinnet"])
    assert e["metrics_raw"]["cx"] == 31
    theta = _dt(Lx); M = skqd_model(Lx)
    qc, nd, no = archive_circuit("spinnet", ARCHIVE["spinnet"], 0.0, -theta / (2 * G2))
    assert (nd, no) == (8, 8)
    ops = circuit_ops(qc)
    assert all(q < nd or q >= nd + no for _, qs, _ in ops for q in qs), "r02-F1-002 must be outer-blind"
    n_prog_anc = qc.num_qubits - nd - no
    for P in range(len(M.lat.plaquettes)):
        tc = _build("spinnet", Lx, "plaq", P, theta)
        wires = [int(w) for w in tc.meta["inner_wires"]]
        start, stop = (int(x) for x in tc.meta["inner_span"])
        assert len(wires) == nd + n_prog_anc and len(set(wires)) == len(wires)
        pl = M.lat.plaquettes[P]
        assert [tc.qubits[w] for w in wires[:4]] == [pl[k] for k in "brtl"]          # spin-network link bit l = qubit l
        assert all(w >= len(tc.qubits) for w in wires[4:])                             # corner qubits and ancillas: clean wires
        want = [(n, tuple(wires[q] if q < nd else wires[q - no] for q in qs), p) for n, qs, p in ops]
        inner = circuit_ops(tc.circuit, drop_identity=False)[start:stop]
        inner = [(n, qs, p) for n, qs, p in inner if not (n in ("p", "rz") and abs(p[0]) < 1e-15)]
        assert same_ops(inner, want), f"2x{Lx} plaq{P}: inner circuit is not the archive circuit"
        cx_c = fenc("counts").logical(tc.circuit)["cx"]
        cx_g = fenc("counts").logical(_build("spinnet", Lx, "plaq", P, theta, variant="general").circuit)["cx"]
        assert cx_c - ARCHIVE_CX["spinnet"] == cx_g - GENERAL_INNER_CX["spinnet"]
        assert cx_c <= {0: 35, 2: 105, 4: 175}[_n_three_valent(Lx, P)]
        assert tc.meta["archive_id"] == ARCHIVE["spinnet"] and tc.meta["program_sha256"] == e["program_sha256"]


@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_M4_A3_lsh_compressed_is_a_derived_row(Lx):
    """LSH: transcoder around the spin-network compressed circuit; the CX and rotation differences to the general
    variant equal the spin network's; labelled as derived (su2qc-encoding has no LSH archive)."""
    theta = _dt(Lx); counts = fenc("counts")
    for P in range(Lx - 1):
        c = {(n, v): counts.logical(_build(n, Lx, "plaq", P, theta, variant=v).circuit)
             for n in ("spinnet", "lsh") for v in ("general", "compressed")}
        for key in ("cx", "n_rot", "t_fixed"):
            assert c[("lsh", "compressed")][key] - c[("lsh", "general")][key] == \
                   c[("spinnet", "compressed")][key] - c[("spinnet", "general")][key], (P, key)
        tc = _build("lsh", Lx, "plaq", P, theta)
        assert tc.meta.get("derived") is True and tc.meta.get("archive_id") is None


@pytest.mark.parametrize("name", ENCODINGS)
def test_M4_N1_other_terms_are_the_general_circuits(name):
    """Variant "compressed" changes the plaquette only: the diagonal and every hopping circuit are those of variant
    "general", gate for gate, on the same qubits (2x2 and 2x3)."""
    for Lx in (2, 3):
        theta = _dt(Lx)
        for kind, index in term_list(Lx):
            if kind == "plaq":
                continue
            a = _build(name, Lx, kind, index, theta, variant="compressed")
            b = _build(name, Lx, kind, index, theta, variant="general")
            assert list(a.qubits) == list(b.qubits) and a.n_anc == b.n_anc
            assert same_ops(circuit_ops(a.circuit, False), circuit_ops(b.circuit, False)), (name, Lx, kind, index)


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_M4_N2_step_counts(name, Lx):
    """CX of the compressed step = CX of the general step - (number of plaquettes) x (294 - 111) for the 12-qubit
    encoding and x (54 - 31) for the spin network and LSH; the step has the same number of circuits in the same order."""
    theta = _dt(Lx); counts = fenc("counts")
    sg = fenc("terms").build_step(name, Lx, theta, G2, variant="general")
    sc = fenc("terms").build_step(name, Lx, theta, G2, variant="compressed")
    assert len(sg) == len(sc)
    cx_g = sum(counts.logical(tc.circuit)["cx"] for tc in sg)
    cx_c = sum(counts.logical(tc.circuit)["cx"] for tc in sc)
    saving = (294 - 111) if name == "twelve" else (54 - 31)
    assert cx_g - cx_c == (Lx - 1) * saving
    assert max(tc.circuit.num_qubits for tc in sc) <= 62


# ------------------------------------------------------------------------------------------------ r05-F2-005 verdicts
@pytest.mark.parametrize("Lx,P", _plaq_params())
def test_M4_F1_archive_best_r05_F2_005_needs_the_gauss_law_rewiring(Lx, P):
    """The archive's best 12-qubit entry reads four outer q_j bits.  (a) It is not outer-blind (outer="none" raises);
    (b) with its outer wires at |0> it is WRONG on the ladder (error >= 1e-3; prototype 0.029-0.061 at theta = dt);
    (c) with the reads rewired to the Gauss-law parity n_{x,0} xor n_{x,1} xor j_third at corners c00 and c11 it is
    exact, at 111 CX plus 2 per three-valent corner among c00, c11."""
    theta = _dt(Lx); codec = _codec("twelve", Lx); M = skqd_model(Lx)
    build = fenc("terms.twelve").plaquette_archive
    cols = local_cover(Lx, "plaq", P, cap=CAP[Lx])
    with pytest.raises(ValueError):
        build(Lx, P, theta, G2, entry_id="r05-F2-005", outer="none")
    tz = build(Lx, P, theta, G2, entry_id="r05-F2-005", outer="zero")
    assert term_error(codec, tz, Lx, "plaq", P, theta, G2, MASS, cols)[0] >= 1e-3
    tg = build(Lx, P, theta, G2, entry_id="r05-F2-005", outer="gauss")
    err, _ = term_error(codec, tg, Lx, "plaq", P, theta, G2, MASS, cols)
    assert err <= TOL_EXACT, f"2x{Lx} plaq{P} r05-F2-005 rewired: {err:.3e}"
    pl = M.lat.plaquettes[P]; ends = M.lat.ends(); lay = codec.layout()
    links = [pl[k] for k in "brtl"]
    assert list(tg.qubits[:12]) == [3 * l + i for l in links for i in range(3)]
    allowed, n3 = set(), 0
    for c in ("c00", "c11"):
        s = pl[c]
        allowed.update(lay["sites"][s]["modes"])
        third = [l for l, _ in ends[s] if l not in links]
        n3 += len(third)
        allowed.update(lay["links"][l]["qj"] for l in third)
    assert set(tg.qubits[12:]) <= allowed
    assert 111 <= fenc("counts").logical(tg.circuit)["cx"] <= 111 + 2 * n3


def test_M4_F2_plaquette_archive_default_is_the_compressed_variant():
    """plaquette_archive(..., "r05-F4-005", outer="none") is the circuit of build_term(..., variant="compressed")."""
    Lx = 3; theta = _dt(Lx)
    for P in range(Lx - 1):
        a = fenc("terms.twelve").plaquette_archive(Lx, P, theta, G2)
        b = _build("twelve", Lx, "plaq", P, theta)
        assert list(a.qubits) == list(b.qubits) and a.n_anc == b.n_anc
        assert same_ops(circuit_ops(a.circuit, False), circuit_ops(b.circuit, False))

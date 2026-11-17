"""M3 -- general per-term circuits, state preparation, Trotter (coarse) step and gate counts in the three encodings,
plan prompts/002 section 5 (M3).

Interface under test (plan section 4.3):
    fenc.terms.build_term(name, Lx, kind, index, theta, g2, m=None, variant="general") -> TermCircuit
        kind in ("diag", "hop", "plaq");  the circuit implements exp(-i theta H_gamma), H_gamma of skqd.krylov.term_groups
    fenc.terms.build_prepare(name, Lx, basis_index) -> TermCircuit      |0...0> -> |enc(basis state)>
    fenc.terms.build_step(name, Lx, theta, g2, m=None, variant="general") -> list[TermCircuit]
        applied in list order = diag, hop_0, ..., plaq_0, ... (a frame change at the two ends of the list is allowed)
    TermCircuit: .circuit (qiskit QuantumCircuit; wires 0..k-1 = the data qubits .qubits, ancilla wires after, clean in
                 and out), .qubits (global data-qubit indices of the codec register), .n_anc, .meta (dict)
    fenc.counts.logical(circuit) -> dict(cx, n_rot, t_fixed, depth, qubits)   (level-0 lowering of su2plaq.metrics.logical)
    fenc.counts.cz_all_to_all(circuit, seed) -> dict(cz, depth, depth_2q)     (gate S2 settings: rz/sx/x/cz, level 3)
Every circuit is simulated by the vendored sparse simulator through conftest.apply_term_circuit; a dirty ancilla or any
amplitude outside the data register counts as error.  Tolerances: plan section 7 (T7-T9).
"""
import numpy as np
import pytest

from conftest import (ENCODINGS, POINTS, TOL_EXACT, apply_term_circuit, column_errors, encode_columns,
                      encode_superpositions, exact_reference, fenc, local_cover, skqd_model, term_error, term_list)

G2, MASS = POINTS[0]
CAP = {2: None, 3: None, 4: 400}       # 2x4: seeded subset of the local cover (plan section 7, T8)


def _codec(name, Lx):
    return fenc("codecs").get_codec(name, Lx)


def _dt(Lx, g2=G2, twoB=0):
    return float(exact_reference(Lx, g2, twoB).dt)


def _term_params():
    out = []
    for Lx in (2, 3, 4):
        for kind, index in term_list(Lx):
            marks = [pytest.mark.slow] if Lx == 4 else []
            out.append(pytest.param(Lx, kind, index, id=f"2x{Lx}-{kind}{index}", marks=marks))
    return out


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,kind,index", _term_params())
def test_M3_T1_term_exact_on_the_local_cover(name, Lx, kind, index):
    """exp(-i theta H_gamma) on a set of basis states of the B = 0 and B = 1 sectors that covers every local label of
    the term, theta = dt(B = 0), g^2 = 4, m = 0.75; one global phase per term; ancillas clean."""
    theta = _dt(Lx)
    codec = _codec(name, Lx)
    tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
    assert len(tc.qubits) + tc.n_anc == tc.circuit.num_qubits and max(tc.qubits) < codec.n_qubits
    cols = local_cover(Lx, kind, index, cap=CAP[Lx])
    err, _ = term_error(codec, tc, Lx, kind, index, theta, G2, MASS, cols)
    assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_M3_T2_terms_at_a_second_angle_and_coupling(name, Lx):
    """Angles are computed, not stored: g^2 = 2, m = 0.375, theta = 2.5 dt; the diagonal term, the first x-link and the
    first y-link hopping term and every plaquette."""
    g2, m = POINTS[1]
    theta = 2.5 * _dt(Lx, g2)
    M = skqd_model(Lx); codec = _codec(name, Lx)
    lx = next(l for l, (_, _, d) in enumerate(M.lat.links) if d == "x")
    ly = next(l for l, (_, _, d) in enumerate(M.lat.links) if d == "y")
    for kind, index in [("diag", 0), ("hop", lx), ("hop", ly)] + [("plaq", p) for p in range(len(M.lat.plaquettes))]:
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, g2)
        err, _ = term_error(codec, tc, Lx, kind, index, theta, g2, m, local_cover(Lx, kind, index))
        assert err <= TOL_EXACT, f"{name} 2x{Lx} {kind}{index}: {err:.3e}"


@pytest.mark.parametrize("name", ENCODINGS)
def test_M3_T3_negative_controls(name):
    """The error measure detects a wrong angle, a wrong sign of the angle and the wrong term (2x2, plaquette 0 and
    hopping link 0); a circuit that passes T1 by accident of the measure is excluded."""
    Lx = 2; theta = _dt(Lx); codec = _codec(name, Lx)
    for kind, index in (("plaq", 0), ("hop", 0)):
        cols = local_cover(Lx, kind, index)
        tc = fenc("terms").build_term(name, Lx, kind, index, theta, G2)
        assert term_error(codec, tc, Lx, kind, index, 1.5 * theta, G2, MASS, cols)[0] >= 1e-3
        assert term_error(codec, tc, Lx, kind, index, -theta, G2, MASS, cols)[0] >= 1e-3
    tc = fenc("terms").build_term(name, Lx, "hop", 0, theta, G2)
    assert term_error(codec, tc, Lx, "hop", 1, theta, G2, MASS, local_cover(Lx, "hop", 1))[0] >= 1e-3


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_M3_P1_reference_preparation(name, Lx):
    """|0...0> -> |enc(reference)> for every reference configuration of skqd.krylov.references (B = 0 and B = 1)."""
    from skqd.krylov import references
    M = skqd_model(Lx); codec = _codec(name, Lx)
    for twoB in (0, 2):
        for r in references(M.basis, twoB):
            tc = fenc("terms").build_prepare(name, Lx, int(r))
            z = np.zeros(1, dtype=np.int64)
            k1, c1, a1, slack = apply_term_circuit(tc, z, z, np.ones(1, dtype=np.complex128), 1)
            err, _ = column_errors((k1, c1, a1), encode_columns(codec, [int(r)]), 1, slack)
            assert err <= TOL_EXACT, f"{name} 2x{Lx} reference {r}: {err:.3e}"


def _step_error(name, Lx, twoB, refs, ks, g2=G2, m=MASS):
    from skqd.krylov import apply_groups, basis_vector, term_groups
    M = skqd_model(Lx); codec = _codec(name, Lx)
    dt = _dt(Lx, g2, twoB)
    groups = term_groups(M.terms, g2, m)
    worst = 0.0
    for k in ks:
        theta = k * dt
        step = fenc("terms").build_step(name, Lx, theta, g2)
        K, C, A = encode_columns(codec, refs)
        slack = np.zeros(len(refs))
        for tc in step:
            K, C, A, s = apply_term_circuit(tc, K, C, A, len(refs))
            slack += s
        V = np.stack([apply_groups(groups, basis_vector(M.basis.dim, int(r)), theta) for r in refs], axis=1)
        V[np.abs(V) < 1e-15] = 0.0
        err, _ = column_errors((K, C, A), encode_superpositions(codec, V), len(refs), slack)
        worst = max(worst, err)
    return worst


@pytest.mark.parametrize("name", ENCODINGS)
@pytest.mark.parametrize("Lx,ks,nref", [(2, (1, 4), None), (3, (1,), None), pytest.param(4, (1,), 1, marks=pytest.mark.slow)])
def test_M3_S1_coarse_step_equals_the_package_coarse_state(name, Lx, ks, nref):
    """The assembled step (term order of krylov.term_groups, angle k dt) applied to the encoded references equals the
    encoding of skqd.krylov.apply_groups(...): all references at 2x2 (k = 1 and 4) and 2x3 (k = 1); the first reference
    of each sector at 2x4."""
    from skqd.krylov import references
    M = skqd_model(Lx)
    for twoB in (0, 2):
        refs = [int(r) for r in references(M.basis, twoB)][:nref]
        err = _step_error(name, Lx, twoB, refs, ks)
        assert err <= TOL_EXACT, f"{name} 2x{Lx} B={twoB // 2}: {err:.3e}"


# ------------------------------------------------------------------------------------------------ counts
@pytest.mark.parametrize("name", ENCODINGS)
def test_M3_N1_logical_counts_are_the_vendored_lowering(name):
    """CX, rotations, fixed T and depth come from the level-0 lowering of su2plaq.metrics.logical (macro gates such as
    rccx / ccx are counted lowered, never from raw count_ops)."""
    from su2plaq.metrics.logical import logical_metrics
    theta = _dt(2)
    for kind, index in term_list(2):
        tc = fenc("terms").build_term(name, 2, kind, index, theta, G2)
        got = fenc("counts").logical(tc.circuit)
        ref = logical_metrics(tc.circuit)
        for key in ("cx", "n_rot", "t_fixed", "depth"):
            assert got[key] == ref[key], (name, kind, index, key)
        assert got["qubits"] == tc.circuit.num_qubits


@pytest.mark.parametrize("Lx", (2, 3))
def test_M3_N2_twelve_plaquette_is_the_vendored_general_circuit(Lx):
    """12-qubit encoding: the plaquette term is su2plaq.circuits.twelve.build_UB(beta) on the 12 link qubits of the
    plaquette, beta = theta / (2 g^2): 294 CX, 6 rotations, 312 fixed T, 22 ancillas on every plaquette
    (vendored results/twelve/UB.json; reproduced by scratch/planner/proto_twelve_plaq.py); the diagonal term has no CX."""
    from su2plaq.circuits import twelve as c12
    from su2plaq.metrics.logical import logical_metrics
    theta = _dt(Lx); M = skqd_model(Lx)
    want = logical_metrics(c12.build_UB(theta / (2 * G2)))
    assert (want["cx"], want["n_rot"], want["t_fixed"]) == (294, 6, 312)
    for p in range(len(M.lat.plaquettes)):
        tc = fenc("terms").build_term("twelve", Lx, "plaq", p, theta, G2)
        got = fenc("counts").logical(tc.circuit)
        assert (got["cx"], got["n_rot"], got["t_fixed"]) == (294, 6, 312)
        pl = M.lat.plaquettes[p]
        assert sorted(tc.qubits) == sorted(3 * pl[k] + i for k in "brtl" for i in range(3)) and tc.n_anc == 22
    d = fenc("terms").build_term("twelve", Lx, "diag", 0, theta, G2)
    assert fenc("counts").logical(d.circuit)["cx"] == 0 and d.n_anc == 0


@pytest.mark.parametrize("name", ENCODINGS)
def test_M3_N3_cz_all_to_all_matches_gate_S2_settings(name):
    """CZ count as gate S2: transpile(basis rz, sx, x, cz; optimization_level 3; seed_transpiler in 7, 8, 9; no coupling map)."""
    from qiskit import transpile
    theta = _dt(2)
    tc = fenc("terms").build_term(name, 2, "hop", 1, theta, G2)
    for seed in (7, 8, 9):
        tq = transpile(tc.circuit, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3, seed_transpiler=seed)
        got = fenc("counts").cz_all_to_all(tc.circuit, seed)
        assert got["cz"] == int(tq.count_ops().get("cz", 0))
        assert got["depth"] == int(tq.depth())
        assert got["depth_2q"] == int(tq.depth(lambda inst: inst.operation.num_qubits == 2))

"""Step 3.7: LSH transcoder T (phase-free on valid codes), T^dagger C T term circuits, reference preparation."""
import numpy as np
import pytest
from qiskit.quantum_info import Operator

import fenc  # noqa: F401
from fenc import counts, sim
from fenc.codecs import get_codec
from fenc.terms import build_prepare, build_term, lsh

SEED = 20261116
ALLOWED = {"x", "z", "s", "sdg", "h", "t", "tdg", "rz", "ry", "p", "cp", "cx", "ccx", "rccx", "cz", "cry", "crz", "crx", "ch", "ccz", "swap"}


def _spin_key(Lx, k, spin_wire):
    """Spin-network codeword of basis state k, placed on the LSH wires given by T's wire map."""
    cs = get_codec("spinnet", Lx)
    sk = int(cs.encode(k)[0][0])
    out = 0
    for q in range(cs.n_qubits):
        if (sk >> q) & 1:
            out |= 1 << spin_wire[q]
    return out


def _check_T_on_labels(Lx, labels):
    cl = get_codec("lsh", Lx)
    T = lsh.transcoder(Lx)
    Td = lsh.transcoder(Lx, dagger=True)
    assert T.n_anc == 0 and T.qubits == list(range(cl.n_qubits))
    keys = np.array([int(cl.encode(int(k))[0][0]) for k in labels], dtype=np.int64)
    want = np.array([_spin_key(Lx, int(k), T.meta["spin_wire"]) for k in labels], dtype=np.int64)
    cols = np.arange(len(keys))
    K, C, A, slack = sim.apply(T, keys, cols, np.ones(len(keys), dtype=np.complex128), len(keys))
    assert len(K) == len(keys) and (C == cols).all(), "T must send every valid code to exactly one string (clean ancillas, no branching)"
    assert (K == want).all(), "T|code> is not the spin-network code with every other wire 0"
    assert np.abs(A - 1.0).max() <= 1e-12, f"T is not phase-free: {np.abs(A - 1.0).max():.2e}"
    assert slack.max() <= 1e-12
    K2, C2, A2, s2 = sim.apply(Td, K, C, A, len(keys))
    assert (K2 == keys).all() and (C2 == cols).all() and np.abs(A2 - 1.0).max() <= 1e-12 and s2.max() <= 1e-12


def test_transcoder_all_labels_2x2():
    _check_T_on_labels(2, range(get_codec("lsh", 2).basis.dim))


def test_transcoder_all_labels_2x3():
    _check_T_on_labels(3, range(get_codec("lsh", 3).basis.dim))


def test_transcoder_sampled_labels_2x4():
    dim = get_codec("lsh", 4).basis.dim
    labels = np.sort(np.random.default_rng(SEED).choice(dim, 4000, replace=False))
    _check_T_on_labels(4, labels)


@pytest.mark.parametrize("kind,wires", [("corner", 3), ("interior", 6)])
def test_site_map_is_an_involution_free_permutation_and_has_uniform_phase(kind, wires):
    """The site map alone (one site of a 2x3 ladder: corner site 0, interior site 2) is unitary, a permutation of the 2^k basis states
    with unit entries up to phases, and +1 (global phase removed) on every site-valid local code."""
    site = 0 if kind == "corner" else 2
    T = lsh.transcoder(3, sites=[site], clear=False)
    U = Operator(T.circuit).data
    assert U.shape == (2 ** wires, 2 ** wires)
    assert np.abs(U.conj().T @ U - np.eye(2 ** wires)).max() <= 1e-12
    assert (np.abs(U).max(axis=0) > 0.999999).all(), "not a (phased) permutation"
    cod = lsh._valid_codes(kind)
    assert len(cod) == {"corner": 6, "interior": 13}[kind]
    d = lsh._CORNER if kind == "corner" else lsh._INTERIOR
    for code, (f, v) in cod:
        want = v << d["v_wire"]
        for w, x in zip(d["flux_wires"], f):
            want |= x << w
        assert abs(U[want, code] - 1.0) <= 1e-12
    Td = lsh.transcoder(3, sites=[site], clear=False, dagger=True)
    assert np.abs(Operator(Td.circuit).data @ U - np.eye(2 ** wires)).max() <= 1e-12


def test_transcoder_cx_counts_per_site_type():
    cx = {}
    for kind, Lx, site in (("corner", 3, 0), ("interior", 3, 2)):
        cx[kind] = counts.logical(lsh.transcoder(Lx, sites=[site], clear=False).circuit)["cx"]
    assert cx["corner"] <= 8 and cx["interior"] <= 21     # the designed counts (3 CX per rccx, 6 per ccx)
    for Lx in (2, 3, 4):
        T = lsh.transcoder(Lx)
        assert set(T.circuit.count_ops()) <= ALLOWED


def _term_cases():
    return [(2, "diag", 0), (2, "hop", 0), (2, "hop", 1), (2, "plaq", 0), (3, "hop", 2), (3, "plaq", 1), (3, "diag", 0)]


@pytest.mark.parametrize("Lx,kind,index", _term_cases())
def test_term_circuit_structure_cx_and_clean_ancillas_per_key(Lx, kind, index):
    cl = get_codec("lsh", Lx)
    theta = 0.37
    tc = build_term("lsh", Lx, kind, index, theta, 4.0)
    sp = build_term("spinnet", Lx, kind, index, theta, 4.0)
    assert tc.n_anc == sp.n_anc and tc.circuit.num_qubits == len(tc.qubits) + tc.n_anc <= 62
    assert max(tc.qubits) < cl.n_qubits and len(set(tc.qubits)) == len(tc.qubits)
    assert set(tc.circuit.count_ops()) <= ALLOWED
    # CX = spin-network term + T + T^dagger of the transcoded sites (clearing exactly the changed links)
    meta = tc.meta
    T = lsh.transcoder(Lx, sites=meta["transcoded_sites"], clear=lsh._changed_links(cl, kind, index))
    assert counts.logical(tc.circuit)["cx"] == counts.logical(sp.circuit)["cx"] + 2 * counts.logical(T.circuit)["cx"]
    # ancillas are clean key by key: every basis state is its own column, slack must be zero for all of them
    rng = np.random.default_rng(SEED)
    labels = rng.choice(cl.basis.dim, min(60, cl.basis.dim), replace=False)
    keys = np.array([int(cl.encode(int(k))[0][0]) for k in labels], dtype=np.int64)
    _, _, _, slack = sim.apply(tc, keys, np.arange(len(keys)), np.ones(len(keys), dtype=np.complex128), len(keys))
    assert slack.max() <= 1e-12


def test_build_prepare_is_x_on_the_codeword_bits():
    for Lx in (2, 3):
        cl = get_codec("lsh", Lx)
        for k in (0, 5, cl.basis.dim - 1):
            tc = build_prepare("lsh", Lx, k)
            z = np.zeros(1, dtype=np.int64)
            K, C, A, s = sim.apply(tc, z, z, np.ones(1, dtype=np.complex128), 1)
            assert len(K) == 1 and int(K[0]) == int(cl.encode(k)[0][0]) and abs(A[0] - 1) <= 1e-14 and s[0] == 0
            assert counts.logical(tc.circuit)["cx"] == 0


def test_only_the_general_and_compressed_variants_exist():
    # "compressed" is implemented since plan 003 steps 4.4-4.5, "m7" since step 7.6 (tests/unit/test_terms_m7.py)
    with pytest.raises(ValueError):
        build_term("lsh", 2, "hop", 0, 0.1, 4.0, variant="nope")
    with pytest.raises(ValueError):
        lsh.build_step(2, 0.1, 4.0, variant="nope")

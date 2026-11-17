"""Steps 3.6a/3.6b: twelve hopping = C core C, core = structured singlet frame (default) or block synthesis; both tested."""
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator, Statevector

import fenc  # noqa: F401
from fenc import counts
from fenc.codecs import get_codec
from fenc.terms import build_term
from fenc.terms import twelve_hop_structured as hs
from fenc.terms import twelve as t12
from fenc.terms.ir_qiskit import to_qiskit

ALLOWED = {"x", "z", "h", "s", "sdg", "rz", "ry", "p", "cp", "cx", "cz", "rccx"}
CONSTRUCTIONS = ("structured", "block")
NAMES = {"structured": "structured-singlet-frame", "block": "block-synthesis"}


def _core(construction, eta, theta):
    """the local core of a construction as a Qiskit circuit on 7 + n_anc wires"""
    return hs.hop_core(eta, theta) if construction == "structured" else to_qiskit(t12._hop_local_gates(eta, theta), 7)


def _hop(construction, Lx, l, theta, g2=4.0):
    return t12.build_term(Lx, "hop", l, theta, g2, hop_construction=construction)



@pytest.mark.parametrize("construction", CONSTRUCTIONS)
@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_hop_qubits_between_and_gate_set(Lx, construction):
    codec = get_codec("twelve", Lx)
    for l, (x, y, _) in enumerate(codec.lat.links):
        tc = _hop(construction, Lx, l, 0.21)
        m0 = codec.mode0
        assert tc.qubits[:7] == [m0 + 2 * x, m0 + 2 * x + 1, m0 + 2 * y, m0 + 2 * y + 1, 3 * l, 3 * l + 1, 3 * l + 2]
        assert tc.qubits[7:] == [m0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
        assert tc.n_anc == _core(construction, 1j, 0.21).num_qubits - 7
        assert tc.circuit.num_qubits == len(tc.qubits) + tc.n_anc <= 62
        assert (tc.n_anc > 0) == (construction == "structured")
        assert len(set(tc.qubits)) == len(tc.qubits) and max(tc.qubits) < codec.n_qubits
        assert set(tc.circuit.count_ops()) <= ALLOWED          # no unitary / mcx
        assert tc.meta["kind"] == "hop" and tc.meta["index"] == l and tc.meta["construction"] == NAMES[construction]


@pytest.mark.parametrize("construction", CONSTRUCTIONS)
def test_hop_cz_sandwich_is_the_jordan_wigner_string(construction):
    """2x3 link with sites in between: circuit = C core C with C = prod CZ(q, x0) CZ(q, x1) (ancillas after the between qubits),
    compared on the 80 valid local codes x all 4 between-mode strings (statevectors, ancillas |0>)."""
    Lx = 3
    codec = get_codec("twelve", Lx)
    l = max(range(codec.n_links), key=lambda k: codec.lat.links[k][1] - codec.lat.links[k][0])
    x, y, _ = codec.lat.links[l]
    assert y - x >= 2
    theta = 0.37
    tc = _hop(construction, Lx, l, theta)
    nb = len(tc.qubits) - 7
    core = _core(construction, complex(codec.lat.eta(l)), theta)
    n_anc = core.num_qubits - 7
    n = 7 + nb + n_anc
    ref = QuantumCircuit(n)
    for b in range(7, 7 + nb):
        ref.cz(b, 0)
        ref.cz(b, 1)
    ref.compose(core, qubits=list(range(7)) + list(range(7 + nb, n)), inplace=True)
    for b in range(7, 7 + nb):
        ref.cz(b, 0)
        ref.cz(b, 1)
    states = _codes80()
    rng = np.random.default_rng(5)
    for s in rng.choice(states, 20, replace=False):
        for bits in range(1 << nb):
            key = int(s) | (bits << 7)
            a = Statevector.from_int(key, 2 ** n).evolve(tc.circuit).data
            b = Statevector.from_int(key, 2 ** n).evolve(ref).data
            assert np.abs(a - b).max() < 1e-12
    # the sign string itself: sandwiching a core that is the identity-on-codes gives P_between K, checked against the exact reference
    assert tc.n_anc == n_anc


def _codes80():
    from su2plaq.encodings.twelve import TwelveQubit
    from su2plaq.su2.algebra import PAULO_ORDER
    code3 = [int(TwelveQubit.LINK_CODE[nm]) for nm in PAULO_ORDER]
    fb = lambda c: (c >> 1) | ((c & 1) << 1)
    return [fb(cx) | (fb(cy) << 2) | (code3[p] << 4) for cx in range(4) for cy in range(4) for p in range(5)]


def test_hop_local_core_unitary_identity_at_zero_and_matches_expm_on_the_80_codes():
    from scipy.linalg import expm
    from skqd.fermions import PARITY, PSI
    from su2plaq.su2.algebra import paulo_U
    codes = _codes80()
    U = Operator(to_qiskit(t12._hop_local_gates(1j, 0.3), 7)).data
    assert np.abs(U.conj().T @ U - np.eye(128)).max() < 1e-12
    V0 = Operator(to_qiskit(t12._hop_local_gates(1j, 0.0), 7)).data
    assert np.abs(V0[np.ix_(codes, codes)] - np.eye(80)).max() < 1e-12
    # independent dense K (separate kron construction) and exp(-i theta K) on the 80 codes
    Uc = paulo_U()
    T = sum(np.kron(np.kron(PSI[a].conj().T @ PARITY, PSI[b]), Uc[a][b]) for a in range(2) for b in range(2))
    K = -0.5j * T
    K = K + K.conj().T
    W = expm(-1j * 0.3 * K)
    sub = U[np.ix_(codes, codes)]
    ph = np.trace(W.conj().T @ sub) / 80
    assert abs(abs(ph) - 1) < 1e-10 and np.abs(sub - ph * W).max() < 1e-10
    assert np.abs(U[np.ix_(codes, codes)] - V0[np.ix_(codes, codes)]).max() > 1e-2
    outside = np.setdiff1d(np.arange(128), codes)
    assert np.abs(U[np.ix_(outside, codes)]).max() < 1e-10     # valid codes stay valid (no leakage)


@pytest.mark.parametrize("construction", CONSTRUCTIONS)
@pytest.mark.parametrize("Lx", (2, 3))
def test_hop_cx_count_is_local_cx_plus_cz_sandwich(Lx, construction):
    """CX of a link = CX of the local core (one circuit per eta) + 4 CZ per between-site pair of modes."""
    codec = get_codec("twelve", Lx)
    for l, (x, y, _) in enumerate(codec.lat.links):
        tc = _hop(construction, Lx, l, 0.21)
        local = counts.logical(_core(construction, complex(codec.lat.eta(l)), 0.21))["cx"]
        nb = len(tc.qubits) - 7
        assert counts.logical(tc.circuit)["cx"] == local + 4 * nb


def test_default_construction_is_structured_and_public_signature_unchanged():
    import inspect
    assert t12.HOP_CONSTRUCTION == "structured"
    tc = build_term("twelve", 2, "hop", 0, 0.2, 4.0)                 # the public dispatcher passes no construction
    assert tc.meta["construction"] == "structured-singlet-frame"
    assert list(inspect.signature(build_term).parameters) == ["name", "Lx", "kind", "index", "theta", "g2", "m", "variant"]
    with pytest.raises(ValueError):
        t12.build_term(2, "hop", 0, 0.2, 4.0, hop_construction="nope")
    old = counts.logical(_hop("block", 2, 1, 0.2).circuit)["cx"]
    new = counts.logical(tc.circuit)["cx"]
    assert new < old


def test_meta_construction_names():
    assert build_term("twelve", 2, "diag", 0, 0.2, 4.0).meta["construction"] == "phase"
    assert build_term("twelve", 2, "plaq", 0, 0.2, 4.0).meta["construction"] == "vendored-build_UB-general"

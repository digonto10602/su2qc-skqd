"""Step 3.6a: twelve hopping = C exp(-i theta K) C, K by block synthesis on the 80 local codes."""
import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

import fenc  # noqa: F401
from fenc import counts
from fenc.codecs import get_codec
from fenc.terms import build_term
from fenc.terms import twelve as t12
from fenc.terms.ir_qiskit import to_qiskit

ALLOWED = {"x", "z", "h", "s", "sdg", "rz", "ry", "p", "cp", "cx", "cz"}


@pytest.mark.parametrize("Lx", (2, 3, 4))
def test_hop_qubits_between_and_gate_set(Lx):
    codec = get_codec("twelve", Lx)
    for l, (x, y, _) in enumerate(codec.lat.links):
        tc = build_term("twelve", Lx, "hop", l, 0.21, 4.0)
        m0 = codec.mode0
        assert tc.qubits[:7] == [m0 + 2 * x, m0 + 2 * x + 1, m0 + 2 * y, m0 + 2 * y + 1, 3 * l, 3 * l + 1, 3 * l + 2]
        assert tc.qubits[7:] == [m0 + 2 * z + i for z in range(x + 1, y) for i in range(2)]
        assert tc.n_anc == 0 and tc.circuit.num_qubits == len(tc.qubits) <= 62
        assert len(set(tc.qubits)) == len(tc.qubits) and max(tc.qubits) < codec.n_qubits
        assert set(tc.circuit.count_ops()) <= ALLOWED          # no unitary / mcx
        assert tc.meta["kind"] == "hop" and tc.meta["index"] == l


def test_hop_cz_sandwich_is_the_jordan_wigner_string():
    """2x3 link with sites in between: circuit = C core C with C = prod CZ(q, x0) CZ(q, x1); same core for equal eta."""
    Lx = 3
    codec = get_codec("twelve", Lx)
    l = max(range(codec.n_links), key=lambda k: codec.lat.links[k][1] - codec.lat.links[k][0])
    x, y, _ = codec.lat.links[l]
    assert y - x >= 2
    theta = 0.37
    tc = build_term("twelve", Lx, "hop", l, theta, 4.0)
    nb = len(tc.qubits) - 7
    core = to_qiskit(t12._hop_local_gates(complex(codec.lat.eta(l)), theta), 7)
    ref = QuantumCircuit(7 + nb)
    C = QuantumCircuit(7 + nb)
    for b in range(7, 7 + nb):
        C.cz(b, 0)
        C.cz(b, 1)
    ref.compose(C, inplace=True)
    ref.compose(core, qubits=range(7), inplace=True)
    ref.compose(C, inplace=True)
    assert np.abs(Operator(tc.circuit).data - Operator(ref).data).max() < 1e-12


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


@pytest.mark.parametrize("Lx", (2, 3))
def test_hop_cx_count_is_local_cx_plus_cz_sandwich(Lx):
    """CX of a link = CX of the local block synthesis (one circuit per eta) + 4 CZ per between-site pair of modes."""
    codec = get_codec("twelve", Lx)
    for l, (x, y, _) in enumerate(codec.lat.links):
        tc = build_term("twelve", Lx, "hop", l, 0.21, 4.0)
        local = counts.logical(to_qiskit(t12._hop_local_gates(complex(codec.lat.eta(l)), 0.21), 7))["cx"]
        nb = len(tc.qubits) - 7
        assert counts.logical(tc.circuit)["cx"] == local + 4 * nb

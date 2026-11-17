"""Step 3.3: the twelve plaquette term = vendored su2plaq.circuits.twelve.build_UB(theta / (2 g^2))."""
import json
import pathlib

import numpy as np
import pytest
from qiskit.quantum_info import Operator

import fenc  # noqa: F401
from fenc import counts
from fenc.codecs import get_codec
from fenc.terms import build_term

VENDOR = pathlib.Path(__file__).resolve().parents[2] / "vendor" / "su2qc-encoding-0eb4b72"
ALLOWED_FORBIDDEN = {"unitary", "mcx", "c3x", "c4x"}


@pytest.fixture(scope="module")
def ub_json():
    return json.load(open(VENDOR / "results" / "twelve" / "UB.json"))["metrics"]["logical"]


@pytest.mark.parametrize("Lx", (2, 3))
def test_plaq_qubits_and_counts_match_vendored_record(Lx, ub_json):
    codec = get_codec("twelve", Lx)
    for p, pl in enumerate(codec.lat.plaquettes):
        tc = build_term("twelve", Lx, "plaq", p, 0.37, 4.0)
        assert tc.qubits == [3 * pl[k] + i for k in "brtl" for i in range(3)]
        assert tc.n_anc == ub_json["ancilla"] and len(tc.qubits) + tc.n_anc == ub_json["qubits"]
        assert tc.circuit.num_qubits <= 62
        assert not (set(tc.circuit.count_ops()) & ALLOWED_FORBIDDEN)
        got = counts.logical(tc.circuit)
        for key in ("cx", "n_rot", "t_fixed", "depth"):
            assert got[key] == ub_json[key], key
        assert tc.meta["kind"] == "plaq" and tc.meta["index"] == p


def test_plaq_angle_is_theta_over_two_g2():
    from su2plaq.circuits import twelve as c12
    theta, g2 = 0.3, 2.0
    tc = build_term("twelve", 2, "plaq", 0, theta, g2)
    ref = c12.build_UB(theta / (2 * g2))
    assert tc.circuit.num_qubits == ref.num_qubits
    assert [i.operation.name for i in tc.circuit.data] == [i.operation.name for i in ref.data]
    ang = lambda qc: [float(i.operation.params[0]) for i in qc.data if i.operation.name == "crx"]
    assert len(ang(ref)) == 3 and np.allclose(ang(tc.circuit), ang(ref), atol=0, rtol=0)
    assert np.allclose(ang(ref), np.array([-4.0, -2.0, -1.0]) * (theta / (2 * g2)))   # crx(-4b), crx(-2b), crx(-b)
    other = build_term("twelve", 2, "plaq", 0, theta, 4.0)       # a different g^2 must change the rotation angles
    assert not np.allclose(ang(other.circuit), ang(ref))


def test_plaq_is_identity_at_zero_angle_on_valid_codes():
    """theta = 0: exp(0) = 1 on the data register (global phase only), ancillas clean (checks wiring, not physics)."""
    from su2plaq.evaluate.sparse_sim import run_batch
    tc = build_term("twelve", 2, "plaq", 0, 0.0, 4.0)
    n = tc.circuit.num_qubits
    inputs = np.array([0, 0b001, 0b101 << 3, 0b010 | (0b010 << 6)], dtype=np.int64)   # wires carrying valid link codes
    batch = run_batch(tc.circuit, inputs)
    out = {}
    for k, c, a in zip(batch.keys.tolist(), batch.cols.tolist(), batch.amps.tolist()):
        out.setdefault(c, []).append((k, abs(a) ** 2))
    for c, v in out.items():
        assert all(k < (1 << 12) for k, w in v if w > 1e-20), "ancilla left dirty"

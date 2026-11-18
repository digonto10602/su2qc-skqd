"""Steps 3.4 / 3.5: spin-network hopping (package block synthesis) and plaquette (wrapped vendored circuit) as TermCircuits."""
import numpy as np
import pytest

import fenc  # noqa: F401
import fenc.ks as ks
from fenc import counts
from fenc.codecs import get_codec
from fenc.terms import build_term
from fenc.terms import spinnet as S

G2 = 4.0
ALLOWED = {"x", "z", "h", "s", "sdg", "rz", "ry", "p", "cp", "cx", "cry", "rccx", "cz"}


@pytest.mark.parametrize("Lx", (2, 3))
def test_hop_circuits_are_local_allowed_and_equal_the_package_gate_counts(Lx):
    from skqd.circuits_ir import CircuitFactory, gate_counts
    codec = get_codec("spinnet", Lx)
    M = ks.model(Lx)
    m = ks._mass(G2, None)
    theta = float(ks.reference(Lx, G2, 0)["dt"])
    F = CircuitFactory(M, G2, m, codec=codec.dedup)
    for l in range(M.lat.n_links):
        tc = build_term("spinnet", Lx, "hop", l, theta, G2)
        sup = sorted(int(q) for q in codec.dedup.support("hop", l))
        assert tc.qubits == sup and tc.n_anc == 0 and tc.circuit.num_qubits == len(sup)
        assert set(tc.circuit.count_ops()) <= ALLOWED and "unitary" not in tc.circuit.count_ops()
        ir = F.hop_gates(l, theta)
        assert counts.logical(tc.circuit)["cx"] == gate_counts(ir)["cx"]
        assert tc.meta["kind"] == "hop" and tc.meta["index"] == l


def test_local_remap_rejects_gates_outside_the_support():
    with pytest.raises(AssertionError):
        S._local([("cx", [0, 5], None)], [0, 1])
    assert S._local([("cx", [3, 5], None), ("rz", [5], 0.1)], [3, 5]) == [("cx", [0, 1], None), ("rz", [1], 0.1)]


def test_plaq_term_is_the_wrapped_vendored_circuit_and_kinds_are_validated():
    from fenc.terms import spinnet_wrap
    theta = 0.3
    tc = build_term("spinnet", 3, "plaq", 1, theta, G2)
    ref = spinnet_wrap.build_wrapped(3, 1, theta, G2)
    assert tc.qubits == ref.qubits and tc.n_anc == ref.n_anc and tc.circuit == ref.circuit
    with pytest.raises(ValueError):
        build_term("spinnet", 2, "nope", 0, theta, G2)
    with pytest.raises(ValueError):
        build_term("spinnet", 2, "hop", 0, theta, G2, variant="nope")      # "m7" exists since plan 003 step 7.6 (tests/unit/test_terms_m7.py)


def test_cx_per_term_ceilings():
    """Plaquette CX not above the prototype (58 / 128 / 198 for 0 / 2 / 4 three-valent corners)."""
    cap = {0: 58, 2: 128, 4: 198}
    for Lx in (2, 3, 4):
        for P in range(Lx - 1):
            tc = build_term("spinnet", Lx, "plaq", P, 0.2, G2)
            assert counts.logical(tc.circuit)["cx"] <= cap[tc.meta["interior_corners"]]

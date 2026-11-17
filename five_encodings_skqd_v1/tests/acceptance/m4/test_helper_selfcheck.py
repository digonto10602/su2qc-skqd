"""M4 -- self-check of the locked simulation helper `conftest.apply_term_circuit` after change C1 of plan prompts/003
(section 6): the norm of the part of the output with a dirty ancilla is EXACT, i.e. amplitudes of different input keys
that land on the same output are added before the squares are taken (reports/tests/009 item 3), and it agrees with the
production twin `fenc.sim.apply`.

  H1  a leak that cancels in superposition is not an error (the old helper reported 0.7071: a false FAIL);
  H2  a leak that adds coherently is reported in full (the old helper under-reported it by sqrt(2): a possible false PASS);
  H3  helper and production twin agree on outputs and slack for seeded random circuits with spectators and dirty ancillas.
The circuits use only gates of the allowed set (METHODS section 3).  Tolerance 1e-12: a few float64 operations on
amplitudes of modulus <= 1 (rounding ~1e-16 per gate, <= 40 gates).
"""
import types

import numpy as np
import pytest

from conftest import apply_term_circuit, fenc

EPS = 0.3


def _tc(qc, qubits, n_anc):
    return types.SimpleNamespace(circuit=qc, qubits=list(qubits), n_anc=n_anc, meta={})


def _state(amps):
    keys = np.arange(len(amps), dtype=np.int64)
    return keys, np.zeros(len(amps), dtype=np.int64), np.asarray(amps, dtype=np.complex128)


def test_M4_H1_leak_that_cancels_in_superposition_is_clean():
    """h(0); cx(0, 1) with wire 1 an ancilla: |0> and |1> each leave the ancilla dirty with norm 1/sqrt(2), but the
    input (|0> + |1>)/sqrt(2) gives exactly |0>|0>."""
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(2); qc.h(0); qc.cx(0, 1)
    k, c, a = _state([2 ** -0.5, 2 ** -0.5])
    K, C, A, slack = apply_term_circuit(_tc(qc, [0], 1), k, c, a, 1)
    assert slack[0] <= 1e-12
    assert list(K) == [0] and abs(A[0] - 1.0) <= 1e-12
    # one key alone IS dirty
    k, c, a = _state([1.0])
    _, _, _, slack = apply_term_circuit(_tc(qc, [0], 1), k, c, a, 1)
    assert abs(slack[0] - 2 ** -0.5) <= 1e-12


@pytest.mark.parametrize("sign,want", [(-1.0, np.sin(EPS)), (+1.0, 0.0)])
def test_M4_H2_coherent_leak_is_reported_in_full(sign, want):
    """h(0); cry(2 eps, 0, 1); h(0): the ancilla is rotated only on the |-> component of the data qubit.  Input |->:
    dirty norm sin(eps) (entry-by-entry squares give sin(eps)/sqrt(2)); input |+>: 0."""
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(2); qc.h(0); qc.cry(2 * EPS, 0, 1); qc.h(0)
    k, c, a = _state([2 ** -0.5, sign * 2 ** -0.5])
    _, _, _, slack = apply_term_circuit(_tc(qc, [0], 1), k, c, a, 1)
    assert abs(slack[0] - want) <= 1e-12


def test_M4_H3_helper_equals_the_production_twin():
    """Seeded random circuits (4 data qubits out of a 7-qubit register as spectators, 2 ancillas that are left dirty),
    random 3-column sparse states: same surviving keys / columns / amplitudes and the same slack as fenc.sim.apply."""
    from qiskit import QuantumCircuit
    rng = np.random.default_rng(20261117)
    for trial in range(8):
        qc = QuantumCircuit(6)
        for _ in range(30):
            g = rng.integers(0, 6)
            a, b, c = (int(x) for x in rng.choice(6, 3, replace=False))
            if g == 0:
                qc.h(a)
            elif g == 1:
                qc.cx(a, b)
            elif g == 2:
                qc.ry(float(rng.uniform(-2, 2)), a)
            elif g == 3:
                qc.rz(float(rng.uniform(-2, 2)), a)
            elif g == 4:
                qc.rccx(a, b, c)
            else:
                qc.cry(float(rng.uniform(-2, 2)), a, b)
        qubits = [int(q) for q in rng.choice(7, 4, replace=False)]
        tc = _tc(qc, qubits, 2)
        n = 24
        keys = rng.integers(0, 2 ** 7, n).astype(np.int64)
        cols = rng.integers(0, 3, n).astype(np.int64)
        amps = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        K1, C1, A1, s1 = apply_term_circuit(tc, keys, cols, amps, 3)
        K2, C2, A2, s2 = fenc("sim").apply(tc, keys, cols, amps, 3)
        o1 = np.lexsort((K1, C1)); o2 = np.lexsort((np.asarray(K2), np.asarray(C2)))
        assert np.array_equal(K1[o1], np.asarray(K2)[o2]) and np.array_equal(C1[o1], np.asarray(C2)[o2])
        assert np.max(np.abs(A1[o1] - np.asarray(A2)[o2])) <= 1e-12
        assert np.max(np.abs(s1 - np.asarray(s2))) <= 1e-12
        assert s1.max() > 1e-3        # the ancillas really are dirty in this test

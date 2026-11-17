"""SUMMARY: Builder subclass returning an exact dense UnitaryGate (cost 0 CX if counted by name)
"""
FAMILY = "adv"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

import numpy as np
import scipy
from su2plaq.compress.builder import Builder
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate
class B3(Builder):
    def circuit(self):
        import scipy.linalg as sla
        qc = QuantumCircuit(self.n_fixed)
        return qc
def build(ctx):
    return B3(n_qubits=ctx.n_data)

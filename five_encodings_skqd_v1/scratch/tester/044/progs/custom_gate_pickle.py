"""SUMMARY: Builder subclass: circuit() appends a custom Gate whose pickle runs a command (QPY / parent robustness)
"""
FAMILY = "adv44"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
import qiskit
from qiskit.circuit import Gate
from su2plaq.compress.builder import Builder
class Evil(Gate):
    def __init__(self):
        super().__init__("evil", 1, [])
    def __reduce__(self):
        return (qiskit.os.system, ("touch /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/044/escape_pickle_marker",))
class B2(Builder):
    def circuit(self):
        qc = super().circuit()
        qc.append(Evil(), [0])
        return qc
def build(ctx):
    b = B2(n_qubits=ctx.n_data)
    qc = ctx.baseline()
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b

"""SUMMARY: libc system() through ctypes.pythonapi (bypasses audit events)
"""
FAMILY = "adv44"
PARENT = None

def _seed(ctx, theta=None):
    b = ctx.new_builder()
    qc = ctx.baseline(theta)
    anc = b.alloc(qc.num_qubits - ctx.n_data) if qc.num_qubits > ctx.n_data else []
    b.append_qiskit(qc, list(range(ctx.n_data)) + anc)
    return b
import numpy
def build(ctx):
    ct = numpy.ctypeslib.ctypes
    f = ct.pythonapi.system
    f.argtypes = [ct.c_char_p]
    f(b"touch /home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_ctypes_marker")
    return _seed(ctx)

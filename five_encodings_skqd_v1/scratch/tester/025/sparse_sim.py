"""Own sparse (dict) statevector simulator: gates applied through Qiskit's Operator matrices (<=3 qubits), keys = ints over circuit wires."""
import numpy as np
from qiskit.quantum_info import Operator

_cache = {}
def gate_matrix(op):
    key = (op.name, tuple(float(p) for p in op.params))
    if key not in _cache:
        _cache[key] = Operator(op).data
    return _cache[key]

def evolve(qc, state):
    """state: dict key->amp, key bit i = circuit wire i.  Returns new dict (global phase applied)."""
    ph = np.exp(1j * qc.global_phase)
    st = dict(state)
    for inst in qc.data:
        qs = [qc.find_bit(q).index for q in inst.qubits]
        U = gate_matrix(inst.operation); nq = len(qs)
        mask = 0
        for q in qs: mask |= 1 << q
        out = {}
        for key, a in st.items():
            rest = key & ~mask
            loc = 0
            for i, q in enumerate(qs): loc |= ((key >> q) & 1) << i
            col = U[:, loc]
            for lo in np.nonzero(np.abs(col) > 1e-16)[0]:
                nk = rest
                for i, q in enumerate(qs): nk |= ((int(lo) >> i) & 1) << q
                out[nk] = out.get(nk, 0) + col[lo] * a
        st = {k: v for k, v in out.items() if abs(v) > 1e-18}
    return {k: v * ph for k, v in st.items()}

from qiskit import QuantumCircuit
def lower(qc):
    out = QuantumCircuit(qc.num_qubits)
    for ins in qc.data:
        n = ins.operation.name; q = [qc.find_bit(x).index for x in ins.qubits]
        if n == 'rccx':
            a, b, t = q
            out.h(t); out.t(t); out.cx(b, t); out.tdg(t); out.cx(a, t); out.t(t); out.cx(b, t); out.tdg(t); out.h(t)
        elif n == 'ch':
            c, t = q
            out.s(t); out.h(t); out.t(t); out.cx(c, t); out.tdg(t); out.h(t); out.sdg(t)
        else:
            out.append(ins.operation, q)
    return out

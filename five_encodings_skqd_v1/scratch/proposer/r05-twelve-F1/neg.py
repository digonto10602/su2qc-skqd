import numpy as np, itertools
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator
def seq_circ(seq):
    qc = QuantumCircuit(3)
    for g in seq:
        getattr(qc, g[0])(*g[1:])
    return Operator(qc).data
def eqp(A, B):
    k = np.argmax(np.abs(B)); ph = A.flat[k] / B.flat[k]
    return abs(abs(ph) - 1) < 1e-9 and np.allclose(A, ph * B, atol=1e-9)
c1, c2, t = 0, 1, 2
for kind in ('rccx', 'rccxc'):
    s = ['t', 'tdg', 't', 'tdg'] if kind == 'rccx' else ['tdg', 't', 'tdg', 't']
    base = [('h', t), (s[0], t), ('cx', c2, t), (s[1], t), ('cx', c1, t), (s[2], t), ('cx', c2, t), (s[3], t), ('h', t)]
    for n1, n2 in itertools.product((0, 1), repeat=2):
        xs = [('x', c1)] * n1 + [('x', c2)] * n2
        target = seq_circ(xs + base + xs)
        found = []
        for ss in itertools.product(('t', 'tdg'), repeat=4):
            for zpos in ('none', 'pre', 'post'):
                sq = [('h', t), (ss[0], t), ('cx', c2, t), (ss[1], t), ('cx', c1, t), (ss[2], t), ('cx', c2, t), (ss[3], t), ('h', t)]
                if zpos == 'pre': sq = [('z', t)] + sq
                if zpos == 'post': sq = sq + [('z', t)]
                if eqp(seq_circ(sq), target): found.append((ss, zpos))
        print(kind, 'neg c1', n1, 'neg c2', n2, found)

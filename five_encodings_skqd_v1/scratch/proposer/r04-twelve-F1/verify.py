import sys, time
from common import *
from qiskit.quantum_info import Operator
prog = load(ROOT + 'compress/programs/twelve-hop/F1/004-free-cs-exact-tour.py', 'p4')
cases = tasks.get('twelve-hop').cases('full')
def expmh(h, th):
    w, v = np.linalg.eigh(h); return (v * np.exp(-1j * th * w)) @ v.conj().T
for case in cases:
    skel = None
    for th in (0.37, -0.91, 1.7):
        ctx = case.context(th)
        t0 = time.time(); b = prog.build(ctx); dt = time.time() - t0
        qc = b.circuit()
        U = Operator(qc).data
        S = np.asarray(ctx.states)
        sub = U[:, S]                       # columns: data states, ancilla 0
        clean = np.abs(sub[S, :]).sum()
        T = expmh(np.asarray(ctx.h), th)
        M = sub[S, :]
        ph = np.vdot(T.flatten(), M.flatten()); ph /= abs(ph)
        err = np.abs(M - ph * T).max()
        leak = 1 - np.min(np.sum(np.abs(M) ** 2, axis=0))
        sk = [(ins.operation.name, tuple(qc.find_bit(q).index for q in ins.qubits)) for ins in qc.data if len(ins.qubits) > 1]
        if skel is None: skel = sk
        print(ctx.case, th, 'err %.2e leak %.2e' % (err, leak), 'skeleton same', sk == skel, 'build %.2fs' % dt, 'nq', qc.num_qubits)

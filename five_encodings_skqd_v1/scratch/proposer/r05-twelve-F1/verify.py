import sys, time
from common import *
from qiskit.quantum_info import Operator
prog = load(ROOT + 'compress/programs/twelve-hop/F1/005-merged-ch-tdepth.py', 'p5')
if len(sys.argv) > 1 and sys.argv[1] == 'nohint':
    prog.HINTS[0] = dict(prog.HINTS[0], phases=None, mux=None)
if len(sys.argv) > 1 and sys.argv[1] == 'fallback':
    prog.HINTS[0] = dict(prog.HINTS[0], sign=(0,))
from lower import lower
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
        M = U[np.ix_(S, S)]
        T = expmh(np.asarray(ctx.h), th)
        ph = np.vdot(T.flatten(), M.flatten()); ph /= abs(ph)
        err = np.abs(M - ph * T).max()
        leak = 1 - np.min(np.sum(np.abs(M) ** 2, axis=0))
        sk = [(ins.operation.name, tuple(qc.find_bit(q).index for q in ins.qubits)) for ins in qc.data if len(ins.qubits) > 1]
        if skel is None: skel = sk
        lq = lower(qc); ops = lq.count_ops()
        print(ctx.case, th, 'err %.2e leak %.2e' % (err, leak), 'skel same', sk == skel, 'build %.2fs' % dt,
              'cx', ops.get('cx', 0), 'T', ops.get('t', 0) + ops.get('tdg', 0), 'depth', lq.depth(), 'nq', qc.num_qubits)

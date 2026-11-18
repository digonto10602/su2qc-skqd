from common import *
from qiskit.quantum_info import Operator
AN='an'
def analyse(ctx, hint):
    S, h1, comps, cent = prep(ctx)
    ops = PAR.P_ops(hint['kinds'], hint['sw'], hint.get('extra', ()))
    phases = PAR.solve_phases(ops, S, comps, cent, hint['sign'])
    gates = PAR.frame_gates(ops, phases)
    fb = ctx.new_builder(); an = fb.alloc(1)[0]
    PAR.emit(fb, gates, an)
    V = Operator(fb.circuit()).data[:, S]
    G = V @ h1 @ V.conj().T
    return S, h1, comps, cent, ops, phases, gates, V, G, an
if __name__ == '__main__':
    for ctx in ctxs():
        S, h1, comps, cent, ops, phases, gates, V, G, an = analyse(ctx, PAR.HINTS[0])
        pb = 64
        occ = np.nonzero(np.abs(V).sum(axis=1) > 1e-9)[0]
        print(ctx.case, 'occupied', len(occ))
        # which chain each occupied state belongs to
        for a in occ:
            a = int(a)
            if a & pb: continue
            src = np.nonzero(np.abs(V[a]) > 1e-9)[0]
            srcb = np.nonzero(np.abs(V[a|pb]) > 1e-9)[0]
            ch = sorted(set(ci for ci, c in enumerate(comps) for s in list(src)+list(srcb) if s in c))
            print(format(a, '08b')[::-1], round(2*G[a, a|pb].real, 4), 'occ1' if (a|pb) in occ else '----', 'chains', ch)
        break

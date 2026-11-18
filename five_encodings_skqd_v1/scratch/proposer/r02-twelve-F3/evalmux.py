import sys, cmath, numpy as np
sys.path.insert(0, 'scratch/proposer/r02-twelve-F3')
from rel1 import ctx
import muxfit
src = open('scratch/proposer/r02-twelve-F3/prog_template.py').read()
def load(variant, fixes):
    s = src.replace('__SUMMARY__', 'x').replace('__VARIANT__', repr(variant)).replace('__FIXES__', repr(fixes))
    s = s.replace('__MASKS__', 'list(range(128))').replace('__PATH__', '[]').replace('__ROTSIGN__', '1')
    ns = {}; exec(s, ns); return ns
def lam_of(ns):
    g = ns['frame']()
    _, S, h1 = ns['h1_of'](ctx)
    fb = ctx.new_builder(); fb.alloc(1); ns['emit'](fb, g)
    from qiskit.quantum_info import Operator
    V = Operator(fb.circuit()).data[:, S]; G = V @ h1 @ V.conj().T
    occ = np.abs(V).sum(1) > 1e-9; pb = 2
    lam = {}
    for s in range(256):
        if s & pb: continue
        if occ[s] or occ[s | pb]: lam[s] = G[s, s | pb]
    big = max(lam.values(), key=abs); a = cmath.phase(big)
    lam = {s: v * cmath.exp(-1j * a) for s, v in lam.items()}
    assert max(abs(v.imag) for v in lam.values()) < 1e-10, max(abs(v.imag) for v in lam.values())
    return lam
if __name__ == '__main__':
    variant = eval(sys.argv[1]); fixes = eval(sys.argv[2])
    lam = lam_of(load(variant, fixes))
    print('slots', len(lam))
    sup = muxfit.irl1(lam)
    print('terms', len(sup), sup)
    p, c = muxfit.tour(sup, restarts=100)
    print('tour', c, p)

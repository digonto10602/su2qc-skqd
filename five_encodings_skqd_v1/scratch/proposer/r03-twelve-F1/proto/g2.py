from gen import *
from explore import sparse_fit, tour, target
import sys
NEG=[('x',1),('x',3),('rccx',1,3,D.AN),('x',1),('x',3)]
tail=NEG+[('ch',6,4),('ch',D.AN,0)]
def mux_best(ops,ph,avail=(0,1,2,3,4,5,7),minw=3,maxw=7):
    g=D.frame_gates(ops,ph)
    U=unitary(g); V=U[:,S]; G=V@H@V.conj().T
    if not is_pivot(G): return None
    best=None
    for nb in range(minw,maxw+1):
        for W in itertools.combinations(avail,nb):
            tgt=target(G,V,W)
            if tgt is None: continue
            sup,c=sparse_fit(tgt,nb); tc=tour([m for m in sup if m])
            if best is None or tc<best[0]: best=(tc,W,len(sup))
    return best
if __name__=='__main__':
    base=D.P_ops(('ccx',)*5,(0,)*5)
    sols=solve_frame_all(base,tail)
    print(len(sols))
    for ph,f in sols:
        print(f, mux_best(base,ph,maxw=6),flush=True)

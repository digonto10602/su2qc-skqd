import sys, cmath, numpy as np
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3')
import muxfit
from qiskit.quantum_info import Operator
import fenc.compress.tasks as T
t=T.get("twelve-hop"); cs=t.cases("full")
CTX={c.key:c.context(0.37) for c in cs}
SRC=open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F3/tmpl.py').read()
def load(variant, fixes, masks='list(range(128))', path='[]'):
    s=SRC.replace('__VARIANT__',repr(tuple(variant))).replace('__FIXES__',repr(list(fixes))).replace('__MASKS__',masks).replace('__PATH__',path)
    ns={}; exec(s,ns); return ns
def frame_cx(ns):
    g=ns['frame']()
    c=0
    for it in g:
        if it[0] in ('cx','cz'): c+=1
        elif it[0]=='ccx': c+=6
        elif it[0]=='rccx': c+=3
        elif it[0]=='cp': c+=2
    return c
def lam_of(ns, key='eta=+1'):
    ctx=CTX[key]
    g=ns['frame']()
    _,S,h1=ns['h1_of'](ctx)
    fb=ctx.new_builder(); fb.alloc(1); ns['emit'](fb,g)
    V=Operator(fb.circuit()).data[:,S]; G=V@h1@V.conj().T
    occ=np.abs(V).sum(1)>1e-9; pb=2
    G2=G.copy(); lam={}
    for s in range(256):
        if s&pb: continue
        if occ[s] or occ[s|pb]:
            lam[s]=G[s,s|pb]; G2[s,s|pb]=0; G2[s|pb,s]=0
    if np.abs(G2).max()>1e-9: return None
    big=max(lam.values(),key=abs); a=cmath.phase(big)
    lam={s:v*cmath.exp(-1j*a) for s,v in lam.items()}
    if max(abs(v.imag) for v in lam.values())>1e-9: return None
    return lam
def mux_cost(lam, seeds=4, restarts=4, trestarts=40):
    best=None
    for seed in range(seeds):
        sup=muxfit.irl1(lam,restarts=restarts,seed=seed)
        if sup is None: continue
        p,c=muxfit.tour(sup,restarts=trestarts,seed=seed)
        if best is None or (c,len(sup))<(best[0],best[1]): best=(c,len(sup),sup,p)
    return best
if __name__=='__main__':
    ns=load((0,3,0,3,3,2),[('s',19,0)])
    print('frame cx',frame_cx(ns))
    lam=lam_of(ns); print(mux_cost(lam)[:2])

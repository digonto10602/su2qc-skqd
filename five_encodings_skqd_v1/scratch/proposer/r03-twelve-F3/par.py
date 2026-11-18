import importlib.util, sys, cmath, numpy as np, collections
from qiskit.quantum_info import Operator
import fenc.compress.tasks as T
t=T.get("twelve-hop"); cs=t.cases("full")
ctxs={c.key:c.context(0.37) for c in cs}
spec=importlib.util.spec_from_file_location('par','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F3/002-relphase-fold.py')
P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=ctxs['eta=+1']
def lam_of(g):
    _,S,h1=P.h1_of(ctx)
    fb=ctx.new_builder(); fb.alloc(1); P.emit(fb,g)
    V=Operator(fb.circuit()).data[:,S]; G=V@h1@V.conj().T
    occ=np.abs(V).sum(1)>1e-9; pb=2
    lam={}
    for s in range(256):
        if s&pb: continue
        lam[s]=(G[s,s|pb], occ[s], occ[s|pb])
    return lam
if __name__=='__main__':
    g=P.frame()
    lam=lam_of(g)
    vals=collections.Counter()
    for s,(v,o1,o2) in lam.items():
        key=('both' if o1 and o2 else 'one' if o1 or o2 else 'none', round(abs(v),3))
        vals[key]+=1
    print(vals)
    for s,(v,o1,o2) in sorted(lam.items()):
        if abs(v)>1e-9: print(format(s,'08b')[::-1], np.round(v,3))

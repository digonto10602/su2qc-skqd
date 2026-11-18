import evalc
from evalc import *
SRC2=open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F3/tmpl2.py').read()
def loadk(variant,fixes,kill):
    s=SRC2.replace('__KILL__',repr(kill)).replace('__VARIANT__',repr(tuple(variant))).replace('__FIXES__',repr(list(fixes))).replace('__MASKS__','list(range(128))').replace('__PATH__','[]')
    ns={}; exec(s,ns); return ns
if __name__=='__main__':
    import sys
    K=[('rccx',0,0,7,0,6),('rccx',2,0,3,0,0)]
    for v,f in [((0,3,0,3,3,1),[('s',19,0)]),((0,3,0,3,3,2),[('s',19,0)])]:
        ns=loadk(v,f,K); lam=lam_of(ns)
        if lam is None: print(v,'bad'); continue
        print(v, frame_cx(ns), mux_cost(lam)[:2], flush=True)

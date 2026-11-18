import cmath, numpy as np, time
from chk import load_prog
from sim import load
m=load_prog('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F2/004-merged-tau-strong-in-frame.py')
class C: pass
for key in ['etai','etap1','etam1']:
    st,h,eta=load(key)
    for th in [0.37,-0.91,1.7]:
        c=C(); c.states=st; c.h=h; c.eta=eta; c.theta=th
        phi=cmath.phase(eta)
        ops=[("p",-phi,0),("p",-phi,1)]+m._ops(th)+[("p",phi,0),("p",phi,1)]
        t0=time.time(); ok=m._exact(c,ops); print(key,th,ok,round(time.time()-t0,2))

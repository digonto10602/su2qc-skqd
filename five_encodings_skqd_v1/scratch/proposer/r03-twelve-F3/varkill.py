from evalk import *
from tsp import opt
Ks=[[('rccx',0,1,2,0,7),('rccx',5,0,6,0,0)],[('rccx',0,0,7,0,6),('rccx',2,0,3,0,0)],[('rccx',0,1,2,0,6),('rccx',4,0,7,0,0)],[('rccx',0,1,2,0,7),('rccx',4,0,7,0,0)]]
V=[((0,3,0,3,3,2),[('s',19,0)]),((0,3,0,3,3,1),[('s',19,0)]),((3,3,0,3,3,2),[('t',19,0),('t',19,0),('cs',3,1,5)]),((0,3,3,3,3,2),[('t',0,6),('t',0,6),('cs',11,1,4)])]
for v,f in V:
    for K in Ks:
        ns=loadk(v,f,K); lam=lam_of(ns)
        if lam is None: print(v,K,'bad'); continue
        best=None
        for seed in range(4):
            sup=muxfit.irl1(lam,restarts=4,seed=seed)
            c,p=opt(sup,restarts=30,seed=seed)
            if best is None or (c,len(sup))<best[:2]: best=(c,len(sup))
        print(v, frame_cx(ns), K, best, 'total', 2*frame_cx(ns)+best[0], flush=True)

import sys, itertools; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from dsolve import images, flat
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2=7,8
tau7=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
ST=np.load("strong.npy")
n=9
V=images(tau7+flags,n)
def cellcheck(extra):
    Vs=images(tau7+flags+sfr+extra,n)
    occ=np.nonzero(abs(Vs).sum(1)>1e-9)[0]
    sset=set()
    for k in ST: sset|=set(np.nonzero(abs(Vs[:,k])>1e-9)[0])
    bad=[i for i in occ if (i>>A2)&1 and not (i>>X0)&1 and not (i>>QJ)&1 and i not in sset]
    return len(bad)
cands=[("cx",c,t) for c in range(n) for t in range(n) if c!=t and t not in (M,)]
best=[]
for e in cands:
    b=cellcheck([e])
    if b==0: print("1-gate OK",e)
for e1,e2 in itertools.combinations(cands,2):
    if cellcheck([e1,e2])==0: print("2-gate OK",e1,e2)

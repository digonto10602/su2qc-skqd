import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from dsolve import images
from gen import flat_w
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2,A3=7,8,9
tau7=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
kinds=["ccx","rccx","ccx","rccx"]
def T(k,c1,c2,t): return (k,c1,c2,t)
W=[("cx", A1, X0), ("cx", M, MP), ("x", X1), T(kinds[0],X1, MP, M), ("x", X1),
   ("cx", M, X0), T(kinds[1],QJ, X0, M), ("cx", M, X0),
   ("cx", X1, Y1), ("x", Y1), ("cx",MP,M), T(kinds[2],Y1,M,MP), ("cx",MP,M), ("x", Y1), ("cx", X1, Y1),
   ("x", Y0), T(kinds[3],QJ, Y0, M), ("x", Y0)]
ph={(0, 4): 4, (0, 6): 4, (1, 0): 2, (2, 4): 2, (4, 5): 4, (6, 0): 2, (12, 4): 2}
wf=flat_w(W,ph,[(1,6)])+[("ch",QJ,MP)]
sub=eval(sys.argv[1]) if len(sys.argv)>1 else [("ch",QJ,MP),("ch",QJ,M),("h",X0)]
V=images(tau7+flags+wf+sub,9)
H1=np.load("H1.npy"); ST=np.load("strong.npy")
Hs=np.zeros_like(H1)
for u in ST:
    for v in ST: Hs[u,v]=H1[u,v]
G=V@Hs@V.conj().T
NM=["x0","x1","y0","y1","mp","m","qj","A1","A2"]
lab=lambda i:" ".join(f"{NM[w]}{(i>>w)&1}" for w in range(9))
for a,b in np.argwhere(abs(G)>1e-9):
    if a<b: print("coupling",lab(a),"<->",lab(b),np.round(G[a,b],3))
occ=np.nonzero(abs(V).sum(1)>1e-9)[0]
# states with A2=1 and m0 mp0 x0=0
for i in occ:
    if (i>>A2)&1 and not (i>>M)&1 and not (i>>MP)&1 and not (i>>X0)&1: print("cell",lab(i))

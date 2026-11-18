import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from dsolve import *
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2,A3=7,8,9
tau7=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
sfr = [("ch", QJ, M), ("ch", QJ, MP), ("x", QJ), ("ch", QJ, X0), ("x", QJ), ("x", MP), ("rccx", M, MP, QJ), ("x", MP)]
V=images(tau7+flags+sfr,10)
NM=["x0","x1","y0","y1","mp","m","qj","A1","A2","A3"]
occ=np.nonzero(abs(V).sum(1)>1e-9)[0]
for i in occ:
    if (i>>A2)&1 and not (i>>X0)&1 and not (i>>QJ)&1:
        print(" ".join(f"{NM[w]}{(i>>w)&1}" for w in range(10)))
print("tau000 states with QJ=0:")
for i in occ:
    if (i>>A2)&1 and (i>>A1)&1 and not (i>>QJ)&1:
        print(" ".join(f"{NM[w]}{(i>>w)&1}" for w in range(10)))
print("tau000 states with QJ=1:")
for i in occ:
    if (i>>A2)&1 and (i>>A1)&1 and (i>>QJ)&1:
        print(" ".join(f"{NM[w]}{(i>>w)&1}" for w in range(10)))
print("A1=1,A2=0 (tau001) states with X0=0,QJ=0:")
for i in occ:
    if not (i>>A2)&1 and (i>>A1)&1 and not (i>>QJ)&1 and not (i>>X0)&1:
        print(" ".join(f"{NM[w]}{(i>>w)&1}" for w in range(10)))

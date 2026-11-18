import sys, os, itertools, pickle; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
os.environ["NW"]="9"
import beam2 as b2
from beam2 import *
from phase2 import minK
import f2var
from inframe import solve_inframe
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2=7,8
tauf = [("cx", M, X0), ("cx", M, X1), ("cx", Y0, Y1), ("cx", QJ, Y1), ("cx", MP, Y0), ("cx", QJ, X0),
        ("cx", QJ, Y0), ("cx", X0, X1), ("cx", X0, Y0)]
flagsT=[("tof",X1,0,Y1,0,A2)]
def ws(L):
    w=L[:,:36].reshape(-1,12,3); C=w[:,:,0]; L0=w[:,:,1]; L1=w[:,:,2]
    best=None
    for d in range(6):
        e=1<<d
        s=PC[L0^L1^e].sum(1)+np.minimum(PC[C^Q^L0],PC[C^Q^L1]).sum(1)
        best=s if best is None else np.minimum(best,s)
    return best
b2.align_score=ws
def corek(Lrow):
    w=Lrow[:36].reshape(12,3)
    occ=set(int(x)&~Q for x in Lrow)
    f={s:0 for s in occ}
    for c,a,b in w: f[int(c)&~Q]=1
    return minK(f)
b2.core_k=corek
mvs=[mv for mv in b2.moves(excl_tgt=(6,7,8)) if 7 not in mv[0][1:]]
b2.moves=lambda **k: mvs
sols=b2.run(tauf+flagsT,int(sys.argv[1]),int(sys.argv[2]),40,"S")
good=[s for s in sols if s[2][0]<=3]
good.sort(key=lambda s:s[1])
pickle.dump(good,open("wsols_noA1.pkl","wb"))
print(len(good),"core<=3 solutions; costs",sorted(set(s[1] for s in good)))

import sys, os; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import beam2 as b2
from beam2 import *
from phase2 import minK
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
x0,x1,y0,y1,p,m,q=range(7)
tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
sols=b2.run(tau,int(sys.argv[1]),int(sys.argv[2]),40,"W")
# phase 2: post gates not touching q (6) ; may touch m (slot relabel post-CH)
starts=[]
for s in sols:
    L=S[idx].copy()
    for g in tau+s[3]: L=apply_gate(L,g)
    k,K=corek(L); starts.append((2*s[1]+2**k,s[1],L,s[3],[],(k,K)))
starts.sort(key=lambda x:x[0]); print("p1",[(x[0],x[1],x[5]) for x in starts[:3]])
mv=moves(excl_ctrl=(6,),excl_tgt=(6,))
beam=starts[:int(sys.argv[3])]; best=beam[0]; seen=set()
for dep in range(int(sys.argv[4])):
    cand=[]
    for tot,c,L,seq,post,info in beam:
        for g,gc in mv:
            NL=apply_gate(L[None],g)[0]; key=NL.tobytes()
            if key in seen: continue
            seen.add(key); k,K=corek(NL)
            cand.append((2*(c+gc)+2**k,c+gc,NL,seq,post+[g],(k,K)))
    cand.sort(key=lambda x:x[0]); beam=cand[:int(sys.argv[3])]
    if beam[0][0]<best[0]: best=beam[0]
    print("p2",dep+1,best[0],best[1],best[5],best[3],best[4],flush=True)

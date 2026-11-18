import sys, pickle; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import beam2
from beam2 import *
from phase2 import minK
def core_cost(Lrow):
    w=Lrow[:36].reshape(12,3); st=Lrow[36:42]
    occ=set(int(x)&~Q for x in Lrow)
    c1,c2=int(st[0])&~Q,int(st[1])&~Q; d2=(c1^c2).bit_length()-1
    f1={s:0 for s in occ}
    for c,a,b in w: f1[int(c)&~Q]=1
    f1[c1]=2; f1[c2]=2
    k1,K1=minK(f1)
    f2={s:0 for s in occ}; f2[c1]=1; f2[c2]=1
    k2,K2=minK(f2,excl=(d2,))
    if max(k1,k2)>=99: return 999,None
    return 2**k1+2**k2+2,(k1,K1,k2,K2,d2)
if __name__=="__main__":
    x0,x1,y0,y1,p,m,q=range(7)
    tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
    sols=run(tau,int(sys.argv[1]),int(sys.argv[2]),40,"A")
    starts=[]
    for s in sols:
        L=S[idx].copy()
        for g in tau+s[3]: L=apply_gate(L,g)
        cc,info=core_cost(L)
        starts.append((2*(s[1]+8)+cc,s[1],L,s[3],[],info))
    starts.sort(key=lambda x:x[0])
    print("phase1 best totals",[(x[0],x[1],x[5]) for x in starts[:3]],flush=True)
    mv=moves(excl_ctrl=(6,),excl_tgt=(6,))
    W_=int(sys.argv[3]); beam=starts[:W_]
    best=beam[0]; seen=set()
    for dep in range(int(sys.argv[4])):
        cand=[]
        for tot,c,L,seq,post,info in beam:
            for g,gc in mv:
                NL=apply_gate(L[None],g)[0]
                key=NL.tobytes()
                if key in seen: continue
                seen.add(key)
                cc,inf=core_cost(NL)
                cand.append((2*(c+gc+8)+cc,c+gc,NL,seq,post+[g],inf))
        cand.sort(key=lambda x:x[0]); beam=cand[:W_]
        if beam[0][0]<best[0]: best=beam[0]
        print("phase3 depth",dep+1,"best",best[0],best[1],best[5],best[3],best[4],flush=True)
    pickle.dump(best,open(D+"best3.pkl","wb"))

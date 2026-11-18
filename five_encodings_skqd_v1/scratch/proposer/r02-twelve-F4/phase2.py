import sys; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
from beam2 import *
def minK(full, excl=()):
    sl=np.array(list(full.keys())); vl=np.array(list(full.values()))
    for K in SUBS:
        if any((K>>e)&1 for e in excl): continue
        keys=(sl&K).tolist(); seen={}; ok=True
        for kk,v in zip(keys,vl.tolist()):
            if seen.setdefault(kk,v)!=v: ok=False;break
        if ok: return int(PC[K]),K
    return 99,None
def core_cost(Lrow):
    w=Lrow[:36].reshape(12,3); st=Lrow[36:42]
    occ=set(int(x)&~Q for x in Lrow)
    c1,c2=int(st[0]),int(st[1]); d2=(c1^c2).bit_length()-1
    wv={s:0 for s in occ}
    for c,a,b in w: wv[int(c)]=1
    kw,Kw=minK(wv)
    sv={s:0 for s in occ}; sv[c1]=1; sv[c2]=1
    ks,Ks=minK(sv,excl=(d2,))
    if kw>=99 or ks>=99: return 999,(kw,Kw,ks,Ks,d2)
    return 2**kw+2**(ks+1),(kw,Kw,ks,Ks,d2)
if __name__=="__main__":
    import pickle
    x0,x1,y0,y1,p,m,q=range(7)
    tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
    sols=run(tau,int(sys.argv[1]),int(sys.argv[2]),40,"A")
    starts=[]; seenk=set()
    for s in sols:
        L=S[idx].copy()
        for g in tau+s[3]: L=apply_gate(L,g)
        cc,info=core_cost(L)
        starts.append((2*s[1]+cc,s[1],L,s[3],info))
    starts.sort(key=lambda x:x[0])
    print("phase1 best totals",[(x[0],x[1],x[4]) for x in starts[:5]])
    mv=moves(excl_ctrl=(5,6),excl_tgt=(5,6))
    beam=starts[:int(sys.argv[4])]
    best=beam[0]
    seen=set()
    for dep in range(int(sys.argv[5])):
        cand=[]
        for tot,c,L,seq,info in beam:
            for g,gc in mv:
                NL=apply_gate(L[None],g)[0]
                key=NL.tobytes()
                if key in seen: continue
                seen.add(key)
                cc,inf=core_cost(NL)
                cand.append((2*(c+gc)+cc,c+gc,NL,seq+[g],inf))
        cand.sort(key=lambda x:x[0]); beam=cand[:int(sys.argv[4])]
        if beam[0][0]<best[0]: best=beam[0]
        print("phase2 depth",dep+1,"best",best[0],best[1],best[4],best[3],flush=True)

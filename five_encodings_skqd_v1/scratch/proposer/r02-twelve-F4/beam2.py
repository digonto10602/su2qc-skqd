import numpy as np, itertools, sys, time
D="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/"
S=np.load(D+"S.npy").astype(np.int64); W=np.load(D+"weak.npy"); ST=np.load(D+"strong.npy")
PC=np.array([bin(i).count("1") for i in range(1024)])
import os
Q=64; MB=5; NW=int(os.environ.get("NW","8"))
chain=set(W.reshape(-1))|set(ST)
others=np.array([i for i in range(80) if i not in chain])
idx=np.concatenate([W.reshape(-1),ST,others])   # 36 + 6 + 38
def apply_gate(L,g):
    if g[0]=="cx":
        c,t=g[1],g[2]; return L ^ (((L>>c)&1)<<t)
    c1,v1,c2,v2,t=g[1:]
    f=(((L>>c1)&1)==v1)&(((L>>c2)&1)==v2)
    return L ^ (f.astype(np.int64)<<t)
def moves(excl_ctrl=(),excl_tgt=(6,)):
    mv=[]
    for c in range(NW):
        for t in range(NW):
            if c!=t and t not in excl_tgt and c not in excl_ctrl and t not in excl_ctrl: mv.append((("cx",c,t),1))
    for c1,c2 in itertools.combinations(range(NW),2):
        if c1 in excl_ctrl or c2 in excl_ctrl: continue
        for v1 in (0,1):
            for v2 in (0,1):
                for t in range(NW):
                    if t in (c1,c2) or t in excl_tgt or t in excl_ctrl: continue
                    mv.append((("tof",c1,v1,c2,v2,t),3))
    return mv
PERMS=list(itertools.permutations(range(3)))
def align_score(L):
    w=L[:,:36].reshape(-1,12,3); C=w[:,:,0]; L0=w[:,:,1]; L1=w[:,:,2]
    e=1<<MB
    sw=PC[L0^L1^e].sum(1)+np.minimum(PC[C^Q^L0],PC[C^Q^L1]).sum(1)
    st=L[:,36:42]; c1=st[:,0]; c2=st[:,1]; M=st[:,2:]
    Dv=M[:,1:]^M[:,:1]; sb=None
    for d2 in range(NW):
        if d2 in (MB,6): continue
        req=[e,1<<d2,e|(1<<d2)]; sp=None
        for pm in PERMS:
            s=sum(PC[Dv[:,i]^req[pm[i]]] for i in range(3))
            sp=s if sp is None else np.minimum(sp,s)
        s=sp+PC[c1^c2^(1<<d2)]+np.min(PC[(c1^Q)[:,None]^M],axis=1)
        sb=s if sb is None else np.minimum(sb,s)
    return sw+sb
SUBS=sorted([s for s in range(1<<NW) if not (s>>6)&1], key=lambda s:PC[s])
def core_k(Lrow):
    """min number of control bits for the mux, with strong wrap; returns (k, K, d2) or (99,..)"""
    w=Lrow[:36].reshape(12,3); st=Lrow[36:42]
    val={}
    occ=set(int(x)&~Q for x in Lrow)
    for c,a,b in w:
        val[int(c)]=1
    c1,c2=int(st[0]),int(st[1]); d2=(c1^c2).bit_length()-1
    val[c1]=2; val[c2]=3     # after wrap: one gets 2theta, other 0 (distinct from isolated 0? partner of strong must be exclusively strong)
    full={s:val.get(s,0) for s in occ}
    # wrap symmetry
    for s,v in full.items():
        if v in (2,3): continue
        pr=s^(1<<d2)
        if pr in full and full[pr]!=v: return (99,None,d2)
    best=(99,None,d2)
    sl=np.array(list(full.keys())); vl=np.array([full[s] for s in sl])
    # strong: treat values 2,3 must be distinguished from each other and others; value 3 is "0 angle" but its slot must not be mixed: fine to equal 0? set 3->0
    vl=np.where(vl==3,0,vl)
    for K in SUBS:
        if PC[K]>=best[0]: break
        keys=sl&K
        ok=True; seen={}
        for kk,v in zip(keys.tolist(),vl.tolist()):
            if seen.setdefault(kk,v)!=v: ok=False;break
        if ok: best=(int(PC[K]),K,d2); break
    return best
def run(start, width, depth, maxcost, tag):
    L=S[idx].copy()
    for g in start: L=apply_gate(L,g)
    beam=[(int(align_score(L[None])[0]),0,L,[])]
    mv=moves(); seen=set(); sols=[]
    for dep in range(depth):
        Ls=np.array([b[2] for b in beam]); costs=np.array([b[1] for b in beam])
        cand=[]
        for g,c in mv:
            NL=apply_gate(Ls,g); sc=align_score(NL)
            for i in np.nonzero(costs+c<=maxcost)[0]:
                cand.append((int(sc[i]),int(costs[i]+c),i,g,NL[i]))
        cand.sort(key=lambda x:(x[0]+0.3*x[1]))
        nb=[]
        for s,c,i,g,NLi in cand:
            key=NLi.tobytes()
            if key in seen: continue
            seen.add(key)
            seq=beam[i][3]+[g]
            if s==0:
                k=core_k(NLi); sols.append((2*c+2**k[0] if k[0]<99 else 999,c,k,seq))
            nb.append((s,c,NLi,seq))
            if len(nb)>=width: break
        beam=nb
        sols.sort(key=lambda x:x[0])
        print(tag,"depth",dep+1,"beam best",beam[0][0],beam[0][1],"nsol",len(sols),"best",sols[:2],flush=True)
    return sols
if __name__=="__main__":
    x0,x1,y0,y1,p,m,q=range(7)
    tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
    sols=run(tau,int(sys.argv[1]),int(sys.argv[2]),40,"A")

import numpy as np, itertools, sys
D="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4/"
S=np.load(D+"S.npy").astype(np.int64); W=np.load(D+"weak.npy"); ST=np.load(D+"strong.npy")
PC=np.array([bin(i).count("1") for i in range(128)])
Q=64
idx=np.concatenate([W.reshape(-1),ST])  # 36 + 6
def apply_gate(L,g):
    k=g[0]
    if k=="cx":
        c,t=g[1],g[2]; return L ^ (((L>>c)&1)<<t)
    if k=="tof":
        c1,v1,c2,v2,t=g[1:]
        f=(((L>>c1)&1)==v1)&(((L>>c2)&1)==v2)
        return L ^ (f.astype(np.int64)<<t)
    raise ValueError
def moves(qfixed=6):
    mv=[]
    for c in range(7):
        for t in range(7):
            if c!=t and t!=qfixed: mv.append((("cx",c,t),1))
    for c1,c2 in itertools.combinations(range(7),2):
        for v1 in (0,1):
            for v2 in (0,1):
                for t in range(7):
                    if t in (c1,c2,qfixed): continue
                    mv.append((("tof",c1,v1,c2,v2,t),3))
    return mv
PERMS=list(itertools.permutations(range(3)))
def score(L, dfix=None):
    # L: B x 42
    w=L[:,:36].reshape(-1,12,3); C=w[:,:,0]; L0=w[:,:,1]; L1=w[:,:,2]
    best=None
    ds=range(6) if dfix is None else [dfix]
    st=L[:,36:]; c1=st[:,0]; c2=st[:,1]; M=st[:,2:]
    for d in ds:
        e=1<<d
        sw=PC[L0^L1^e].sum(1)+np.minimum(PC[C^Q^L0],PC[C^Q^L1]).sum(1)
        # strong
        Dv=M[:,1:]^M[:,:1]
        sb=None
        for d2 in range(6):
            if d2==d: continue
            req=[e,1<<d2,e|(1<<d2)]
            sp=None
            for pm in PERMS:
                s=sum(PC[Dv[:,i]^req[pm[i]]] for i in range(3))
                sp=s if sp is None else np.minimum(sp,s)
            cc=PC[c1^c2^(1<<d2)]
            cm=np.min(PC[(c1^Q)[:,None]^M],axis=1)
            s=sp+cc+cm
            sb=s if sb is None else np.minimum(sb,s)
        tot=sw+sb
        best=tot if best is None else np.minimum(best,tot)
    return best
def run_beam(start_gates, width=3000, depth=8, dfix=None, maxcost=40):
    L=S[idx].copy()
    for g in start_gates: L=apply_gate(L,g)
    beam=[(int(score(L[None],dfix)[0]),0,L,[])]
    mv=moves()
    seen=set()
    bestsol=[]
    for dep in range(depth):
        Ls=np.array([b[2] for b in beam]); costs=np.array([b[1] for b in beam])
        cand=[]
        for g,c in mv:
            NL=apply_gate(Ls,g)
            sc=score(NL,dfix)
            for i in range(len(beam)):
                cand.append((int(sc[i]),int(costs[i]+c),i,g,NL[i]))
        cand.sort(key=lambda x:(x[0]+0.3*x[1]))
        nb=[]
        for s,c,i,g,NLi in cand:
            if c>maxcost: continue
            key=NLi.tobytes()
            if key in seen: continue
            seen.add(key)
            nb.append((s,c,NLi,beam[i][3]+[g]))
            if s==0: bestsol.append((c,beam[i][3]+[g]))
            if len(nb)>=width: break
        beam=nb
        print("depth",dep+1,"best",beam[0][0],beam[0][1],beam[0][3],flush=True)
        if bestsol:
            bestsol.sort(key=lambda x: x[0]); print("SOL",bestsol[:5]); break
    return bestsol
if __name__=="__main__":
    x0,x1,y0,y1,p,m,q=range(7)
    tau=[("cx",x1,x0),("cx",y1,y0),("cx",q,x0),("cx",q,y0),("cx",m,x1),("cx",p,y1),("cx",x1,y1)]
    run_beam(tau,width=int(sys.argv[1]),depth=int(sys.argv[2]))

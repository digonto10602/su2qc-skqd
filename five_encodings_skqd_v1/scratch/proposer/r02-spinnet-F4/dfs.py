import numpy as np, pickle, itertools, sys, time
exec(open('bfs.py').read().split("wires=list(range(n))")[0])
from ev import walsh_fit, _gray_cost, _tour
a=xo[0]; b=yo[0]
pre=[ctrl(X,a,L), ctrl(X,a,b)]
Po=Po0.copy()
for U in pre: Po=U@Po
W4=[L,b,vx,vy]
g1=[]
for c in W4+[a]:
    for t in W4:
        if c==t: continue
        g1.append((('cx',c,t),ctrl(X,c,t)))
        g1.append((('ch',c,t),ctrl(H,c,t)))
        g1.append((('chn',c,t),ctrl(H,c,t,0)))
        if c<t or c==a: g1.append((('cz',c,t),ctrl(Z,c,t)))
gm=[]
for t in W4:
    for c1,c2 in itertools.combinations([w for w in W4+[a] if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                for o in (0,1):
                    gm.append((('marg',c1,c2,t,p1,p2,o),marg(c1,c2,t,p1,p2,o)))
print(len(g1),len(gm))
def align_full(Po):
    """return list of (P, walk, nterms)"""
    PoH=Po@h; occ=np.abs(Po)>1e-9; rowocc=occ.any(1)
    out=[]
    for P in [L]:
        perm=np.arange(N)^(1<<P)
        A=PoH[perm]
        if np.any(np.abs(A[~rowocc])>1e-9): continue
        g=np.zeros(N,complex); rr=np.nonzero(rowocc)[0]
        k0=np.argmax(occ[rr],axis=1)
        g[rr]=A[rr,k0]/Po[rr,k0]
        if np.max(np.abs(A[rr]-g[rr,None]*Po[rr]))>1e-9: continue
        bitP=(np.arange(N)>>P)&1
        w=np.where(bitP==0,g,np.conj(g))
        both=rowocc&rowocc[perm]
        if np.any(np.abs(w[both]-w[perm][both])>1e-9): continue
        vals=w[rowocc]; nz=vals[np.abs(vals)>1e-9]
        if len(nz)==0: continue
        ph=nz[0]/abs(nz[0])
        if np.max(np.abs((nz/ph).imag))>1e-9: continue
        rest=[q for q in range(n) if q!=P]
        pts={}
        for rix in np.nonzero(rowocc)[0]:
            z=tuple((rix>>q)&1 for q in rest); pts[z]=float((w[rix]/ph).real)
        terms=walsh_fit(pts,rest)
        c=_gray_cost([S for S,_ in terms])[0] if len(terms)<=7 else _tour([S for S,_ in terms])[0]
        out.append((P,c,len(terms)))
    return out
t0=time.time(); res=[]
maxk=int(sys.argv[3]) if len(sys.argv)>3 else 2
cnt=0
for k in range(0,maxk+1):
    for seq in itertools.product(range(len(g1)),repeat=k):
        for pos in range(k+1):
            for mi,(mn,MU) in enumerate(gm):
                Q=Po
                for i,s in enumerate(seq):
                    if i==pos: Q=MU@Q
                    Q=g1[s][1]@Q
                if pos==k: Q=MU@Q
                cnt+=1
                for P,c,nt in align_full(Q):
                    tot=2*(2+3+k)+c
                    names=[g1[s][0] for s in seq]; names.insert(pos,mn)
                    res.append((tot,c,nt,names))
    print('k',k,'cnt',cnt,'found',len(res),time.time()-t0,flush=True)
res.sort(key=lambda r:(r[0],r[2]))
for r_ in res[:40]: print(r_)
pickle.dump(res,open(f'dfs_{key}_{maxk}.pkl','wb'))

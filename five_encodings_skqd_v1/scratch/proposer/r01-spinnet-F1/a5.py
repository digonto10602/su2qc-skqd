from common import *
from collections import Counter, defaultdict
import itertools
bit=lambda s,w:(s>>w)&1
def anf(table, nv):
    # table: dict from tuple bits -> value in {0,1}; returns monomials (as tuples of var idx) with coefficient 1, dont-care -> 0 assumed? use least-squares? we do exact fit with unknowns as 0
    f=[table.get(tuple((x>>i)&1 for i in range(nv)),None) for x in range(2**nv)]
    return f
for ctx in ctxs():
    r=ctx.roles; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; n=ctx.n_data
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    btw=[w for g in r['between'] for w in g]
    ctl=[w for w in range(n) if w not in (L,vx,vy)]
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); N=len(st)
    ph = 1j if r['direction']=='x' else 1
    rows=[]
    for i in range(N):
        for j in range(N):
            if abs(h[i,j])>1e-12 and bit(st[i],L)==1:
                s,t=st[i],st[j]
                v=h[i,j]/ph
                assert abs(v.imag)<1e-12
                rows.append((s,t,v.real))
    # sign as function of: control bits + bx,by at L0 side (t) + bx,by at L1 side (s)
    vars_=[('c',w) for w in ctl]+[('t',vx),('t',vy),('s',vx),('s',vy)]
    tab={}
    for s,t,v in rows:
        key=tuple(bit(t,w) if k in('c','t') else bit(s,w) for k,w in vars_)
        sg=0 if v>0 else 1
        if key in tab: assert tab[key]==sg
        tab[key]=sg
    # find minimal-degree affine/quadratic fit: brute force over monomials of degree<=2
    nv=len(vars_)
    monos=[()]+[(a,) for a in range(nv)]+list(itertools.combinations(range(nv),2))
    keys=list(tab)
    A=np.array([[int(all(k[a] for a in m)) for m in monos] for k in keys],dtype=np.uint8)
    b=np.array([tab[k] for k in keys],dtype=np.uint8)
    # GF2 solve, prefer few monomials: gaussian elimination
    M=np.concatenate([A,b[:,None]],1).copy(); rws,cols=M.shape; piv=[]; rI=0
    for c in range(cols-1):
        p=[i for i in range(rI,rws) if M[i,c]]
        if not p: continue
        M[[rI,p[0]]]=M[[p[0],rI]]
        for i in range(rws):
            if i!=rI and M[i,c]: M[i]^=M[rI]
        piv.append(c); rI+=1
    ok=not any(M[i,-1] for i in range(rI,rws))
    sol={monos[c]:int(M[i,-1]) for i,c in enumerate(piv)}
    name=lambda a: f"{vars_[a][0]}{vars_[a][1]}"
    print(ctx.case,'dir',r['direction'],'ctl',ctl,'btw',btw,'xo',xo,'yo',yo,'quadfit',ok, ' sign ANF:', ' + '.join('*'.join(name(a) for a in m) or '1' for m,v in sol.items() if v))

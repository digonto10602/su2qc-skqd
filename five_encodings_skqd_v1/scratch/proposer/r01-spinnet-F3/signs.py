import numpy as np, sys, itertools
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
np.set_printoptions(linewidth=200, precision=4, suppress=True)
for c in t.cases("full"):
    ctx=c.context(0.37)
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data; r=ctx.roles
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    tg=[L,vx,vy]; ctl=[w for w in range(n) if w not in tg]
    idx={s:i for i,s in enumerate(st)}
    groups={}
    for s in st:
        cc=tuple((s>>w)&1 for w in ctl); groups.setdefault(cc,[]).append(s)
    loc=lambda s: ((s>>L)&1)|(((s>>vx)&1)<<1)|(((s>>vy)&1)<<2)
    canon={}; rows=[]
    for cc,ss in sorted(groups.items()):
        cd=dict(zip(ctl,cc)); kx=tuple(cd[w] for w in xo); ky=tuple(cd[w] for w in yo)
        M=np.zeros((8,8),complex)
        for s in ss:
            for s2 in ss: M[loc(s),loc(s2)]=h[idx[s],idx[s2]]
        key=(sum(kx),sum(ky))
        if key not in canon: canon[key]=M
        M0=canon[key]
        nz=np.argwhere(np.abs(M0)>1e-12); a,b=nz[0]; s=M[a,b]/M0[a,b]
        ok=np.allclose(M,s*M0)
        rows.append((cc,s,ok))
    # fit sign: s = (-1)^(lin(cc)) * class-const ; find linear function over GF2 including class-dependent const
    allok=all(o for _,_,o in rows)
    # try: s_c = (-1)^{w.cc + const(class)}; solve: brute force w
    best=None
    nc=len(ctl)
    for wmask in range(2**nc):
        consts={}; good=True
        for cc,s,ok in rows:
            par=sum(cc[i] for i in range(nc) if (wmask>>i)&1)%2
            cd=dict(zip(ctl,cc)); key=(tuple(cd[w] for w in xo).count(1),tuple(cd[w] for w in yo).count(1))
            v=s*(-1)**par
            if key in consts:
                if abs(consts[key]-v)>1e-9: good=False;break
            else: consts[key]=v
        if good:
            wbits=[ctl[i] for i in range(nc) if (wmask>>i)&1]
            if best is None or len(wbits)<len(best[0]): best=(wbits,consts)
    print(ctx.case,"xo",xo,"yo",yo,"between",r['between'],"prop-all",allok,"linear sign bits",best[0] if best else None)
    if best: print("    consts",{k:np.round(v,3) for k,v in best[1].items()})
    if not allok:
        for cc,s,ok in rows:
            if not ok: print("   nonprop",dict(zip(ctl,cc)))

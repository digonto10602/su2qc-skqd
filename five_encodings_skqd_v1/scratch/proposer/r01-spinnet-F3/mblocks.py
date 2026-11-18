import numpy as np, sys, itertools
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
np.set_printoptions(linewidth=200, precision=4, suppress=True)
for c in t.cases("full"):
    ctx=c.context(0.37)
    if ctx.case not in sys.argv[1:]: continue
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data; r=ctx.roles
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    tg=[L,vx,vy]; ctl=[w for w in range(n) if w not in tg]
    idx={s:i for i,s in enumerate(st)}
    groups={}
    for s in st:
        cc=tuple((s>>w)&1 for w in ctl); groups.setdefault(cc,[]).append(s)
    loc=lambda s: ((s>>L)&1)|(((s>>vx)&1)<<1)|(((s>>vy)&1)<<2)
    print("CASE",ctx.case,r)
    seen=set()
    for cc,ss in sorted(groups.items()):
        cd=dict(zip(ctl,cc)); key=(sum(cd[w] for w in xo),sum(cd[w] for w in yo))
        if key in seen: continue
        seen.add(key)
        M=np.zeros((4,4),complex); codes0=[];codes1=[]
        for s in ss:
            l=loc(s)
            (codes1 if l&1 else codes0).append(l>>1)
            for s2 in ss:
                l2=loc(s2)
                if l&1 and not l2&1: M[l>>1,l2>>1]=h[idx[s],idx[s2]]
        print(" class",key,"ctl",cd,"L0 codes (vx+2vy)",sorted(codes0),"L1 codes",sorted(codes1))
        print("   M[L1 row, L0 col] rows/cols index vx+2vy:\n",np.real_if_close(M))

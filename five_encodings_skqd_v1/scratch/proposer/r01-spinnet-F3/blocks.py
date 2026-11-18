import numpy as np, sys
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
np.set_printoptions(linewidth=200, precision=4, suppress=True)
for c in t.cases("full"):
    ctx=c.context(0.37)
    if ctx.case not in sys.argv[1:]: continue
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data; r=ctx.roles
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    tg=[L,vx,vy]; ctl=[w for w in range(n) if w not in tg]
    print("CASE",ctx.case,"roles",r,"ctl",ctl)
    idx={s:i for i,s in enumerate(st)}
    groups={}
    for s in st:
        cc=tuple((s>>w)&1 for w in ctl)
        groups.setdefault(cc,[]).append(s)
    for cc,ss in sorted(groups.items()):
        loc=lambda s: ((s>>L)&1)|(((s>>vx)&1)<<1)|(((s>>vy)&1)<<2)
        M=np.zeros((8,8),complex); pres=sorted(loc(s) for s in ss)
        for s in ss:
            for s2 in ss:
                M[loc(s),loc(s2)]=h[idx[s],idx[s2]]
        # also check no coupling across groups
        print("ctl",dict(zip(ctl,cc)),"codes(L,vx,vy bits as int L+2vx+4vy)",pres)
        nz=[(a,b,np.round(M[a,b],4)) for a in range(8) for b in range(8) if abs(M[a,b])>1e-12 and a<b]
        print("   ",nz)

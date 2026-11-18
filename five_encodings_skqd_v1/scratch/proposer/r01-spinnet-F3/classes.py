import numpy as np, sys, itertools
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
np.set_printoptions(linewidth=200, precision=4, suppress=True)
CANON={}
for c in t.cases("full"):
    ctx=c.context(0.37)
    h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]; n=ctx.n_data; r=ctx.roles
    L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    btw=sorted(set(w for g in r['between'] for w in g)-set(xo)-set(yo)-{L})
    tg=[L,vx,vy]; ctl=[w for w in range(n) if w not in tg]
    idx={s:i for i,s in enumerate(st)}
    groups={}
    for s in st:
        cc=tuple((s>>w)&1 for w in ctl); groups.setdefault(cc,[]).append(s)
    loc=lambda s: ((s>>L)&1)|(((s>>vx)&1)<<1)|(((s>>vy)&1)<<2)
    # check no cross-group coupling
    for i,s in enumerate(st):
        for j,s2 in enumerate(st):
            if abs(h[i,j])>1e-12:
                assert all(((s>>w)&1)==((s2>>w)&1) for w in ctl)
    print("CASE",ctx.case,"dir",r['direction'],"xo",xo,"yo",yo,"btw",btw,"between",r['between'])
    cls={}
    for cc,ss in sorted(groups.items()):
        cd=dict(zip(ctl,cc)); kx=sum(cd[w] for w in xo); ky=sum(cd[w] for w in yo)
        M=np.zeros((8,8),complex)
        for s in ss:
            for s2 in ss: M[loc(s),loc(s2)]=h[idx[s],idx[s2]]
        codes=frozenset(loc(s) for s in ss)
        key=(r["direction"],len(xo),len(yo),kx,ky)
        if key not in CANON: CANON[key]=(M,codes,ctx.case,r['direction'])
        M0,codes0,_,d0=CANON[key]
        # find scalar s with M = s*M0
        nz=np.argwhere(np.abs(M0)>1e-12)
        if len(nz)==0: s=1
        else:
            a,b=nz[0]; s=M[a,b]/M0[a,b]
        ok=np.allclose(M,s*M0)
        cls.setdefault((kx,ky),[]).append((cd,np.round(s,3),ok,codes==codes0, sorted(codes)))
    for k,v in sorted(cls.items()):
        print("  class",k)
        for cd,s,ok,cs,codes in v: print("     ",cd,"s=",s,"prop",ok,"samecodes",cs,codes)

import sys; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *
for ctx in ctxs():
    n=ctx.n_data; st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); r=ctx.roles; L=r['link']
    out=[]
    for side in ('x','y'):
        v=r[side]['vertex']; oth=[w for w in r[side]['links'] if w!=L]
        if len(oth)<2: out.append(f"{side}:V2"); continue
        a,b=oth
        # L=1, a=b=1 states with coupling
        vs=set(); amps={}
        for i,s in enumerate(st):
            if (s>>L)&1 and (s>>a)&1 and (s>>b)&1:
                for j in range(len(st)):
                    if abs(h[i,j])>1e-12:
                        vs.add((s>>v)&1)
        out.append(f"{side}:V3 links{r[side]['links']} L={L} sqrt3={len(vs)>1}")
    print(ctx.case,r['direction'],out)

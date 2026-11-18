from common import *
bit=lambda s,w:(s>>w)&1
for ctx in ctxs():
    r=ctx.roles; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; n=ctx.n_data
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    ctl=[w for w in range(n) if w not in (L,vx,vy)]
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); idx={s:i for i,s in enumerate(st)}
    res={}
    for s in st:
        qx=sum(bit(s,w) for w in xo)&1; qy=sum(bit(s,w) for w in yo)&1
        if qx!=qy: continue
        # singlet side L = qx ; single side L = 1-qx with b=00
        if bit(s,L)!=1-qx or bit(s,vx) or bit(s,vy): continue
        base=s & ~(1<<L) if qx==0 else s|(1<<L)
        base=base if qx==0 else base
        t10=(base|(1<<vx)); t01=(base|(1<<vy))
        if qx==0: t10&=~(1<<L); t01&=~(1<<L)
        else: t10|=(1<<L); t01|=(1<<L)
        a=h[idx[s],idx[t10]]; b2=h[idx[s],idx[t01]]
        c=tuple(bit(s,w) for w in ctl)
        res[c]=int(np.real(b2/a)<0)
    vals=set(res.values())
    print(ctx.case, 'ctl',ctl, 'sym sign set',vals, '' if len(vals)==1 else res)

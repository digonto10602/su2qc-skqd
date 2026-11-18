from common import *
from collections import Counter, defaultdict
bit=lambda s,w:(s>>w)&1
for ctx in ctxs():
    r=ctx.roles; L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']; n=ctx.n_data
    xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
    btw=r['between']
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); N=len(st)
    bad=0
    for s in st:
        for v,oth in ((vx,xo),(vy,yo)):
            k=bit(s,L)+sum(bit(s,w) for w in oth); p=k&1
            if p==1 and k<3 and bit(s,v): bad+=1
    # pair elements by type
    stats=Counter()
    for i in range(N):
        for j in range(N):
            if abs(h[i,j])>1e-12 and bit(st[i],L)==1:
                s,t=st[i],st[j]   # s: L=1, t: L=0
                qx=sum(bit(s,w) for w in xo)&1; qy=sum(bit(s,w) for w in yo)&1
                kx=1+sum(bit(s,w) for w in xo); ky=1+sum(bit(s,w) for w in yo)
                stats[(qx,qy,kx,ky,bit(s,vx),bit(s,vy),bit(t,vx),bit(t,vy),round(abs(h[i,j]),4))]+=1
    print(ctx.case,'xo',xo,'yo',yo,'btw',btw,'model violations',bad)
    for k,v in sorted(stats.items()): print('   qx qy kx ky | L1:bx by | L0: bx by |val|', k, v)


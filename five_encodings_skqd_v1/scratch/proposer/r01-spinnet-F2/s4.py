import sys,time
sys.path.insert(0,'.')
from common import *
import draft as P
key=sys.argv[1]
c=[c for c in TASK.cases('full') if c.key==key][0]
ctx=c.context(0.37)
n=ctx.n_data; L=ctx.roles['link']; h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
pre,nanc,qx,qy,flags=P.prefix(ctx,True); N=n+nanc
Lr,vx,vy,ox,oy=P.roles(ctx)
Vp=P.simulate(st,N,pre); idx=np.arange(2**N)
cv=P.core_variants(ctx,qy)
base=[cv[i] for i in (15,155,255,395)]
ctrl=[L,qx,qy,vx,vy]+flags+[w for w in ox+oy]
E=[]
for t in (L,vx,vy):
    for a in set(ctrl):
        if a!=t: E.append([('cx',a,t)])
for t in (vx,vy):
    for a in [vx,vy,L]+flags:
        if a!=t: E.append([('ch',a,t)])
for f in flags:
    for t in (L,vx,vy): E.append([('cz',f,t)])
t0=time.time(); res=[]
for core in base:
    # split core into G part and rest at the margolus start
    for e in E:
        for pos in range(len(core)+1):
            if pos not in (0,2,3,len(core)) : continue
            cc=core[:pos]+e+core[pos:]
            V=P._continue(Vp.copy(),idx,cc)
            r=P.pivot_D(V,h,L)
            if r is None: continue
            typ,D=r; others=[w for w in range(N) if w!=L]
            Dr={sum(((k>>w)&1)<<i for i,w in enumerate(others)):v for k,v in D.items()}
            (wc,nt),sup,order=P.sparse_walsh(Dr,N-1)
            res.append((2*P.cx_cost(pre+cc)+wc,nt,cc))
res.sort(key=lambda x:x[:2])
for x in res[:5]: print(x[:2],x[2])
print(len(res),'%.1fs'%(time.time()-t0))

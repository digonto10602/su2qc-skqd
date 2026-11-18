from tool import *
from gen import *
import sys,time
ctx=ctx_of(sys.argv[1]); n=ctx.n_data
NEX=int(sys.argv[2]) if len(sys.argv)>2 else 1
pre,nanc,qx,qy,flags=prefix(ctx); N=n+nanc
L,vx,vy,ox,oy,btw=roles(ctx)
h=np.asarray(ctx.h); st=[int(s) for s in ctx.states]
ctrl=[L,qx,qy,vx,vy]+flags
E=[]
for t in (L,vx,vy):
    for a in ctrl:
        if a!=t: E.append(('cx',a,t))
for t in (vx,vy):
    for a in [vx,vy,L]+flags:
        if a!=t: E.append(('ch',a,t))
for f in flags:
    for t in (L,vx,vy): E.append(('cz',f,t))
def G_T_variants():
    out=[]
    for G in GV(vx,vy):
        for t in (vx,vy):
            for pa in (0,1):
                for pb in (0,1):
                    tof=[('x',L)]*pa+[('x',qy)]*pb+[('marg',L,qy,t)]+[('x',L)]*pa+[('x',qy)]*pb
                    out.append((G,tof))
    return out
def ok(fr):
    V=images(st,N,fr); return pivot_D(V,h,L) is not None
t0=time.time(); res=[]
for G,tof in G_T_variants():
    cands=[]
    if NEX==0: cands=[G+tof]
    for e in E:
        cands += [[e]+G+tof, G+[e]+tof, G+tof+[e]]
    for c in cands:
        fr=pre+c
        if not ok(fr): continue
        r=evaluate_frame(ctx,fr,nanc,L)
        if r is None: continue
        res.append((2*cxcost(fr)+r['walk'],r['nrot'],cxcost(fr),r['walk'],c))
res.sort(key=lambda x:x[:2])
for x in res[:8]: print(x)
print(len(res),'time %.1f'%(time.time()-t0))

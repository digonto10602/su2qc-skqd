from ev import *
import itertools,sys,time
ctx=ctx_of(sys.argv[1] if len(sys.argv)>1 else '2x2-hop1')
NCX=int(sys.argv[2]) if len(sys.argv)>2 else 1
R=ctx.roles; L=R['link']; vx=R['x']['vertex']; vy=R['y']['vertex']
qx=[w for w in R['x']['links'] if w!=L][0]; qy=[w for w in R['y']['links'] if w!=L][0]
pre=[('cx',qx,L),('cx',qx,qy)]
allw=[L,vx,vy,qx,qy]; tg=[L,vx,vy]
Gs=[[('cx',vy,vx),('ch',vx,vy)],[('cx',vx,vy),('ch',vy,vx)],[('cx',vy,vx),('z',vy),('ch',vx,vy)],[('cx',vx,vy),('z',vx),('ch',vy,vx)]]
tofs=[]
for t in tg:
    for a,b in itertools.combinations([w for w in allw if w!=t],2):
        for pa in (0,1):
            for pb in (0,1):
                g=[('x',a)]*pa+[('x',b)]*pb+[('ccx',a,b,t)]+[('x',a)]*pa+[('x',b)]*pb
                tofs.append(g)
cxs=[[('cx',a,t)] for t in tg for a in allw if a!=t]
def fast_ok(g):
    n=ctx.n_data; U=frame_unitary(n,g)
    for typ in ('X','Y'):
        Mr,yr,_=build_system(ctx,U,L,typ,n)
        d=np.linalg.lstsq(Mr,yr,rcond=None)[0]
        if np.linalg.norm(Mr@d-yr)<1e-8: return True
    return False
t0=time.time(); res=[]; seen=set(); cnt=0
for G in Gs:
  for tof in tofs:
    seqs=[[G,tof]]
    if NCX>=1:
        for c in cxs:
            seqs+= [[c,G,tof],[G,c,tof],[G,tof,c]]
    for s in seqs:
        g=pre+[x for part in s for x in part]
        cnt+=1
        if not fast_ok(g): continue
        r=evaluate(ctx,g,L,iters=4)
        if r is None: continue
        fc=sum(1 for x in g if x[0] in('cx','ch','cz'))+3*sum(1 for x in g if x[0]=='ccx')
        res.append((2*fc+r[0],fc,r[0],r[1],g))
res.sort(key=lambda x:x[:4])
for x in res[:12]: print(x)
print(len(res),cnt,'time',time.time()-t0)

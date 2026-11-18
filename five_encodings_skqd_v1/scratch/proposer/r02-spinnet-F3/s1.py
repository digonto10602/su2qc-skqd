import sys, time; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
key=sys.argv[1] if len(sys.argv)>1 else '2x2-hop1'
ctx=load(key); P=Prob(ctx)
L,a,b,vx,vy=1,0,2,3,4
W=[0,1,2,3,4]
cache={}
def evalops(ops):
    out=P.pivot(ops)
    if out is None: return None
    rest,idx,g=out
    k=(tuple(idx.tolist()),tuple(np.round(g,9).tolist()))
    if k not in cache:
        cache[k]=walsh_min(idx,g,len(rest))
    return cache[k]
gates=[]
for i in W:
    for j in W:
        if i!=j: gates.append([('cx',i,j)])
mgs=[]
for t in W:
    for c1,c2 in itertools.combinations([w for w in W if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                for pt in (0,1):
                    pre=([('x',c1)] if p1 else [])+([('x',c2)] if p2 else [])+([('x',t)] if pt else [])
                    mgs.append(pre+[('mg',c1,c2,t)]+pre)
bases={
 'F2':[('cx',a,L),('cx',a,b),('cx',vx,vy),('ch',vy,vx)],
 'F2r':[('cx',a,L),('cx',a,b),('cx',vy,vx),('ch',vx,vy)],
}
best=[]
t0=time.time()
for bn,base in bases.items():
    cands=[[]]+gates+mgs+[g1+g2 for g1 in gates for g2 in gates]+[m+g for m in mgs for g in gates]+[g+m for m in mgs for g in gates]
    for T in cands:
        ops=base+T
        r=evalops(ops)
        if r is None or isinstance(r,tuple) and r[0]=='dim': continue
        tot=2*cxcost(ops)+r[0]
        best.append((tot,bn,T,r[0],len(r[1])))
best.sort(key=lambda x:x[0])
for x in best[:15]: print(x)
print(len(best), time.time()-t0)

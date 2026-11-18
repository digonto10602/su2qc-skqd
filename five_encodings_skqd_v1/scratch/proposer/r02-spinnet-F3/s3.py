import sys, time; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from walsh import walsh_best
import proto
key=sys.argv[1]
ctx=load(key)
L, ends, pure, btw = proto.analyse(ctx)
vx,vy=ends['x']['v'],ends['y']['v']
P=Prob(ctx,nanc=1)
f=ctx.n_data
o3=[s for s in 'xy' if len(ends[s]['o'])==2][0]
oth='y' if o3=='x' else 'x'
a1,a2=ends[o3]['o']; qw=ends[oth]['o'][0]
pre=[('ccx',a1,a2,f)]
st=[('cx',a1,L),('cx',a2,L),('cx',a1,qw),('cx',a2,qw)]
ph=[('s',L)] if np.abs(np.asarray(ctx.h).imag).max()>1e-9 else []
G=[[('cz',L,vx)],[('cz',L,vy)],[('cz',f,vx)],[('cz',f,vy)],[('cz',vx,vy)],[('cz',L,f)]]
for c in (f,vx,vy,L):
    for t in (vx,vy):
        if c!=t:
            G.append([('ch',c,t)]); G.append([('x',c),('ch',c,t),('x',c)])
for c in (f,):
    for t in (vx,vy,L):
        G.append([('cx',c,t)])
G.append([('cx',vx,vy)]); G.append([('cx',vy,vx)])
g1=[a+b for a in G for b in G if a!=b]
t0=time.time(); res=[]
ZZ=[[],[('z',vy)]]
cache={}
for zz in ZZ:
  for vo in (0,1):
    A,B=(vx,vy) if vo==0 else (vy,vx)
    V=zz+[('cx',A,B),('ch',B,A)]
    for tgt in (vx,vy):
      for pl,pq,pt in itertools.product((0,1),(0,1),(0,1)):
        xs=([('x',L)] if pl else [])+([('x',qw)] if pq else [])+([('x',tgt)] if pt else [])
        M=xs+[('mg',L,qw,tgt)]+xs
        for e1 in g1:
          for pos in (0,1,2):
            body=(V+e1+M) if pos==0 else (V+M+e1) if pos==1 else (e1[:len(e1)//2]+V+e1[len(e1)//2:]+M)
            ops=pre+st+body+ph
            out=P.pivot(ops)
            if out is None: continue
            rest,idx,g=out
            k=(tuple(idx.tolist()),tuple(np.round(g,9).tolist()))
            if k not in cache: cache[k]=walsh_best(idx,g,len(rest))
            r=cache[k]
            if r is None: continue
            tot=2*(cxcost(ops)-3)+r[0]
            res.append((tot,r[0],ops))
res.sort(key=lambda x:x[0])
print(key, len(res), time.time()-t0)
for x in res[:5]: print(x)

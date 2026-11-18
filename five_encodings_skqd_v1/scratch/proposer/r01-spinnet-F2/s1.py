from ev import *
import itertools,sys,time
ctx=ctx_of(sys.argv[1] if len(sys.argv)>1 else '2x2-hop1')
R=ctx.roles; L=R['link']; vx=R['x']['vertex']; vy=R['y']['vertex']
qx=[w for w in R['x']['links'] if w!=L][0]; qy=[w for w in R['y']['links'] if w!=L][0]
print(L,vx,vy,qx,qy)
pre=[('cx',qx,L),('cx',qx,qy)]
# G variants: pre-1q on vx,vy, CX orientation, CH orientation
Gs=[]
for a,b in [(vx,vy),(vy,vx)]:
    for pre1 in [[],[('z',a)],[('z',b)],[('x',a)],[('x',b)],[('s',a)],[('sdg',a)]]:
        Gs.append(pre1+[('cx',b,a),('ch',a,b)])
        Gs.append([('cx',b,a)]+pre1+[('ch',a,b)])
t0=time.time(); res=[]
for G in Gs:
    for tgt in (vx,vy):
        for pol in (0,1):
            tof=([('x',qy)] if pol==0 else [])+[('ccx',qy,L,tgt)]+([('x',qy)] if pol==0 else [])
            for ext in [[],[('cx',qy,vx)],[('cx',qy,vy)],[('cx',qy,vx),('cx',qy,vy)],[('cz',qx,L)],[('cz',vx,L)],[('cz',vy,L)],[('cx',qx,vx)],[('cx',qx,vy)]]:
                g=pre+G+tof+ext
                r=evaluate(ctx,g,L,iters=4)
                if r is None: continue
                fc=sum(1 for x in g if x[0] in('cx','ch','cz'))+3*sum(1 for x in g if x[0]=='ccx')
                res.append((2*fc+r[0],fc,r[0],r[1],g))
res.sort(key=lambda x:x[:4])
for x in res[:15]: print(x)
print(len(res),'time',time.time()-t0)

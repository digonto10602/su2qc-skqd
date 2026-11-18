from ev import *
import sys
key=sys.argv[1]
d=D[key]; r=d['roles']; n=d['n']; print(key,r)
L=r['link']; vx=r['x']['vertex']; vy=r['y']['vertex']
xo=[w for w in r['x']['links'] if w!=L]; yo=[w for w in r['y']['links'] if w!=L]
def M(c1,c2,t,n1,n2,o=0):
    ops=[]
    if n1: ops.append(('x',c1))
    if n2: ops.append(('x',c2))
    ops.append(('marg',c1,c2,t) if o==0 else ('marg',c2,c1,t))
    if n1: ops.append(('x',c1))
    if n2: ops.append(('x',c2))
    return ops
px=xo[-1]; py=yo[-1]
best=[]
for gz in range(4):
  for bell in range(2):
    for o in range(2):
        F=[]
        for w in xo[:-1]: F.append(('cx',w,px))
        for w in yo[:-1]: F.append(('cx',w,py))
        F+= [('cx',px,L),('cx',px,py)]
        if gz&1: F.append(('z',vx))
        if gz&2: F.append(('z',vy))
        p,q=(vx,vy) if bell==0 else (vy,vx)
        F+=[('cx',p,q),('ch',q,p)]+M(L,py,q,1,1,o)
        res=align(d,F,n,pivots=[L])
        if res: best.append((2*fcost(F)+res[0],fcost(F),res[0],res[1]['nrot'],gz,bell,o))
best.sort(); print(best[:5])

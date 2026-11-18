from ev import *
import sys, time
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
g=n; nq=n+1
o1,o2=xo; b=yo[0]
pre=[('rccx',o1,o2,g),('cx',o1,o2),('cx',o2,L),('cx',o2,b),('z',vx)]
bell=[('cx',vx,vy),('ch',vy,vx)]
mar=M(L,b,vy,1,1)
act=[L,b,vx,vy,g,o2]
lib=[]
for c in act:
    for t in [L,b,vx,vy]:
        if c==t: continue
        lib.append([('ch',c,t)]); lib.append([('x',c),('ch',c,t),('x',c)])
        if c<t or t not in act: lib.append([('cz',c,t)])
print(len(lib))
t0=time.time(); res=[]
segs=[pre,bell,mar]
import itertools
for i,j in itertools.product(range(len(lib)),repeat=2):
    for pi in range(1,4):
        for pj in range(pi,4):
            S=[list(s) for s in segs]
            parts=[]
            for k in range(3):
                parts+=S[k]
                if pi==k+1: parts+=lib[i]
                if pj==k+1: parts+=lib[j]
            res_=align(d,parts,nq,pivots=[L])
            if res_:
                res.append((2*fcost(parts)+res_[0],fcost(parts),res_[0],res_[1]['nrot'],lib[i],lib[j],pi,pj))
print(time.time()-t0,len(res))
res.sort(key=lambda r:r[:4])
for x in res[:15]: print(x)

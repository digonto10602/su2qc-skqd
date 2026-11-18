import numpy as np, itertools, sys, time
from sim import run, apply
from analyze import new, st, h
from mtest import tauf, flagsA2, WB, X0,X1,Y0,Y1,MP,M,QJ
from fast import check
A2=7; n=8
hs=h.copy()
for i in range(80):
    if (new[i]>>1)&7!=2: hs[i,:]=0; hs[:,i]=0
pre=tauf+flagsA2(A2)+WB
V0=run(pre,n,[int(s) for s in st])
def app(V,ops):
    for o in ops: V=apply(V,o,n)
    return V
wires=[X0,Y0,MP,M,QJ,A2,X1,Y1]
gates=[]
for a in wires:
    for b in wires:
        if a==b: continue
        gates.append((1,[('cx',a,b)]))
        for ph in ([],[('s',b)],[('sdg',b)],[('z',b)]):
            gates.append((1,ph+[('ch',a,b)]))
        gates.append((1,[('x',a),('cx',a,b),('x',a)]))
        gates.append((1,[('x',a),('ch',a,b),('x',a)]))
print(len(gates))
prefixes={'none':[], 'sx_hx':[('s',X0),('h',X0)], 'sdgx_hx':[('sdg',X0),('h',X0)]}
t0=time.time()
for pn,pf in prefixes.items():
    V1=app(V0,pf)
    r=check(V1,hs,n)
    if r: print('prefix only',pn,r[:3])
    for i,(c1,g1) in enumerate(gates):
        V2=app(V1,g1)
        r=check(V2,hs,n,maxc=3)
        if r: print(pn,'d1',g1,r[:3]); sys.stdout.flush()
        for (c2,g2) in gates:
            V3=app(V2,g2)
            r=check(V3,hs,n,maxc=3)
            if r: print(pn,'d2',g1,g2,r[:3]); sys.stdout.flush()
    print('done',pn,time.time()-t0); sys.stdout.flush()

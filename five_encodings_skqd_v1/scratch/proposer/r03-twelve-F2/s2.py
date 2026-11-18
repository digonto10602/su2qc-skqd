import numpy as np, itertools, sys, time
from sim import run, apply
from analyze import new, st, h
from mtest import tauf, flagsA2, WB, X0,X1,Y0,Y1,MP,M,QJ
from fast import lam_rows
A2,A3=7,8; n=9
scols=[i for i in range(80) if (new[i]>>1)&7==2]
hss=h[np.ix_(scols,scols)]
stl=[int(st[i]) for i in scols]
def check_s(V):
    # V: 512 x 10 ; restrict rows A3=1 handled by requiring A3 in controls
    Vh=V@hss; N=2**n; idx=np.arange(N)
    best=None
    for t in range(n):
        if t==A3: continue
        for axis in ('x','y'):
            lam=lam_rows(V,Vh,n,t,axis)
            if lam is None: continue
            m=~np.isnan(lam) & (((idx>>A3)&1)==1)
            others=[q for q in range(n) if q not in (t,A3)]
            for k in (0,1,2):
                for C in itertools.combinations(others,k):
                    cell=np.zeros(N,int)
                    for j,q in enumerate(C): cell|=((idx>>q)&1)<<j
                    c=cell[m]; v=lam[m]
                    mx=np.full(2**k,-1e9); mn=np.full(2**k,1e9)
                    np.maximum.at(mx,c,v); np.minimum.at(mn,c,v)
                    if np.all((mx<-1e8)|(mx-mn<1e-9)):
                        if best is None or k<best[0]: best=(k,t,axis,C)
                        break
    return best
flags=flagsA2(A2)+[('rccx',A2,Y0,A3)]
base=run(tauf+flags,n,stl)
def app(V,ops):
    for o in ops: V=apply(V,o,n)
    return V
wires=[X0,X1,Y0,Y1,MP,M,QJ,A2]
g1=[]
for a in wires:
    for b in wires:
        if a==b: continue
        g1.append((1,[('cx',a,b)])); g1.append((1,[('x',a),('cx',a,b),('x',a)]))
        for ph in ([],[('s',b)],[('sdg',b)],[('z',b)]):
            g1.append((1,ph+[('ch',a,b)])); g1.append((1,ph+[('x',a),('ch',a,b),('x',a)]))
for a,b in itertools.combinations(wires,2):
    for t in wires:
        if t in (a,b): continue
        for pa in (0,1):
            for pb in (0,1):
                pre=([('x',a)] if pa else [])+([('x',b)] if pb else [])
                g1.append((3,pre+[('rccx',a,b,t)]+pre))
print('gates',len(g1)); sys.stdout.flush()
pfx={'none':[], 'sh':[('s',X0),('h',X0)], 'sdgh':[('sdg',X0),('h',X0)], 'h':[('h',X0)]}
mpfx={'none':[], 's':[('s',M)], 'sdg':[('sdg',M)]}
t0=time.time()
V=base
for k in range(len(WB)+1):
    if k>0: V=apply(V,WB[k-1],n)
    if WB[k-1][0] not in ('cx','rccx','cz','x') and k>0 and k<len(WB): continue
    for pn,pf in pfx.items():
      for mn_,mf in mpfx.items():
        V1=app(V,pf+mf)
        r=check_s(V1)
        if r: print('k',k,pn,mn_,'free',r); sys.stdout.flush()
        for c,g in g1:
            V2=app(V1,g)
            r=check_s(V2)
            if r: print('k',k,pn,mn_,c,g,r); sys.stdout.flush()
    print('k done',k,time.time()-t0); sys.stdout.flush()

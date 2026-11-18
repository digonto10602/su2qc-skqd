# classical tail search after strong prefix (strong block, weak coords)
import numpy as np, itertools
from final1 import out, st, h, X0,X1,Y0,Y1,MP,M,QJ,A1,A2
from sim import run
pref=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M)]
V=run(list(out)+pref,9,st); G=V@h@V.conj().T
occ=set(int(r) for r in np.nonzero(abs(V).sum(1)>1e-9)[0] if (r>>8&1) and (r>>2&1))
pair=set(int(r) for r in np.unique(np.nonzero(abs(G)>1e-9)[0]) if (r>>8&1) and (r>>2&1))
print('pair',[format(p,'09b')[::-1] for p in pair])
loc=lambda r: (r&1)|((r>>4&1)<<1)|((r>>5&1)<<2)|((r>>6&1)<<3)   # X0 mp m qj
occL=set(loc(r) for r in occ); pairL=set(loc(r) for r in pair)
W=[0,1,2,3]  # local wires X0 mp m qj
def ap(p,g):
    if g[0]=='cx': c,t=g[1],g[2]; return p^(((p>>c)&1)<<t)
    c1,v1,c2,v2,t=g[1:]; return p^((((p>>c1)&1)==v1 and ((p>>c2)&1)==v2)<<t)
CX=[('cx',c,t) for c in W for t in W if c!=t]
TOF=[('tof',c1,v1,c2,v2,t) for t in W for c1,c2 in itertools.combinations([q for q in W if q!=t],2) for v1 in (0,1) for v2 in (0,1)]
def goal(o,pr):
    a,b=sorted(pr); d=a^b
    if bin(d).count('1')!=1: return []
    t=d.bit_length()-1; res=[]
    for w1,w2 in itertools.combinations([q for q in W if q!=t],2):
        v1,v2=(a>>w1)&1,(a>>w2)&1
        cell=[p for p in range(16) if (p>>w1)&1==v1 and (p>>w2)&1==v2]
        if all((p in pr) or (p not in o) for p in cell): res.append((t,w1,v1,w2,v2))
    for w1 in [q for q in W if q!=t]:
        v1=(a>>w1)&1
        cell=[p for p in range(16) if (p>>w1)&1==v1]
        if all((p in pr) or (p not in o) for p in cell): res.append(('ONE',t,w1,v1))
    return res
print('no tail', goal(occL,pairL))
for n in [1,2,3]:
    for seq in itertools.product(CX,repeat=n):
        o=set(occL); pr=set(pairL)
        for g in seq: o={ap(p,g) for p in o}; pr={ap(p,g) for p in pr}
        r=goal(o,pr)
        if r: print(n,seq,r)
for g in TOF:
    o={ap(p,g) for p in occL}; pr={ap(p,g) for p in pairL}
    r=goal(o,pr)
    if r: print('tof',g,r)

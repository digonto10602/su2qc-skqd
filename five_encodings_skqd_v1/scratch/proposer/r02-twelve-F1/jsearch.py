import numpy as np, itertools, sys
from sim import *
from pairs import pairs
from design1 import PHI,PREP,MER
def table(tg):
    W=PHI+PREP+[('z',5)]*tg[0]+[MER[0]]+[('z',4)]*tg[1]+[MER[1]]+[('z',0)]*tg[2]+[MER[2]]
    P=pairs(W); rows=[]; seen=set()
    for name,cs,us in P:
        c=cs[0][0]
        if c in seen: continue
        seen.add(c); b=us[0][0]
        rows.append((tuple(int(x) for x in c[:6]),tuple(int(x) for x in b[:6]),us[0][1]/cs[0][1]))
    return rows
# functions f over 6 bits (excluding target): literals and parities of 2, and const
def funcs(t):
    others=[w for w in range(6) if w!=t]
    out=[('1',lambda b:1,1)]
    for w in others:
        out.append((f'w{w}',lambda b,w=w:b[w],4)); out.append((f'!w{w}',lambda b,w=w:1-b[w],4))
    for w1,w2 in itertools.combinations(others,2):
        out.append((f'w{w1}^w{w2}',lambda b,w1=w1,w2=w2:b[w1]^b[w2],6))
        out.append((f'!w{w1}^w{w2}',lambda b,w1=w1,w2=w2:1^b[w1]^b[w2],6))
    for w1,w2 in itertools.combinations(others,2):
        for p1,p2 in itertools.product([0,1],repeat=2):
            out.append((f'{"!"*p1}w{w1}&{"!"*p2}w{w2}',lambda b,w1=w1,w2=w2,p1=p1,p2=p2:(b[w1]^p1)&(b[w2]^p2),14))
    return out
F={t:funcs(t) for t in range(6)}
best=[]
def dfs(B,C,seq,cost,maxc):
    need=[t for t in range(6) if any(b[t]!=c[t] for b,c in zip(B,C))]
    if not need:
        best.append((cost,seq)); return
    # lower bound
    if cost+len(need)>maxc: return
    for t in range(6):
        for name,f,cc in F[t]:
            if cost+cc>maxc: continue
            NB=[tuple(b[k]^(f(b) if k==t else 0) for k in range(6)) for b in B]
            # heuristic: only accept if it fixes target bit completely, or for constants
            if all(nb[t]==c[t] for nb,c in zip(NB,C)):
                dfs(NB,C,seq+[(t,name)],cost+cc,maxc)
if __name__=='__main__':
  for tg in itertools.product([0,1],repeat=3):
    rows=table(tg)
    B=[r[1] for r in rows]; C=[r[0] for r in rows]
    best.clear()
    dfs(B,C,[],0,int(sys.argv[1]))
    best.sort()
    print(tg,best[:3])

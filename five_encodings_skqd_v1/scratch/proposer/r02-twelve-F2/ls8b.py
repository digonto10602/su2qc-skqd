import sys, random, pickle, itertools
from fast import *
from fast8 import solve8
WIRES=[0,1,2,3,4,5,6]
CTRL=[0,1,2,3,4,5,6,8]
def cost_of(W, budget):
    data,msg=prep(W)
    if data is None: return None
    base=cxcount(W)
    if base>budget: return None
    r=solve8(W,data,maxcost=min(6,budget-base))
    if r is None: return None
    return base+r[0], r
def neighbors(W):
    L=len(W)
    for i in range(L):
        yield W[:i]+W[i+1:]
    for i in range(L):
        for j in range(i+1,L):
            if W[i][0] in ("cx","x") and W[j][0] in ("cx","x"):
                yield W[:i]+W[i+1:j]+W[j+1:]
    for i,g in enumerate(W):
        if g[0]=="cx":
            for c in CTRL:
                if c!=g[2] and c!=g[1]: yield W[:i]+[("cx",c,g[2])]+W[i+1:]
            for t in WIRES:
                if t!=g[1] and t!=g[2]: yield W[:i]+[("cx",g[1],t)]+W[i+1:]
        if g[0] in ("ccx","rccx"):
            a,b,t=g[1:]
            for k in ("ccx","rccx"):
                for (p,q) in ((a,b),(b,a)):
                    if (k,p,q)!=(g[0],a,b): yield W[:i]+[(k,p,q,t)]+W[i+1:]
            for c in CTRL:
                if c not in (a,b,t):
                    yield W[:i]+[(g[0],c,b,t)]+W[i+1:]
                    yield W[:i]+[(g[0],a,c,t)]+W[i+1:]
            for t2 in WIRES:
                if t2 not in (a,b,t): yield W[:i]+[(g[0],a,b,t2)]+W[i+1:]
    for i in range(L+1):
        for w in WIRES:
            yield W[:i]+[("x",w)]+W[i:]
    for i in range(L-1):
        yield W[:i]+[W[i+1],W[i]]+W[i+2:]
    for i in range(L):
        rest=W[:i]+W[i+1:]
        for j in range(len(rest)+1):
            if j!=i: yield rest[:j]+[W[i]]+rest[j:]
    for i in range(L):
        if W[i][0]!="cx": continue
        rest=W[:i]+W[i+1:]
        for j,g in enumerate(rest):
            if g[0] in ("ccx","rccx"):
                a,b,t=g[1:]
                for c in CTRL:
                    if c not in (a,b,t):
                        yield rest[:j]+[(g[0],c,b,t)]+rest[j+1:]
                        yield rest[:j]+[(g[0],a,c,t)]+rest[j+1:]
                for t2 in WIRES:
                    if t2 not in (a,b,t): yield rest[:j]+[(g[0],a,b,t2)]+rest[j+1:]
    for i in range(L+1):
        for c in CTRL:
            for t in WIRES:
                if c!=t: yield W[:i]+[("cx",c,t)]+W[i:]
def norm(W):
    # cancel adjacent identical self-inverse x/cx
    out=[]
    for g in W:
        if out and out[-1]==g and g[0] in ("x","cx"): out.pop()
        else: out.append(g)
    return out
W=pickle.load(open(sys.argv[1],"rb"))
best=cost_of(W,999)
print("start",best[0],flush=True)
bestc=best[0]
seen=set()
improved=True
plateau=0
while improved:
    improved=False
    cand=list(neighbors(W))
    random.shuffle(cand)
    for W2 in cand:
        W2=norm(W2)
        key=tuple(W2)
        if key in seen: continue
        seen.add(key)
        r=cost_of(W2,bestc)
        if r is None: continue
        if r[0]<bestc or (r[0]==bestc and plateau<40 and cxcount(W2)<=cxcount(W)+3):
            if r[0]==bestc: plateau+=1
            else: plateau=0
            W=W2; bestc=r[0]; improved=True
            print("acc",bestc,cxcount(W),r[1],W,flush=True)
            pickle.dump((W,r),open(sys.argv[2],"wb"))
            break
print("final",bestc)

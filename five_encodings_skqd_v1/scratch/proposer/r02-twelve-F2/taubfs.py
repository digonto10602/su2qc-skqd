import itertools
X0,X1,Y0,Y1,MP,M,QJ=range(7)
b=lambda *ws: sum(1<<w for w in ws)
t1=b(X0,X1,QJ); t2=b(X0,Y0,MP,M); t3=b(Y0,Y1,QJ); L=b(X0,M,QJ)
span=[0,t1,t2,t3,t1^t2,t1^t3,t2^t3,t1^t2^t3]
Lset=set(L^s for s in span)
fixed={MP:b(MP),M:b(M),QJ:b(QJ)}
T=[X0,X1,Y0,Y1]
def ok(st):
    rs=list(st)
    for perm in itertools.permutations(range(4)):
        if rs[perm[0]]==t1 and rs[perm[1]]==t2 and rs[perm[2]]==t3 and rs[perm[3]] in Lset: return perm
    return None
start=tuple(1<<w for w in T)
frontier={start:[]}
seen={start}
for depth in range(1,9):
    new={}
    for st,path in frontier.items():
        full=dict(fixed); full.update({w:r for w,r in zip(T,st)})
        for ti,t in enumerate(T):
            for c in range(7):
                if c==t: continue
                ns=list(st); ns[ti]^=full[c]; ns=tuple(ns)
                if ns in seen: continue
                seen.add(ns); new[ns]=path+[(c,t)]
                p=ok(ns)
                if p is not None:
                    print("depth",depth,new[ns],p); raise SystemExit
    frontier=new
    print("depth",depth,"states",len(frontier),flush=True)

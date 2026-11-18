import itertools, pickle, sys
X0,X1,Y0,Y1,MP,M,QJ=range(7)
TAUp=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",MP,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0)]
G=[(c,t) for c in range(7) for t in range(7) if c!=t]
def app(Mx,c,t):
    L=list(Mx); L[t]^=L[c]; return tuple(L)
I=tuple(1<<i for i in range(7))
T=I
for _,c,t in TAUp: T=app(T,c,t)
def level(start,n):
    cur={start:[()]}
    allv=[cur]
    for k in range(n):
        nxt={}
        for Mx,paths in cur.items():
            for (c,t) in G:
                N=app(Mx,c,t)
                for p in paths[:50]:
                    nxt.setdefault(N,[]).append(p+((c,t),))
        cur=nxt; allv.append(cur)
    return allv
F=level(I,3)[3]
B=level(T,4)[4]   # sequences applied to T; CX is self-inverse so reverse them
sols=[]
for Mx,ps in F.items():
    if Mx in B:
        for p in ps:
            for q in B[Mx][:200]:
                sols.append(p+tuple(reversed(q)))
# verify and dedupe
out=set()
for s in sols:
    Mx=I
    for c,t in s: Mx=app(Mx,c,t)
    if Mx==T: out.add(s)
print(len(out))
pickle.dump(sorted(out),open('taus7.pkl','wb'))

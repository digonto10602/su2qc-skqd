import numpy as np, itertools, sys, time
args=sys.argv[1:]
C1=int(args[0]); C2=int(args[1]); X3=int(args[2]); Y3=int(args[3])
sys.argv=[sys.argv[0],"1","0","0",str(X3),str(Y3)]
exec(open('search1b.py').read().split('# BFS over')[0])
def pt(M): return tuple(int(np.argmax(M[:,i])) for i in range(16))
gp=[(gc,gn,pt(G)) for gc,gn,G in gates]
start=tuple(range(16))
def bfs(C, keyf):
    best={keyf(start):(0,[],start)}; fr=[(0,[],start)]
    while fr:
        nf=[]
        for cost,seq,p in fr:
            for gc,gn,g in gp:
                c2=cost+gc
                if c2>C: continue
                p2=tuple(g[x] for x in p); k=keyf(p2)
                if k in best and best[k][0]<=c2: continue
                best[k]=(c2,seq+[gn],p2); nf.append((c2,seq+[gn],p2))
        fr=nf
    return best
P1=bfs(C1, lambda p: tuple(p[c] for c in codes))
P2=bfs(C2, lambda p: p)
print('P1',len(P1),'P2',len(P2),flush=True)
i02=codes[states.index((0,2))]; i20=codes[states.index((2,0))]
ncore=9
lab=['b']*16
res=[]
for k,(cost,seq,p) in P1.items():
    a,b=p[i02],p[i20]; d=a^b
    if d&(d-1): continue
    Fp=np.zeros((16,16))
    for i in range(16): Fp[p[i],i]=1
    for rc,rn,R in rots:
        F2=R@Fp; Hp=F2@H@F2.T
        occ=np.where(np.abs(F2[:,codes]).sum(1)>1e-9)[0]
        if max(abs(Hp[i,i]) for i in occ)>1e-9: continue
        edges=[];deg={}
        for i in occ:
            for j in occ:
                if i<j and abs(Hp[i,j])>1e-9: deg[i]=deg.get(i,0)+1; deg[j]=deg.get(j,0)+1; edges.append((i,j))
        if max(deg.values())!=1: continue
        bright=set(deg); dark=set(int(i) for i in occ)-bright
        # which edge is N2 (involves E)
        iE=codes[states.index((1,1))]
        e2=[e for e in edges if np.abs(F2[e[0],iE])>1e-9 or np.abs(F2[e[1],iE])>1e-9]
        for (sc,sseq,q) in P2.values():
            ms=set(q[i]^q[j] for i,j in edges)
            if len(ms)!=1: continue
            m=next(iter(ms))
            if m&(m-1): continue
            piv=m.bit_length()-1
            B=set(q[i] for i in bright); Dk=set(q[i] for i in dark)
            best_u=None
            for u in range(4):
                if u==piv: continue
                if all(x>>u&1 for x in B) and all(not (x>>u&1) for x in Dk): best_u=u
            if best_u is None: continue
            tbit=None
            n2=set(q[i] for e in e2 for i in e)
            for t in range(4):
                if t in (piv,best_u): continue
                if all(x>>t&1 for x in n2) and all(not(x>>t&1) for x in B-n2): tbit=t
                if all(not(x>>t&1) for x in n2) and all((x>>t&1) for x in B-n2): tbit=-t-1
            res.append((cost+rc+sc, tbit is None, seq+[rn]+sseq, piv, best_u, tbit))
res.sort(key=lambda r:(r[0],r[1]))
print(len(res))
for r in res[:30]: print(r)

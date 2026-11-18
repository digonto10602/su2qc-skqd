exec(open('search1b.py').read().split('# BFS over')[0])
C1=int(sys.argv[2])
# BFS perms as tuples (image of each of 16 slots)
def pt(M): return tuple(int(np.argmax(M[:,i])) for i in range(16))
gp=[(gc,gn,pt(G)) for gc,gn,G in gates]
start=tuple(range(16))
best={tuple(start[c] for c in codes):(0,[],start)}
frontier=[(0,[],start)]
while frontier:
    nf=[]
    for cost,seq,p in frontier:
        for gc,gn,g in gp:
            c2=cost+gc
            if c2>C1: continue
            p2=tuple(g[x] for x in p); k=tuple(p2[c] for c in codes)
            if k in best and best[k][0]<=c2: continue
            best[k]=(c2,seq+[gn],p2); nf.append((c2,seq+[gn],p2))
    frontier=nf
print("perm configs",len(best))
i02=codes[states.index((0,2))]; i20=codes[states.index((2,0))]
res=[]
for k,(cost,seq,p) in best.items():
    a,b=p[i02],p[i20]; d=a^b
    if d&(d-1): continue
    F=np.zeros((16,16))
    for i in range(16): F[p[i],i]=1
    for rc,rn,R in rots:
        F2=R@F; Hp=F2@H@F2.T
        occ=np.where(np.abs(F2[:,codes]).sum(1)>1e-9)[0]
        deg={}
        edges=[]
        for i in occ:
            for j in occ:
                if i<j and abs(Hp[i,j])>1e-9: deg[i]=deg.get(i,0)+1; deg[j]=deg.get(j,0)+1; edges.append((i,j))
        if max(deg.values())==1 and max(abs(Hp[i,i]) for i in occ)<1e-9:
            ms=sorted(set(i^j for i,j in edges))
            res.append((cost+rc,len(ms),seq+[rn],ms,len(occ)))
res.sort()
for r in res: print(r)
print(len(res))

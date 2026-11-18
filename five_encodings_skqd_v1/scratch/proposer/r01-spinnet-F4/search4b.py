exec(open('search3b.py').read().split('i02=codes')[0])
C2=int(sys.argv[3])
# small perm set for suffix
suf={start:(0,[])}
fr=[(0,[],start)]
while fr:
    nf=[]
    for cost,seq,p in fr:
        for gc,gn,g in gp:
            if cost+gc>C2: continue
            p2=tuple(g[x] for x in p)
            if p2 in suf and suf[p2][0]<=cost+gc: continue
            suf[p2]=(cost+gc,seq+[gn]); nf.append((cost+gc,seq+[gn],p2))
    fr=nf
print('suffix perms',len(suf))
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
        edges=[];deg={}
        for i in occ:
            for j in occ:
                if i<j and abs(Hp[i,j])>1e-9: deg[i]=deg.get(i,0)+1; deg[j]=deg.get(j,0)+1; edges.append((i,j))
        if max(deg.values())!=1: continue
        if max(abs(Hp[i,i]) for i in occ)>1e-9: continue
        for q,(sc,sseq) in suf.items():
            ms=set(q[i]^q[j] for i,j in edges)
            if len(ms)==1:
                m=next(iter(ms))
                if m&(m-1)==0: res.append((cost+rc+sc,seq+[rn]+sseq,m,len(occ)))
res.sort()
for r in res[:40]: print(r)
print(len(res))

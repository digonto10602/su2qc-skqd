import numpy as np, itertools, sys, time, math
FR=None
sys.argv=[sys.argv[0],"1"]+sys.argv[1:]
src=open('search1b.py').read().split('gates=[]')[0].replace("X3=int(sys.argv[4]); Y3=int(sys.argv[5])","X3=0;Y3=0")
exec(src)
exec(open('search1.py').read().split('gates=[]')[1].split('def aligned')[0].join(['gates=[]\n','']))
C1=int(sys.argv[2])
# 2-valent model with class wire: values per wx
def Hcls(wx):
    Hm=np.zeros((16,16))
    def add(s,t,v): Hm[idx(*s),idx(*t)]=v; Hm[idx(*t),idx(*s)]=v
    sg=(-1)**wx
    add((1,0),(0,1),-0.5*sg); add((2,1),(1,2),0.5*sg)
    a2=-(0.7071067811865476 if wx==0 else 0.3535533905029515)
    add((1,1),(2,0),a2); add((1,1),(0,2),a2)
    return Hm
Hs=[Hcls(0),Hcls(1)]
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
print("perm configs",len(best),flush=True)
i02=codes[states.index((0,2))]; i20=codes[states.index((2,0))]
# Walsh machinery over variables: rest bits (3) + wx
allS=[S for r in range(5) for S in itertools.combinations(range(4),r)]
def chi(S,pts):
    return np.prod(1-2*pts[:,list(S)],axis=1) if S else np.ones(len(pts))
def gray(terms):
    best=None
    for perm in itertools.permutations(range(len(terms))):
        cur=0;c=0
        for p in perm: c+=bin(cur^terms[p]).count('1'); cur=terms[p]
        c+=bin(cur).count('1')
        if best is None or c<best: best=c
    return best
def walsh_cost(pts,vals):
    cols={S:chi(S,pts) for S in allS}
    if np.max(np.abs(vals))<1e-9: return 0,0
    for size in range(1,7):
        bestc=None
        for sup in itertools.combinations(allS,size):
            A=np.stack([cols[S] for S in sup],1)
            x,*_=np.linalg.lstsq(A,vals,rcond=None)
            if np.max(np.abs(A@x-vals))<1e-9:
                terms=[sum(1<<i for i in S) for S in sup]
                c=gray(terms) if size<=6 else 99
                if bestc is None or c<bestc: bestc=c
        if bestc is not None: return bestc,size
    return 99,99
def evaluate(F):
    # returns R cost or None
    groups={}
    occs=[]
    for wx in (0,1):
        Hp=F@Hs[wx]@F.T
        occ=np.where(np.abs(F[:,codes]).sum(1)>1e-9)[0]
        if max(abs(Hp[i,i]) for i in occ)>1e-9: return None
        deg={}
        for i in occ:
            for j in occ:
                if i<j and abs(Hp[i,j])>1e-9:
                    deg[i]=deg.get(i,0)+1; deg[j]=deg.get(j,0)+1
                    groups.setdefault(i^j,[]).append((wx,i,j,Hp[i,j]))
        if deg and max(deg.values())>1: return None
        occs.append(occ)
    total=0; rots=0
    for m,prs in groups.items():
        mw=[w for w in range(4) if m>>w&1]; piv=mw[0]
        def cm(i):
            if i>>piv&1:
                for w in mw[1:]: i^=1<<w
            return i
        rest=[w for w in range(4) if w!=piv]
        req={}
        for wx in (0,1):
            for i in occs[wx]:
                ci=cm(i); req[tuple((ci>>w)&1 for w in rest)+(wx,)]=0.0
        for wx,i,j,v in prs:
            ci,cj=cm(i),cm(j)
            if ci^cj!=1<<piv: return None
            req[tuple((ci>>w)&1 for w in rest)+(wx,)]=v
        pts=np.array(list(req),int); vals=np.array([req[k] for k in req])
        c,s=walsh_cost(pts,vals)
        total+=c+2*(len(mw)-1); rots+=s
    return total,rots
res=[]
t0=time.time()
for k,(cost,seq,p) in best.items():
    a,b=p[i02],p[i20]; d=a^b
    if d&(d-1): continue
    Fp=np.zeros((16,16))
    for i in range(16): Fp[p[i],i]=1
    for rc,rn,R in rots:
        F2=R@Fp
        # quick matching test with wx=0
        Hp=F2@Hs[0]@F2.T
        occ=np.where(np.abs(F2[:,codes]).sum(1)>1e-9)[0]
        if max(abs(Hp[i,i]) for i in occ)>1e-9: continue
        ev=evaluate(F2)
        if ev is None: continue
        res.append((2*(cost+rc)+ev[0], cost+rc, ev, seq+[rn]))
res.sort()
print('time',time.time()-t0, len(res))
for r in res[:40]: print(r)

import numpy as np, itertools, sys, time
P = np.load('KLparts.npy')
side = sys.argv[1] if len(sys.argv)>1 else 'L'
K = (P[0]+P[1]) if side=='L' else (P[2]+P[3]).T   # right: use lowering transpose -> raising-like
K = np.where(np.abs(K)>1e-9, K, 0)
n=4; D=16
phys = [s for s in range(16) if not (((s>>3)&1)==0 and ((s>>2)&1)==1)]
chain_sp = set(np.nonzero(np.abs(K).sum(0)+np.abs(K).sum(1))[0])
# singlet subspace: physical complement of the chain span (chain span = range+domain of K)
Pphys = np.zeros((D,D)); 
for s in phys: Pphys[s,s]=1
Uc,sc,_ = np.linalg.svd(np.hstack([K, K.T]))
Cb = Uc[:, sc>1e-9]   # orthonormal basis of chain span
Pch = Cb@Cb.T
Psing = Pphys - Pch
print('chain dim', Cb.shape[1], 'singlet rank', np.linalg.matrix_rank(Psing))
I2=np.eye(2); X=np.array([[0,1],[1,0]]); Hm=np.array([[1,1],[1,-1]])/np.sqrt(2)
def perm_gate(f):
    G=np.zeros((D,D))
    for s in range(D): G[f(s),s]=1
    return G
def ctrl1(c,t,U,pol=1):
    G=np.zeros((D,D))
    for s in range(D):
        if ((s>>c)&1)==pol:
            b=(s>>t)&1
            for o in range(2): G[(s&~(1<<t))|(o<<t), s]+=U[o,b]
        else: G[s,s]=1
    return G
gates=[]
for c in range(n):
    for t in range(n):
        if c!=t:
            gates.append((('cx',c,t),1,perm_gate(lambda s,c=c,t=t: s^(1<<t) if (s>>c)&1 else s)))
            gates.append((('ch',c,t),1,ctrl1(c,t,Hm,1)))
            gates.append((('nch',c,t),1,ctrl1(c,t,Hm,0)))
CCXC = float(sys.argv[2]) if len(sys.argv)>2 else 6
for t in range(n):
    for c1,c2 in itertools.combinations([q for q in range(n) if q!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gates.append((('ccx',c1,p1,c2,p2,t),CCXC,perm_gate(lambda s,c1=c1,c2=c2,p1=p1,p2=p2,t=t: s^(1<<t) if ((s>>c1)&1)==p1 and ((s>>c2)&1)==p2 else s)))
for t in range(n):
    gates.append((('h',t),0,np.kron(np.eye(2**(n-1-t)),np.kron(Hm,np.eye(2**t)))))
def check(F):
    Kp = F@K@F.T
    nz = np.argwhere(np.abs(Kp)>1e-4)
    if len(nz)==0: return None
    # each row/col at most one entry
    if np.any((np.abs(Kp)>1e-4).sum(0)>1) or np.any((np.abs(Kp)>1e-4).sum(1)>1): return None
    Qs = F@Psing@F.T
    sing_slots = set(np.nonzero(np.abs(np.diag(Qs))>1e-4)[0])
    Pp = F@Pphys@F.T
    phys_slots = set(np.nonzero(np.abs(np.diag(Pp))>1e-4)[0])
    for zb,sb in itertools.permutations(range(n),2):
        mask=(1<<zb)|(1<<sb)
        if any(((r^s)&~mask) for r,s in nz): continue
        others=[q for q in range(n) if q not in (zb,sb)]
        pat=lambda s: ((s>>zb)&1) | (((s>>sb)&1)<<1)
        ids={}
        for r,s in nz:
            i = s & ~mask
            ids.setdefault(i,set()).add((pat(s),pat(r)))
        sets=list(ids.values())
        if len(ids)!=3 or any(x!=sets[0] for x in sets): continue
        tr=sets[0]
        if len(tr)!=2: continue
        (a,b),(c,d)=sorted(tr)
        # chain e0->e1->e2
        if b==c: e=(a,b,d)
        elif d==a: e=(c,d,b)
        else: continue
        if len(set(e))!=3: continue
        e3=({0,1,2,3}-set(e)).pop()
        # singlets must be at pattern e3 or in the free id
        freeid = [i for i in range(16) if (i&mask)==0 and i not in ids]
        ok=True
        for s in sing_slots:
            if pat(s)!=e3 and (s&~mask) not in freeid: ok=False;break
        if not ok: continue
        # physical states at active patterns of chain ids must be chain states (no extra phys at chain id slots) - covered by singlets check
        return (zb,sb,e,e3,sorted(ids),freeid)
    return None
F0=np.eye(D)
GD={nm:G for nm,gc,G in gates}
key=lambda F: hash(np.round(F,4).tobytes())
frontier={key(F0):(F0,[],0)}
seen={key(F0)}
MAXC = float(sys.argv[3]) if len(sys.argv)>3 else 12
levels={0:[(F0,[],0)]}
t0=time.time(); found=[]
cost_levels=sorted(set([0]))
import heapq
pq=[(0,0,[],F0,0)]; cnt=0
while pq:
    c,_,seq,F,nh = heapq.heappop(pq)
    F = np.eye(D)
    for nm in seq: F = GD[nm]@F
    r = check(F)
    if r: 
        print('FOUND cost',c,seq,r, flush=True); found.append((c,seq,r))
        if len(found)>=int(sys.argv[4] if len(sys.argv)>4 else 5): break
        continue
    for name,gc,G in gates:
        if seq and seq[-1]==name: continue
        nh2 = nh + (name[0] in ('h','ch','nch'))
        if nh2>int(sys.argv[5] if len(sys.argv)>5 else 2): continue
        c2=c+gc
        if c2>MAXC: continue
        F2=G@F
        k=key(F2)
        if k in seen: continue
        seen.add(k); cnt+=1
        heapq.heappush(pq,(c2,cnt,seq+[name],None,nh2))
    if len(seen)>2500000: print('seen limit'); break
print('done', time.time()-t0, len(seen))

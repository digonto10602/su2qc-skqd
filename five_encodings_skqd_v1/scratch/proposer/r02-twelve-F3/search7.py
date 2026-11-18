import itertools, heapq, sys, pickle
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
el=[g for g in gates if bin(g[1]).count('1')==1 and bin(g[2]).count('1')==1 and bin(g[0][0]).count('1')<=2]
uni=[((0,1),f,v) for (f,v) in trans if bin(f).count('1')==1 and bin(v).count('1')==1]
lib=el+uni
weak.sort()
aligns=[]
for seq in itertools.product(lib,repeat=4):
    nt=sum(1 for g in seq if g[0]!=(0,1))
    if nt>2: continue
    W=None; ok=True
    for tau,y,C,P1,P2 in weak:
        p1,p2=P1,P2
        for g in seq: p1=apply(g,tau,p1);p2=apply(g,tau,p2)
        if W is None: W=p1^p2
        elif p1^p2!=W: ok=False;break
    if ok: aligns.append(seq)
# dedupe aligns by per-block linear maps
def blockmap(seq,tau):
    out=[]
    for x in range(8):
        for g in seq: x=apply(g,tau,x)
        out.append(x)
    return tuple(out)
taus=sorted(set(w[0] for w in weak))
uniq={}
for s in aligns:
    k=tuple(blockmap(s,t) for t in taus)
    if k not in uniq: uniq[k]=s
print('aligns',len(aligns),'unique',len(uniq))
# prefix gates on centers (12) with per-block translation tvec (6 blocks)
chains=[(tau,y,C,P1,P2) for tau,y,C,P1,P2 in weak]
bidx={t:i for i,t in enumerate(taus)}
def tv(t,k): return t[k]
PG=[]
for a in ['m','mp','u','t1','t2','t3']:
    for pol in (0,1):
        for b in (2,1,0):
            if a=={2:'m',1:'mp',0:'u'}[b]: continue
            PG.append(('nj',a,pol,b,3))
for (i,k) in [(0,1),(0,2),(1,2)]:
    for p1 in (0,1):
        for p2 in (0,1):
            for b in (2,1,0): PG.append(('tt',(i,p1),(k,p2),b,3))
for i in range(3):
    for b in (2,1,0): PG.append(('ct',i,0,b,1))
def ctrlval(a,pol,tau,x):
    if a=='m': v=(x>>2)&1
    elif a=='mp': v=(x>>1)&1
    elif a=='u': v=x&1
    else: v=tau[int(a[1])-1]
    return v^pol
def step(state,g):
    cs,tr=state
    cs=list(cs); tr=list(tr)
    kind=g[0]
    if kind=='nj':
        _,a,pol,b,_c=g
        for i,(tau,y,C,P1,P2) in enumerate(chains):
            if ctrlval(a,pol,tau,cs[i]): cs[i]^=(1<<b)
    elif kind=='tt':
        _,(i1,p1),(i2,p2),b,_c=g
        for i,(tau,y,C,P1,P2) in enumerate(chains):
            if (tau[i1]^p1) and (tau[i2]^p2): cs[i]^=(1<<b)
        for bi,t in enumerate(taus):
            if (t[i1]^p1) and (t[i2]^p2): tr[bi]^=(1<<b)
    else:
        _,i1,_,b,_c=g
        for i,(tau,y,C,P1,P2) in enumerate(chains):
            if tau[i1]: cs[i]^=(1<<b)
        for bi,t in enumerate(taus):
            if t[i1]: tr[bi]^=(1<<b)
    return (tuple(cs),tuple(tr))
def goalcheck(state,bmaps):
    cs,tr=state
    S=None
    for i,(tau,y,C,P1,P2) in enumerate(chains):
        bm=bmaps[bidx[tau]]
        c=bm[cs[i]]; l1=bm[P1^tr[bidx[tau]]]; l2=bm[P2^tr[bidx[tau]]]
        s={c^l1,c^l2}
        S=s if S is None else S&s
        if not S: return None
    return S
start=(tuple(C for tau,y,C,P1,P2 in chains),tuple([0]*6))
MAXC=int(sys.argv[1])
# BFS over prefixes once (independent of alignment), then test each alignment
dist={start:0}; pq=[(0,0,start)]; parent={start:None}; n=0
while pq:
    d,_,st=heapq.heappop(pq)
    if dist[st]<d: continue
    for g in PG:
        nd=d+g[-1]
        if nd>MAXC: continue
        ns=step(st,g)
        if dist.get(ns,1e9)>nd:
            dist[ns]=nd; parent[ns]=(st,g); n+=1; heapq.heappush(pq,(nd,n,ns))
print('prefix states',len(dist))
bms=list(uniq.items())
best=[]
for st,d in dist.items():
    for k,seq in bms:
        r=goalcheck(st,k)
        if r: best.append((d,st,seq,r))
best.sort(key=lambda b:b[0])
print(len(best))
for d,st,seq,r in best[:10]:
    path=[];x=st
    while parent[x] is not None: x,g=parent[x]; path.append(g)
    print(d,path[::-1],seq,r)

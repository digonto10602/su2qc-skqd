import numpy as np, itertools, sys, heapq, time
from endlib import ctrlU, Hm, X
D=16; n=4
# bits: 0=aL 1=bL 2=aR 3=f
def st(aL,bL,aR,f): return aL|(bL<<1)|(aR<<2)|(f<<3)
h=np.zeros((D,D))
def cp(u,v,w): h[u,v]=h[v,u]=w
cp(st(0,0,0,1),st(0,1,1,1),1.0)       # odd P1
cp(st(0,1,0,1),st(1,0,0,1),2.0)       # odd P2
cp(st(0,0,1,0),st(0,1,0,0),3.0)       # even A-W
cp(st(1,0,0,0),st(0,1,0,0),3.0)       # even B-W   (sign irrelevant for structure? use +)
SIGN = float(sys.argv[2]) if len(sys.argv)>2 else 1.0
h[st(1,0,0,0),st(0,1,0,0)]*=SIGN; h[st(0,1,0,0),st(1,0,0,0)]*=SIGN
gates=[]
for c in range(n):
    for t in range(n):
        if c!=t:
            gates.append((('cx',c,t),1,ctrlU([(c,1)],t,X)))
            gates.append((('ch',c,t),1,ctrlU([(c,1)],t,Hm)))
            gates.append((('nch',c,t),1,ctrlU([(c,0)],t,Hm)))
CCXC=float(sys.argv[1]) if len(sys.argv)>1 else 6
for t in range(n):
    for c1,c2 in itertools.combinations([q for q in range(n) if q!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gates.append((('ccx',c1,p1,c2,p2,t),CCXC,ctrlU([(c1,p1),(c2,p2)],t,X)))
for t in range(n): gates.append((('h',t),0,ctrlU([],t,Hm)))
for t in range(n):
    for c1,c2 in itertools.combinations([q for q in range(n) if q!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gates.append((('cch',c1,p1,c2,p2,t),CCXC,ctrlU([(c1,p1),(c2,p2)],t,Hm)))
GD={nm:G for nm,_,G in gates}
def check(F):
    G=F@h@F.T
    nz=np.argwhere(np.triu(np.abs(G)>1e-6))
    piv=None
    for a,c in nz:
        d=a^c
        if bin(d).count('1')!=1: return None
        if piv is None: piv=d
        elif d!=piv: return None
    deg=(np.abs(G)>1e-6).sum(1)
    if deg.max()>1: return None
    return piv, [(int(a),int(c),round(G[a,c],4)) for a,c in nz]
pq=[(0,0,[],0)]; seen=set(); cnt=0; t0=time.time(); found=0
MAXC=float(sys.argv[3]) if len(sys.argv)>3 else 10
while pq:
    c,_,seq,nh=heapq.heappop(pq)
    F=np.eye(D)
    for nm in seq: F=GD[nm]@F
    r=check(F)
    if r:
        print('FOUND',c,seq,r,flush=True); found+=1
        if found>=6: break
        continue
    for nm,gc,G in gates:
        if seq and seq[-1]==nm: continue
        nh2=nh+(nm[0] in ('h','ch','nch','cch'))
        if nh2>1: continue
        c2=c+gc
        if c2>MAXC: continue
        F2=G@F; k=hash(np.round(F2,4).tobytes())
        if k in seen: continue
        seen.add(k); cnt+=1
        heapq.heappush(pq,(c2,cnt,seq+[nm],nh2))
    if len(seen)>3000000: print('limit'); break
print('done',time.time()-t0,len(seen))

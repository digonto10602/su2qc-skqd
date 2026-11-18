import numpy as np, itertools, sys, heapq, time
from endlib import ctrlU, Hm, X
D=16; n=4
# bits: 0=t1L 1=t2L 2=t1R 3=t2R
def st(a,b,c,d): return a|(b<<1)|(c<<2)|(d<<3)
e=np.eye(D)
A=e[st(0,0,1,1)]; W=e[st(1,0,1,0)]; B=e[st(1,1,0,0)]
P1=(e[st(0,0,1,0)], e[st(1,0,1,1)]); P2=(e[st(1,0,0,0)], e[st(1,1,1,0)])
bright=(A+B)/np.sqrt(2)
VEC=np.stack([bright, W, P1[0],P1[1],P2[0],P2[1]],1)
gates=[]
CCXC=float(sys.argv[1]) if len(sys.argv)>1 else 6
CCHC=float(sys.argv[2]) if len(sys.argv)>2 else 6
for c in range(n):
    for t in range(n):
        if c!=t:
            gates.append((('cx',c,t),1,ctrlU([(c,1)],t,X)))
            gates.append((('ch',c,1,t),1,ctrlU([(c,1)],t,Hm)))
            gates.append((('ch',c,0,t),1,ctrlU([(c,0)],t,Hm)))
for t in range(n):
    for c1,c2 in itertools.combinations([q for q in range(n) if q!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gates.append((('ccx',c1,p1,c2,p2,t),CCXC,ctrlU([(c1,p1),(c2,p2)],t,X)))
                gates.append((('cch',c1,p1,c2,p2,t),CCHC,ctrlU([(c1,p1),(c2,p2)],t,Hm)))
for t in range(n): gates.append((('h',t),0,ctrlU([],t,Hm)))
GD={nm:G for nm,_,G in gates}
def basis(v):
    nz=np.nonzero(np.abs(v)>1e-6)[0]
    return int(nz[0]) if len(nz)==1 else None
def check(M):
    idx=[basis(M[:,k]) for k in range(M.shape[1])]
    if None in idx: return None
    b,w,p1a,p1b,p2a,p2b=idx
    d=[b^w, p1a^p1b, p2a^p2b]
    if len(set(d))==1 and bin(d[0]).count('1')==1: return d[0], idx
    return None
def score(M):
    # heuristic: number of non-basis + hamming
    s=0
    idx=[basis(M[:,k]) for k in range(M.shape[1])]
    for k,i in enumerate(idx):
        if i is None: s+=2
    return s
MAXC=float(sys.argv[3]) if len(sys.argv)>3 else 14
MAXH=int(sys.argv[4]) if len(sys.argv)>4 else 2
pq=[(0,0,[],0)]; seen=set(); cnt=0; t0=time.time(); found=0
while pq:
    c,_,seq,nh=heapq.heappop(pq)
    M=VEC.copy()
    for nm in seq: M=GD[nm]@M
    r=check(M)
    if r:
        print('FOUND',c,seq,r,flush=True); found+=1
        if found>=8: break
        continue
    for nm,gc,G in gates:
        if seq and seq[-1]==nm: continue
        nh2=nh+(nm[0] in ('h','ch','cch'))
        if nh2>MAXH: continue
        c2=c+gc
        if c2>MAXC: continue
        M2=G@M; k=hash(np.round(M2,4).tobytes())
        if k in seen: continue
        seen.add(k); cnt+=1
        heapq.heappush(pq,(c2,cnt,seq+[nm],nh2))
    if len(seen)>4000000: print('limit'); break
print('done',time.time()-t0,len(seen))

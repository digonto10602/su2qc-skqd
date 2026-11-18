import itertools, collections, sys
# local wires: 0=X0 1=mp 2=m 3=qj ; point = int with bit i = wire i
def P(s): # s like '1100' in order X0 mp m qj
    return sum(int(c)<<i for i,c in enumerate(s))
bc=P('1100'); bm=P('1111'); dc=P('0100')
qj1=[p for p in range(16) if p>>3&1]
inert=frozenset([p for p in qj1 if p!=bm]+[dc])
empt=frozenset([p for p in range(16) if not p>>3&1 and p not in (bc,dc)])
gens=[]
for a in range(4):
    for b in range(4):
        if a!=b: gens.append((('cx',a,b),1,lambda p,a=a,b=b: p^(((p>>a)&1)<<b)))
for t in range(4):
    for c1,c2 in itertools.combinations([q for q in range(4) if q!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gens.append((('tof',c1,p1,c2,p2,t),3,lambda p,c1=c1,c2=c2,t=t,p1=p1,p2=p2: p^((((p>>c1)&1)==p1 and ((p>>c2)&1)==p2)<<t)))
def goal(b1,b2,E):
    d=b1^b2
    if bin(d).count('1')!=1: return None
    t=d.bit_length()-1
    for w in range(4):
        if w==t: continue
        v=(b1>>w)&1
        if (b2>>w)&1!=v: continue
        if all(((e>>w)&1)==v for e in E): return (w,v,t)
    return None
start=(bc,bm,empt)
best={start:(0,[])}
frontier=[start]
MAXC=int(sys.argv[1]) if len(sys.argv)>1 else 6
# uniform-cost search
import heapq
pq=[(0,0,start,())]; cnt=0; seen={}
found=[]
while pq:
    c,_,s,path=heapq.heappop(pq)
    if s in seen and seen[s]<=c: continue
    seen[s]=c
    g=goal(*s)
    if g: found.append((c,path,g)); 
    if len(found)>=20: break
    for name,cost,f in gens:
        if c+cost>MAXC: continue
        ns=(f(s[0]),f(s[1]),frozenset(f(e) for e in s[2]))
        if ns in seen and seen[ns]<=c+cost: continue
        cnt+=1
        heapq.heappush(pq,(c+cost,cnt,ns,path+(name,)))
for f in found[:20]: print(f)
print('explored',len(seen))

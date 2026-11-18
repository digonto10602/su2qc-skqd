# BFS over CX/CCX/X perms on 4 bits (w,m,mp,qj)=bits 0..3 from strong config after 3 CH
import itertools, heapq
def lab(s): return int(s[0])|int(s[1])<<1|int(s[2])<<2|int(s[3])<<3
rot={lab('0000'),lab('0101')}
occ={lab('1000')}|{l for l in range(16) if l>>3&1}-{lab('0101')}
emp=set(range(16))-rot-occ
gates=[]
for c,t in itertools.permutations(range(4),2): gates.append((1,('cx',c,t)))
for a,b,t in itertools.permutations(range(4),3):
    if a<b:
        for na in (0,1):
            for nb in (0,1): gates.append((3,('rccx',a,b,t,na,nb)))
def ap(g,l):
    if g[0]=='cx':
        _,c,t=g; return l^(((l>>c)&1)<<t)
    _,a,b,t,na,nb=g
    if ((l>>a)&1)^na and ((l>>b)&1)^nb: return l^(1<<t)
    return l
def good(r,o):
    r0,r1=r; d=r0^r1
    if bin(d).count('1')!=1: return None
    t=d.bit_length()-1
    for bb in range(4):
        if bb==t: continue
        v=(r0>>bb)&1
        sel=[l for l in range(16) if (l>>bb)&1==v]
        if all(l not in o for l in sel): return (t,bb,v)
    return None
start=(tuple(sorted(rot)),frozenset(occ))
pq=[(0,0,start[0],start[1],())]; seen={}
cnt=0
while pq:
    c,_,r,o,path=heapq.heappop(pq)
    key=(r,o)
    if key in seen: continue
    seen[key]=c
    g=good(r,o)
    if g: print(c,path,g); cnt+=1
    if cnt>5 or c>9: break
    for gc,gt in gates:
        r2=tuple(sorted(ap(gt,l) for l in r)); o2=frozenset(ap(gt,l) for l in o)
        if (r2,o2) not in seen: heapq.heappush(pq,(c+gc,id(gt)+len(pq)*0,r2,o2,path+(gt,)))

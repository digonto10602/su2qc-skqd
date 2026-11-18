import itertools, heapq
def lab(s): return int(s[0])|int(s[1])<<1|int(s[2])<<2|int(s[3])<<3
rot=(lab('0000'),lab('0101'))
occ=frozenset({lab('1000')}|{l for l in range(16) if l>>3&1}-{lab('0101')})
gates=[]
for c,t in itertools.permutations(range(4),2): gates.append((1,('cx',c,t)))
for q in range(4): gates.append((0,('x',q)))
for a,b,t in itertools.permutations(range(4),3):
    if a<b:
        for na in (0,1):
            for nb in (0,1): gates.append((3,('rccx',a,b,t,na,nb)))
def ap(g,l):
    if g[0]=='x': return l^(1<<g[1])
    if g[0]=='cx':
        _,c,t=g; return l^(((l>>c)&1)<<t)
    _,a,b,t,na,nb=g
    if ((l>>a)&1)^na and ((l>>b)&1)^nb: return l^(1<<t)
    return l
def good(r,o):
    r0,r1=r; d=r0^r1
    if bin(d).count('1')!=1: return None
    t=d.bit_length()-1; res=[]
    for k in (1,2):
        for bits in itertools.combinations([q for q in range(4) if q!=t],k):
            sel=[l for l in range(16) if all((l>>q)&1==(r0>>q)&1 for q in bits)]
            if all((l in r) or (l not in o and (l^d) not in o) for l in sel): return (t,bits)
    return None
pq=[(0,0,rot,occ,())]; seen=set(); found=0; tick=0
while pq and found<8:
    c,_,r,o,path=heapq.heappop(pq)
    if (r,o) in seen: continue
    seen.add((r,o))
    g=good(r,o)
    if g: print(c,path,g); found+=1; continue
    if c>=8 or len(path)>=6: continue
    for gc,gt in gates:
        tick+=1
        r2=(ap(gt,r[0]),ap(gt,r[1])); o2=frozenset(ap(gt,l) for l in o)
        if (r2,o2) not in seen: heapq.heappush(pq,(c+gc,tick,r2,o2,path+(gt,)))
print('seen',len(seen))

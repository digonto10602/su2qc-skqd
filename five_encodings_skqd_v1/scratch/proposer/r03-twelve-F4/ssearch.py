import itertools, sys, time
occ=['0000000110', '0000001110', '0000011110', '0000101110', '0000111110', '0010000010', '0010001010', '0010011010', '0010101010', '0010111010', '1000000110', '1000001110', '1000011110', '1000101110', '1000111110', '1010000010', '1010001010', '1010011010', '1010101010', '1010111010']
def toint(b): return sum(int(c)<<i for i,c in enumerate(b))
O=[toint(b) for b in occ]
b0=toint('0010000010'); b1=toint('0010011010')
others=[s for s in O if s not in (b0,b1)]
W=[0,2,4,5,6,7,9]
gates=[]
for c in W:
    for t in W:
        if c!=t: gates.append((1,('cx',c,t)))
for t in W:
    for c1,c2 in itertools.combinations([w for w in W if w!=t],2):
        for p1 in (0,1):
            for p2 in (0,1):
                gates.append((3,('rccx',c1,p1,c2,p2,t)))
def ap(g,s):
    if g[0]=='cx':
        _,c,t=g; return s ^ (((s>>c)&1)<<t)
    _,c1,p1,c2,p2,t=g
    return s ^ ((((s>>c1)&1)^p1) & (((s>>c2)&1)^p2))<<t
CTRL=[0,2,4,5,6,7,9]
def goal(st):
    a,b=st[0],st[1]; d=a^b
    if d&(d-1): return None
    p=d.bit_length()-1
    oth=st[2:]
    res=[]
    for c in CTRL:
        if c==p: continue
        v=(a>>c)&1
        if all(((s>>c)&1)!=v for s in oth): res.append(('1',c,v,p))
    if res: return res
    for c1,c2 in itertools.combinations([c for c in CTRL if c!=p],2):
        v1=(a>>c1)&1; v2=(a>>c2)&1
        if all(not(((s>>c1)&1)==v1 and ((s>>c2)&1)==v2) for s in oth): res.append(('2',c1,v1,c2,v2,p))
    return res or None
start=[b0,b1]+others
found=[]
maxc=int(sys.argv[1])
t0=time.time()
def dfs(st,seq,cost):
    r=goal(st)
    if r:
        found.append((cost,seq,r[:3]));
    for gc,g in gates:
        if cost+gc>maxc: continue
        if seq and seq[-1]==g: continue
        dfs([ap(g,s) for s in st],seq+[g],cost+gc)
dfs(start,[],0)
found.sort(key=lambda f:(f[0], f[2][0][0]))
seen=0
for f in found:
    if f[2][0][0]=='1' or f[0]<=3:
        print(f); seen+=1
        if seen>40: break
print('n',len(found), time.time()-t0)

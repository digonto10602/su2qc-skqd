import itertools, sys, time
import numpy as np
occ=['0000000110', '0000001110', '0000011110', '0000101110', '0000111110', '0010000010', '0010001010', '0010011010', '0010101010', '0010111010', '1000000110', '1000001110', '1000011110', '1000101110', '1000111110', '1010000010', '1010001010', '1010011010', '1010101010', '1010111010']
def toint(b): return sum(int(c)<<i for i,c in enumerate(b))
b0=toint('0010000010'); b1=toint('0010011010')
O=[toint(b) for b in occ]
others=[s for s in O if s not in (b0,b1)]
W=[0,2,4,5,6,7,9]
start=np.array([b0,b1]+others,dtype=np.int64)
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
CTRL=W
pairs=list(itertools.combinations(CTRL,2))
def goal(st):
    a,b=int(st[0]),int(st[1]); d=a^b
    if d&(d-1): return None
    p=d.bit_length()-1
    oth=st[2:]
    B={c:(oth>>c)&1 for c in CTRL}
    res=[]
    for c in CTRL:
        if c==p: continue
        v=(a>>c)&1
        if not np.any(B[c]==v): res.append(('1',c,v,p))
    for c1,c2 in pairs:
        if p in (c1,c2): continue
        v1=(a>>c1)&1; v2=(a>>c2)&1
        if not np.any((B[c1]==v1)&(B[c2]==v2)): res.append(('2',c1,v1,c2,v2,p))
    return res or None
found=[]
maxc=int(sys.argv[1]); maxr=int(sys.argv[2]); maxx=int(sys.argv[3])
t0=time.time()
def dfs(st,seq,cost,nr):
    if sum(1 for g in seq if g[0]=="cx")>maxx: return
    if nr>0:
        r=goal(st)
        if r: found.append((cost,seq,r[:4])); return
    for gc,g in gates:
        if cost+gc>maxc: continue
        isr = g[0]=='rccx'
        if isr and nr>=maxr: continue
        if seq and seq[-1]==g: continue
        # need at least one rccx: if remaining budget can't fit an rccx and none yet, skip cx
        if nr==0 and not isr and cost+gc+3>maxc: continue
        dfs(ap(g,st),seq+[g],cost+gc,nr+(1 if isr else 0))
dfs(start,[],0,0)
found.sort(key=lambda f:(f[0]+ (2 if f[2][0][0]=='2' else 0)))
for f in found[:30]: print(f)
print('n',len(found), time.time()-t0)

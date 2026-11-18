import itertools, numpy as np, sys
lines = open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
C0 = np.array([toint(l.split()[0]) for l in lines]); B0 = np.array([toint(l.split()[1]) for l in lines])
names=['x0','x1','y0','y1','qmp','qm','qj']
def dim(vals):
    rows=[]
    for m in vals:
        m=int(m)
        for r in rows: m=min(m,m^r)
        if m: rows.append(m)
    return len(rows)
ops=[]
for t in range(7):
    for c1,c2 in itertools.combinations([i for i in range(7) if i!=t],2):
        for v1 in (0,1):
            for v2 in (0,1):
                ops.append((t,c1,v1,c2,v2))
def app(X, op):
    t,c1,v1,c2,v2 = op
    m = (((X>>c1)&1)==v1) & (((X>>c2)&1)==v2)
    return X ^ (m.astype(np.int64)<<t)
maxd = int(sys.argv[2])
sols=[]
def rec(C,B,depth,seq):
    d = C^B
    k = dim(d^d[0])
    if k==0:
        sols.append(list(seq)); return
    if depth==maxd or k>maxd-depth: return
    for op in ops:
        C2=app(C,op); B2=app(B,op); d2=C2^B2
        if dim(d2^d2[0]) >= k: continue
        seq.append(op); rec(C2,B2,depth+1,seq); seq.pop()
rec(C0,B0,0,[])
print(len(sols))
def fmt(op):
    t,c1,v1,c2,v2=op
    return f"{names[t]}^={'' if v1 else '~'}{names[c1]}&{'' if v2 else '~'}{names[c2]}"
for s in sols[:40]:
    print([fmt(o) for o in s])

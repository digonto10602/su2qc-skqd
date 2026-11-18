import numpy as np, itertools
# chains: name, c (w0..w5), b (w0..w5), free bits of b (landing), free bits of c
D = [
 ('#1','110000','000111',[5],[]),
 ('#2','111000','001101',[5],[]),
 ('S','011100','001001',[4,5],[0]),
 ('#4','100100','110000',[4],[]),
 ('n2a','100000','010110',[0],[]),
 ('n2b','101000','011100',[0],[]),
 ('#5','101100','011000',[4],[]),
 ('#3','001100','011001',[4],[]),
 ('n2c','001000','011111',[0],[]),
 ('n2d','000000','010101',[0],[]),
 ('#6','000100','110001',[4],[]),
 ('#7','011000','001111',[5],[]),
 ('#8','010000','000101',[5],[]),
]
v=lambda s: np.array([int(ch) for ch in s],dtype=np.uint8)
def gf2_solve(A, y):
    # solve A x = y over GF2; return particular solution and nullspace basis or None
    A=A.copy()%2; y=y.copy()%2
    m,n=A.shape
    M=np.concatenate([A,y[:,None]],axis=1)
    piv=[];r=0
    for col in range(n):
        rows=[i for i in range(r,m) if M[i,col]]
        if not rows: continue
        M[[r,rows[0]]]=M[[rows[0],r]]
        for i in range(m):
            if i!=r and M[i,col]: M[i]^=M[r]
        piv.append(col); r+=1
    if any(M[i,n] for i in range(r,m)): return None
    x=np.zeros(n,dtype=np.uint8)
    for i,col in enumerate(piv): x[col]=M[i,n]
    free=[c for c in range(n) if c not in piv]
    null=[]
    for f in free:
        z=np.zeros(n,dtype=np.uint8); z[f]=1
        for i,col in enumerate(piv): z[col]=M[i,f]
        null.append(z)
    return x,null
def rank2(M):
    M=M.copy()%2; r=0
    for col in range(M.shape[1]):
        rows=[i for i in range(r,M.shape[0]) if M[i,col]]
        if not rows: continue
        M[[r,rows[0]]]=M[[rows[0],r]]
        for i in range(M.shape[0]):
            if i!=r and M[i,col]: M[i]^=M[r]
        r+=1
    return r
opts=[]
for name,c,b,fb,fc in D:
    o=[]
    for bits in itertools.product([0,1],repeat=len(fb)+len(fc)):
        bb=v(b).copy(); cc=v(c).copy()
        for k,f in enumerate(fb): bb[f]^=bits[k]
        for k,f in enumerate(fc): cc[f]^=bits[len(fb)+k]
        o.append((bb,cc,bits))
    opts.append(o)
best=None
from collections import Counter
cnt=Counter()
for choice in itertools.product(*[range(len(o)) for o in opts]):
    B=np.array([opts[i][ch][0] for i,ch in enumerate(choice)]); C=np.array([opts[i][ch][1] for i,ch in enumerate(choice)])
    Dl=B^C
    A=np.concatenate([B,np.ones((len(B),1),dtype=np.uint8)],axis=1)
    sols=[]
    ok=True
    for t in range(6):
        s=gf2_solve(A,Dl[:,t])
        if s is None: ok=False;break
        sols.append(s)
    if not ok: continue
    # minimal rank of E over nullspace choices (small): enumerate
    nulls=[s[1] for s in sols]
    tot=sum(len(n) for n in nulls)
    bestr=99
    for combo in itertools.product(*[itertools.product([0,1],repeat=len(n)) for n in nulls]):
        E=[]
        for t in range(6):
            x=sols[t][0].copy()
            for k,bit in enumerate(combo[t]):
                if bit: x^=nulls[t][k]
            E.append(x[:6])
        E=np.array(E)
        r=rank2(E)
        if r<bestr: bestr=r; bE=E.copy()
    cnt[bestr]+=1
    if best is None or bestr<best[0]:
        best=(bestr,choice,bE); print('rank',bestr,choice); print(bE)
print(cnt)

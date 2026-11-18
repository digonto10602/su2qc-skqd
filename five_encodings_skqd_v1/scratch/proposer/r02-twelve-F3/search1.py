import itertools, numpy as np
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/chains.py').read())
# weak chains in new coords: list of (tau,y, C(3bit), P1, P2)
def v3(c): return (c[1]<<2)|(c[2]<<1)|c[3]   # (m,mp,u) as int m=bit2
weak=[]
for c,nb in chains:
    if len(nb)!=2: continue
    nc=newc(c); tau=nc[4:]
    weak.append((tau, nc[3], v3(nc), v3(newc(nb[0][0])), v3(newc(nb[1][0]))))
for w in weak: print(w)
par=lambda x: bin(x).count('1')&1
# conditions: affine functionals on tau (nonconstant): (mask,neg)
conds=[(mk,ng) for mk in range(1,8) for ng in (0,1)]
def cval(cd,tau):
    mk,ng=cd; return par(mk & ((tau[0]<<2)|(tau[1]<<1)|tau[2]))^ng
trans=[(f,v) for f in range(1,8) for v in range(1,8) if par(f&v)==0]
gates=[(cd,f,v) for cd in conds for (f,v) in trans]
print(len(gates))
def apply(g,tau,x):
    cd,f,v=g
    if cval(cd,tau) and par(f&x): return x^v
    return x
def cost(g):
    cd,f,v=g
    return 3+2*(bin(cd[0]).count('1')-1)+2*(bin(f).count('1')-1)+2*(bin(v).count('1')-1)
res=[]
def check(seq):
    W=None
    out=[]
    for tau,y,C,P1,P2 in weak:
        c,p1,p2=C,P1,P2
        for g in seq:
            c=apply(g,tau,c);p1=apply(g,tau,p1);p2=apply(g,tau,p2)
        w=p1^p2
        if W is None: W=w
        elif w!=W: return None
        out.append((tau,y,c,p1,p2))
    return W,out
for n in (1,2):
    for seq in itertools.product(gates,repeat=n):
        r=check(seq)
        if r: res.append((sum(cost(g) for g in seq),seq,r[0]))
res.sort()
print(len(res))
for r in res[:20]: print(r)

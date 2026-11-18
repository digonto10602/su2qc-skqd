import itertools
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
# all transvections conditioned on tau functionals (incl constant=uniform)
condsx=[(mk,pl) for mk in range(0,8) for pl in (0,1) if not (mk==0 and pl==0)]
T=[(cd,f,v) for cd in condsx for (f,v) in trans]
def cv(cd,tau):
    mk,pl=cd; return par(mk & ((tau[0]<<2)|(tau[1]<<1)|tau[2]))^pl
def ap(g,tau,x):
    cd,f,v=g
    return x^v if (cv(cd,tau) and par(f&x)) else x
def gcost(g):
    cd,f,v=g
    c=2*(bin(f).count('1')-1)+2*(bin(v).count('1')-1)
    if cd==(0,1): return 1+c
    return 3+2*(bin(cd[0]).count('1')-1)+c
weak.sort()
taus=sorted(set(w[0] for w in weak))
# y0 chain per block after c1 shift: offsets = leaves of y0 (center at 000)
O={}
for tau,y,C,P1,P2 in weak:
    if y==0: O[tau]=(P1,P2)
# alignment: sequences of up to 3 transvections (cond incl uniform) making L_t(Delta) common
res=[]
for n in (2,3):
    for seq in itertools.product(T,repeat=n):
        if sum(1 for g in seq if g[0]!=(0,1))>2: continue
        Ws=set(); off={}
        for tau in taus:
            a,b=O[tau]
            for g in seq: a=ap(g,tau,a); b=ap(g,tau,b)
            Ws.add(a^b); off[tau]=(a,b)
        if len(Ws)!=1: continue
        W=Ws.pop()
        # needed shift per block mod W: choose U; shift s_t with off[t] xor s_t = {U,U^W}; s_t in {a^U, b^U}
        # check affine in (t1,t2,t3) mod W with minimal rank
        best=None
        for U in range(8):
            opts=[(tau,{(off[tau][0]^U),(off[tau][1]^U)}) for tau in taus]
            for s0 in range(8):
                for c1 in range(8):
                    for c2 in range(8):
                        for c3 in range(8):
                            ok=True
                            for tau,o in opts:
                                s=s0^(c1 if tau[0] else 0)^(c2 if tau[1] else 0)^(c3 if tau[2] else 0)
                                if s not in o: ok=False;break
                            if ok:
                                cols=[c for c in (c1,c2,c3)]
                                # rank
                                basis=[]
                                for c in cols:
                                    for bb in basis: c=min(c,c^bb)
                                    if c: basis.append(c)
                                r=len(basis)
                                if best is None or r<best[0]: best=(r,U,s0,(c1,c2,c3))
        if best:
            res.append((best[0],sum(gcost(g) for g in seq),seq,W,best))
res.sort(key=lambda r:(r[0]*3+r[1]))
print(len(res))
for r in res[:15]: print(r)

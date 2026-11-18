exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
import itertools
# elementary conditioned gates plus free uniform CX (cond constant 1)
el=[g for g in gates if bin(g[1]).count('1')==1 and bin(g[2]).count('1')==1 and bin(g[0][0]).count('1')<=2]
uni=[((0,1),f,v) for (f,v) in trans if bin(f).count('1')==1 and bin(v).count('1')==1]
def cval(cd,tau):
    mk,ng=cd; return par(mk & ((tau[0]<<2)|(tau[1]<<1)|tau[2]))^ng
lib=el+uni
print(len(el),len(uni))
def check(seq):
    W=None
    for tau,y,C,P1,P2 in weak:
        p1,p2=P1,P2
        for g in seq:
            p1=apply(g,tau,p1);p2=apply(g,tau,p2)
        w=p1^p2
        if W is None: W=w
        elif w!=W: return None
    return W
best=[]
for n in (3,4):
    for seq in itertools.product(lib,repeat=n):
        nt=sum(1 for g in seq if g[0]!=(0,1))
        if nt>3: continue
        r=check(seq)
        if r:
            c=sum(cost(g) if g[0]!=(0,1) else 1 for g in seq)
            best.append((c,nt,seq,r))
    best.sort(); print(n,len(best)); 
    for b in best[:10]: print(b)

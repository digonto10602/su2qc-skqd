import itertools, numpy as np
from common import *
from chains import get_chains
from v2lib import emitP
from qiskit.quantum_info import Operator
c=ctxs()[1]; weak,strong=get_chains(c)
chains=[[w[0],w[1],w[2]] for w in weak]+[list(strong[0])+list(strong[1])]
codes=sorted({x for ch in chains for x in ch})
def perm_phase(mask):
    b=c.new_builder(); emitP(b,mask); U=Operator(b.circuit()).data
    out={}
    for s in codes:
        col=U[:,s]; k=int(np.argmax(abs(col))); out[s]=(k, int(round(np.angle(col[k])/(np.pi/2)))%4)
    return out
pp=perm_phase(0)
# quadratic monomials allowed: linear a_i (free), cz pairs (cost1, coef 2), cs pairs (cost 2, coef 1 or 3)
pairs=list(itertools.combinations(range(7),2))
res=[]
for mask in range(1,64):
    ph=perm_phase(mask)
    assert all(ph[s][0]==pp[s][0] for s in codes)
    # unknowns: a_i in Z4 (7), q_ij in Z4 (21) -> f(x)=sum a_i x_i + sum q_ij x_i x_j ; need f(Pc)+d(c) const per chain
    # brute force over q with small support (0,1 or 2 pairs), linear part solved by enumeration
    best=None
    X=np.array([[ (pp[s][0]>>w)&1 for w in range(7)] for s in codes])
    d=np.array([ph[s][1] for s in codes])
    ci={s:i for i,s in enumerate(codes)}
    lin=np.array(list(itertools.product(range(4),repeat=7)))  # 16384x7
    LX=(lin@X.T)%4   # 16384 x ncodes
    def ok(extra):
        V=(LX+d+extra)%4
        good=np.ones(len(lin),bool)
        for ch in chains:
            i0=ci[ch[0]]
            for s in ch[1:]:
                good&=V[:,ci[s]]==V[:,i0]
        return good.any()
    found=None
    for npairs in range(0,3):
        for sel in itertools.combinations(pairs,npairs):
            for coefs in itertools.product((1,2,3),repeat=npairs):
                extra=np.zeros(len(codes),int)
                for (i,j),q in zip(sel,coefs): extra=extra+q*X[:,i]*X[:,j]
                if ok(extra):
                    cost=sum(1 if q==2 else 2 for q in coefs)
                    if found is None or cost<found[0]: found=(cost,sel,coefs)
            if found and found[0]<=npairs: break
        if found: break
    nt=bin(mask).count('1')
    if found: res.append((6*nt-found[0]*2/2, mask, found)); print(mask, nt, found, flush=True)

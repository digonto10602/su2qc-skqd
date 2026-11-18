from common import *
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
S=[int(s) for s in c.states]; Hm=np.asarray(c.h); ix={s:i for i,s in enumerate(S)}
def apply_cx(code,a,t): return code^(((code>>a)&1)<<t)
seq=[(0,1),(3,2),(5,0),(0,3),(4,3)]
def P1(v):
    for a,t in seq: v=apply_cx(v,a,t)
    return v
def bits(v): return ''.join(str((v>>w)&1) for w in range(7))
print('wires 0 wx 1 Px 2 Py 3 wy 4 mp 5 m 6 j')
for (cc,l1,l2,h1,h2) in weak:
    a,b=P1(l1),P1(l2); q=(a^b).bit_length()-1
    lo,hi=(a,l1,h1),(b,l2,h2)
    if (a>>q)&1: lo,hi=hi,lo
    print('C',bits(P1(cc)),' leaves differ in wire',q,' q0-code',bits(lo[0]),' sign(q1/q0)', int(np.sign((hi[2]/lo[2]).real)))
A,B=strong[0]
print('A',bits(P1(A)),'B',bits(P1(B)))
for mcode in strong[1]:
    print(' M',bits(P1(mcode)), np.sign(Hm[ix[A],ix[mcode]].real), np.sign(Hm[ix[B],ix[mcode]].real))

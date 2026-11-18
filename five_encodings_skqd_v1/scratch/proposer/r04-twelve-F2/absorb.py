from full1 import *
from z8 import solve_mod8
out,A,a,b,ops,tr0=FIXED
tr,ph=run_classical(out,st)
fin=tr[-1]
bit=lambda x,w: (x>>w)&1
def absorb(fvals, mul=4, times=None):
    T=len(out)+1
    times=range(T) if times is None else times
    vp=[(t,w) for t in times for w in range(9)]
    Amat=np.array([[mul*bit(tr[t][i],w) for (t,w) in vp]+[1] for i in range(80)])%8
    k=solve_mod8(Amat,(4*np.array(fvals))%8)
    if k is None: return None
    return [(t,w,int(mul*k[j])%8) for j,(t,w) in enumerate(vp) if (mul*k[j])%8]
for name,f in [('qj*X1',bit(fin,QJ)*bit(fin,X1)),('qj*mp',bit(fin,QJ)*bit(fin,MP)),('qj*A2',bit(fin,QJ)*bit(fin,A2)),
               ('qj*Y1',bit(fin,QJ)*bit(fin,Y1)),('qj*A1',bit(fin,QJ)*bit(fin,A1)),('qj*X0',bit(fin,QJ)*bit(fin,X0)),('qj*Y0',bit(fin,QJ)*bit(fin,Y0))]:
    for mul in [4,2,1]:
        r=absorb(f,mul)
        print(name,mul,None if r is None else len(r), r if r and len(r)<8 else '')

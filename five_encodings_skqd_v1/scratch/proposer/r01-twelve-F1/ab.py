from common import *
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
def dab(a,b): return (1<<6)|(1<<a)|(1<<(2+b))|((b==1)<<5)|((a==1)<<4)
tab={dab(a,b):(a,b) for a in (0,1) for b in (0,1)}
print('wires x0 x1 y0 y1 mp m j')
for (cc,l1,l2,h1,h2) in weak:
    out=[]
    for l,h in ((l1,h1),(l2,h2)):
        out.append((tab.get(cc^l,'?'), bs(cc^l), np.sign(h.real)))
    print(bs(cc), label(cc), out)
A,B=strong[0]
for m in strong[1]:
    print('strong', label(m), tab.get(A^m,'?'), tab.get(B^m,'?'))

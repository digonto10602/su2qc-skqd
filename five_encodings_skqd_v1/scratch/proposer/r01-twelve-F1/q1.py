from common import *
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
def W(b):
    b.cx(0,1); b.cx(3,2); b.cx(5,0); b.cx(0,3); b.cx(4,3)
    a=b.alloc(1)[0]
    b.rccx(1,6,a); b.ch(a,5); b.rccx(1,6,a)   # rccx self-inverse? check
    b.rccx(2,6,a); b.ch(a,4); b.rccx(2,6,a)
    b.x(1); b.x(2); b.rccx(1,2,a); b.ch(a,0); b.rccx(1,2,a); b.x(1); b.x(2)
    b.free([a])
print('wires: 0 wx,1 Px,2 Py,3 wy,4 mp,5 m,6 j,7 anc')
G,U,n=frame(c,W)

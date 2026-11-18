from common import *
from core1 import emitP
def flagops(b):
    a=b.alloc(1)[0]
    for w in (1,3,5): b.x(w)
    b.mcx([1,2,3,5],a); b.ch(a,0); b.ccx(6,a,0); b.mcx([1,2,3,5],a)
    for w in (1,3,5): b.x(w)
    b.x(1); b.mcx([6,1,3],4); b.x(1)
    b.free([a])
def W(b):
    emitP(b); b.ch(6,4); flagops(b)
if __name__=="__main__":
    c=ctxs()[1]
    G,U,n=frame(c,W,show_it=False)
    D=2**n
    t={}
    for a in range(D):
        for bb in range(a+1,D):
            if abs(G[a,bb])>1e-9:
                assert a^bb==64, (bs(a,n),bs(bb,n))
                t[a&63]=G[a,bb].real
    # occupancy: images of physical states (full support)
    S=np.asarray(c.states)
    occ=set()
    for s in S:
        v=U[:,s]; occ|=set(np.nonzero(abs(v)>1e-9)[0].tolist())
    assert max(occ)<128
    cls={}
    for s in range(64):
        o=(s in occ, (s|64) in occ)
        cls[s]= 'A' if s in t else ('0' if any(o) else '*')
    print(''.join(cls[s] for s in range(64)), sum(v=='*' for v in cls.values()))
    print(t)

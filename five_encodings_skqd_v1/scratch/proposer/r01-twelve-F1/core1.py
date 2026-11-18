from common import *
P=[('cx', (6, 0)), ('cx', (0, 1)), ('ccx', (0, 1, 6, 1, 4)), ('cx', (4, 3)), ('ccx', (4, 0, 6, 1, 2)), ('ccx', (0, 1, 6, 0, 5)), ('cx', (2, 3)), ('cx', (5, 2)), ('ccx', (0, 1, 1, 0, 5)), ('ccx', (2, 0, 6, 1, 0)), ('ccx', (3, 1, 4, 1, 0))]
def emitP(b, inv=False):
    for k,args in (reversed(P) if inv else P):
        if k=='cx': b.cx(*args)
        else:
            a,pa,c,pc,t=args
            if not pa: b.x(a)
            if not pc: b.x(c)
            b.ccx(a,c,t)
            if not pa: b.x(a)
            if not pc: b.x(c)
def flagH(b):
    # H on wire0 when wires1,2,3,5 = 0,1,0,0  (use mcx into ancilla)
    a=b.alloc(1)[0]
    for w in (1,3,5): b.x(w)
    b.mcx([1,2,3,5],a); b.ch(a,0); b.mcx([1,2,3,5],a)
    for w in (1,3,5): b.x(w)
    b.free([a])
def W(b):
    emitP(b); b.ch(6,4); flagH(b)
if __name__=="__main__":
    c=ctxs()[1]
    G,U,n=frame(c,W,show_it=False)
    D=2**n
    bad=0
    t={}
    for a in range(D):
        for bb in range(D):
            if a<bb and abs(G[a,bb])>1e-9:
                if a^bb!=64: bad+=1; print('nonpair',bs(a,n),bs(bb,n),G[a,bb])
                else: t[a&63]=G[a,bb]
    print('bad',bad); 
    for s,v in sorted(t.items()): print(bs(s,7)[:6], np.round(v,6))
    print('diag', np.max(abs(np.diag(G))))

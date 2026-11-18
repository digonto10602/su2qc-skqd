import numpy as np, itertools
from sim import Sim
def rccx_low(c1,c2,t):
    return [('h',t),('t',t),('cx',c2,t),('tdg',t),('cx',c1,t),('t',t),('cx',c2,t),('tdg',t),('h',t)]
def rc3x_low(q0,q1,q2,t):
    return [("h", t), ("t", t), ("cx", q2, t), ("tdg", t), ("h", t), ("cx", q0, t), ("t", t), ("cx", q1, t),
            ("tdg", t), ("cx", q0, t), ("t", t), ("cx", q1, t), ("tdg", t), ("h", t), ("t", t), ("cx", q2, t),
            ("tdg", t), ("h", t)]
FL={'t':'tdg','tdg':'t'}
def negate(seq, negs, t):
    """insert X_t after every cx whose control is in negs, then push X_t rightwards; returns seq (+ trailing z)"""
    out=[]; pend=0  # pending X on t (moving right)
    for g in seq:
        if pend:
            if g[0] in FL and g[1]==t: g=(FL[g[0]],t)
            elif g[0]=='h' and g[1]==t: out.append(g); pend=0; out_z=True; out.append(('z',t)); continue
        out.append(g)
        if g[0]=='cx' and g[2]==t and g[1] in negs: pend^=1
    if pend: out.append(('x',t))
    # move the z's created after h: they sit right after an h; leave them (diagonal)
    return out
def check(seq_neg, ref):
    n=4; st=list(range(16))
    A=Sim(n,st).run(seq_neg).mat(); B=Sim(n,st).run(ref).mat()
    k=np.argmax(abs(B[:,0])); ph=A[k,0]/B[k,0]
    return np.abs(A-ph*B).max()
if __name__=='__main__':
    for n1,n2 in itertools.product((0,1),repeat=2):
        negs=[c for c,n in ((0,n1),(1,n2)) if n]
        ref=[('x',c) for c in negs]+rccx_low(0,1,3)+[('x',c) for c in negs]
        s=negate(rccx_low(0,1,3),negs,3)
        print('rccx',n1,n2,check(s,ref),s)
    for n0,n1 in itertools.product((0,1),repeat=2):
        negs=[c for c,n in ((0,n0),(1,n1)) if n]
        ref=[('x',c) for c in negs]+rc3x_low(0,1,2,3)+[('x',c) for c in negs]
        s=negate(rc3x_low(0,1,2,3),negs,3)
        print('rc3x',n0,n1,check(s,ref),s)

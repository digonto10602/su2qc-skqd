import numpy as np, itertools
from common import *
SQ=1/np.sqrt(2)
Hm=np.array([[1,1],[1,-1]])*SQ; Xm=np.array([[0,1],[1,0]])
class Sim:
    def __init__(s, N, cols):
        s.N=N; s.V=cols.astype(complex)   # D x k
        s.idx=np.arange(2**N)
    def bit(s,w): return (s.idx>>w)&1
    def u1(s, ctrls, t, U):
        V=s.V; idx=s.idx
        m = np.ones(len(idx),bool)
        for c,p in ctrls: m &= (s.bit(c)==p)
        a0 = V[idx & ~(1<<t)]; a1 = V[idx | (1<<t)]
        bt = s.bit(t)[:,None]
        new = np.where(bt==0, U[0,0]*a0+U[0,1]*a1, U[1,0]*a0+U[1,1]*a1)
        s.V = np.where(m[:,None], new, V)
    def diag(s, ph):
        s.V = s.V*ph[:,None]
    def apply(s, it):
        nm=it[0]; a=it[1:]
        if nm=='cx': s.u1([(a[0],1)],a[1],Xm)
        elif nm=='ccx': s.u1([(a[0],a[1]),(a[2],a[3])],a[4],Xm)
        elif nm=='ch': s.u1([(a[0],1)],a[1],Hm)
        elif nm=='cch': s.u1([(a[0],a[1]),(a[2],a[3])],a[4],Hm)
        elif nm=='h': s.u1([],a[0],Hm)
        elif nm=='x': s.u1([],a[0],Xm)
        elif nm=='z': s.diag(np.where(s.bit(a[0])==1,-1,1))
        elif nm=='cz': s.diag(np.where((s.bit(a[0])&s.bit(a[1]))==1,-1,1))
        else: raise ValueError(nm)
def inv(seq):
    return list(reversed(seq))   # all gates used are self-inverse
def remap(seq, m):
    out=[]
    for it in seq:
        nm=it[0]
        if nm in ('cx','ch','cz'): out.append((nm,m[it[1]],m[it[2]]))
        elif nm in ('ccx','cch'): out.append((nm,m[it[1]],it[2],m[it[3]],it[4],m[it[5]]))
        elif nm in ('h','x','z'): out.append((nm,m[it[1]]))
    return out
seqL0 = [('cx',0,1), ('cx',2,0),('ccx',1,1,0,1,2),('cx',2,0), ('cx',0,2), ('cch',1,1,3,1,0), ('cx',0,2),('cx',1,3),('cx',3,0)]
seqR0 = [('z',2)] + remap(seqL0,{0:1,1:0,2:2,3:3})
LM = {0:0,1:1,2:5,3:6}; RM = {0:2,1:3,2:4,3:7}
def frames():
    return [('cx',6,7)] + remap(seqL0,LM) + remap(seqR0,RM)
def h8(ctx):
    S,h1 = h1_of(ctx)
    S8 = S.copy()
    return S8, h1
def transformed(ctx, seq, N=8):
    S8,h1 = h8(ctx)
    cols = np.zeros((2**N,len(S8))); cols[S8,np.arange(len(S8))]=1
    sm=Sim(N,cols)
    for it in seq: sm.apply(it)
    V=sm.V
    return V@h1@V.conj().T, V
def fmt8(a):
    b=[(a>>w)&1 for w in range(8)]
    # encoded: L: s=b0 p=b1 q=b5 j=b6 ; R: s=b3 p=b2 q=b4 j=b7
    return f"L[s{b[0]}p{b[1]} q{b[5]}j{b[6]}] R[s{b[3]}p{b[2]} q{b[4]}j{b[7]}]"

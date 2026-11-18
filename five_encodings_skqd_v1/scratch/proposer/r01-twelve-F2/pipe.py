import numpy as np, sys, itertools
sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from data import *
ctx,S,H = load()
X0,X1,Y0,Y1,MP,M,QJ = range(7)
def bit(s,w): return (int(s)>>w)&1
n=len(S)
adj=[[j for j in range(n) if abs(H[i,j])>1e-12] for i in range(n)]
weak=[(i,adj[i]) for i in range(n) if bit(S[i],QJ)==0 and len(adj[i])==2]
def apply(ops, s):
    for op in ops:
        k=op[0]
        if k=='cx':
            _,c,t=op; s ^= bit(s,c)<<t
        elif k=='x':
            s ^= 1<<op[1]
        elif k=='ccx':
            _,a,b,t=op; s ^= (bit(s,a)&bit(s,b))<<t
        elif k=='cswap':
            _,c,a,b=op
            if bit(s,c) and bit(s,a)!=bit(s,b): s ^= (1<<a)|(1<<b)
        elif k=='swap':
            _,a,b=op
            if bit(s,a)!=bit(s,b): s ^= (1<<a)|(1<<b)
        else: raise ValueError(op)
    return s
def show(ops, wires=(X0,M,MP,QJ), tw=(X1,Y0,Y1)):
    for c,ls in weak:
        f=lambda s: apply(ops,int(s))
        tau=''.join(str(bit(f(S[c]),w)) for w in tw)
        g=lambda s: ''.join(str(bit(f(s),w)) for w in wires)
        print(tau, 'C',g(S[c]), 'L',[g(S[l]) for l in ls], desc(S[c]))
if __name__=='__main__':
    tauf=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,X0),('cx',QJ,Y0),('cx',X0,X1),('cx',X0,Y0),('cx',X0,Y1)]
    show(tauf)

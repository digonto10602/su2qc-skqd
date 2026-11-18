import numpy as np, sys, itertools
sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from data import *
ctx,S,H = load()
X0,X1,Y0,Y1,MP,M,QJ = range(7)
def bit(s,w): return (int(s)>>w)&1
def phi(s):
    for c,t in [(M,X0),(M,X1),(MP,Y0),(MP,Y1),(QJ,X0),(QJ,Y0)]:
        s = s ^ (bit(s,c)<<t)
    return s
n=len(S)
# chains: list of (center, [leaves]) for weak; strong separately
adj=[[j for j in range(n) if abs(H[i,j])>1e-12] for i in range(n)]
chains=[]
for i in range(n):
    if bit(S[i],QJ)==0 and len(adj[i])==2: chains.append((i,adj[i]))
print(len(chains),'weak chains')
for wv in [(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1),(1,1,1,0),(1,1,0,1),(1,0,1,1),(0,1,1,1)]:
    print('=== w functional (x0,x1,y0,y1) =', wv)
    def wq(s): 
        p=phi(int(s)); return sum(wv[k]*bit(p,k) for k in range(4))%2
    def tq(s):
        p=phi(int(s)); q=[bit(p,k) for k in range(4)]
        if wq(s): q=[1-b for b in q]
        return ''.join(map(str,q))
    for ci,(c,ls) in enumerate(chains):
        cw=wq(S[c]); tc=tq(S[c])
        L=[(wq(S[l]),bit(S[l],M),bit(S[l],MP),tq(S[l])) for l in ls]
        assert all(t==tc for *_,t in L)
        print('  tau',tc,'c=',cw,'leaves (w,m,mp):',[l[:3] for l in L], desc(S[c]))

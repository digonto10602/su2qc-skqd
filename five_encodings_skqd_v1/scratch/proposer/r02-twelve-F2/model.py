"""Shared model: tau-frame codes, chains, isolated sets."""
import numpy as np
S=[int(s) for s in np.load("states.npy")]; H=np.load("h_(1+0j).npy")
X0,X1,Y0,Y1,MP,M,QJ=range(7)
tauf=[(M,X0),(M,X1),(Y0,Y1),(QJ,Y1),(MP,Y0),(QJ,X0),(QJ,Y0),(X0,X1),(X0,Y0)]
def taumap(s):
    for c,t in tauf:
        if (s>>c)&1: s^=1<<t
    return s
T=[taumap(s) for s in S]
n=len(S)
def tau(x): return ((x>>X1)&1, (x>>Y0)&1, (x>>Y1)&1)
chains=[]   # (center, leaf1, leaf2, coup1, coup2) indices
strong=[]; iso_weak=[]; other=[]
for i in range(n):
    nb=[j for j in range(n) if abs(H[i,j])>1e-12]
    if len(nb)==2 and (S[i]>>6)&1==0:
        chains.append((i,nb[0],nb[1],H[i,nb[0]].real,H[i,nb[1]].real))
inchain=set()
for c in chains: inchain|=set(c[:3])
for i in range(n):
    t=tau(T[i])
    if i in inchain: continue
    if t==(0,0,0) or t==(0,1,0): other.append(i)
    else: iso_weak.append(i)
assert len(chains)==12 and len(iso_weak)==24 and len(other)==20, (len(chains),len(iso_weak),len(other))

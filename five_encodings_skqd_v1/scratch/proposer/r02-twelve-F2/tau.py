import numpy as np
S=list(np.load("states.npy")); H=np.load("h_(1+0j).npy")
X0,X1,Y0,Y1,MP,M,QJ=range(7)
tauf=[(M,X0),(M,X1),(Y0,Y1),(QJ,Y1),(MP,Y0),(QJ,X0),(QJ,Y0),(X0,X1),(X0,Y0)]
def f(s):
    for c,t in tauf:
        if (s>>c)&1: s^=1<<t
    return s
def bits(s,ws): return ''.join(str((s>>w)&1) for w in ws)
T=[f(s) for s in S]
idx={s:i for i,s in enumerate(S)}
n=len(S)
from collections import defaultdict
blk=defaultdict(list)
for i,s in enumerate(T): blk[bits(s,[X1,Y0,Y1])].append(i)
for k in sorted(blk):
    print("tau",k)
    for i in blk[k]:
        nb=[(bits(T[j],[X0,MP,M,QJ]),round(H[i,j].real,3)) for j in range(n) if abs(H[i,j])>1e-12]
        print("   w,mp,m,qj=",bits(T[i],[X0,MP,M,QJ]),"orig",bits(S[i],range(7)),nb)

import numpy as np, sys
from sim import *
from parent import Pg
import collections
def perm_of(gates,n=7):
    V=run(gates,n)
    out={}
    for i,s in enumerate(S):
        k=np.argmax(abs(V[:,i])); out[int(s)]=int(k)
    return out
lab=lambda s,n=7:''.join(str((s>>w)&1) for w in range(n))
idx={int(s):i for i,s in enumerate(S)}
def chains():
    res=[]
    seen=set()
    for i,s in enumerate(S):
        if (s>>6)&1: continue
        nb=[int(S[k]) for k in range(80) if abs(H[i,k])>1e-12]
        if nb: res.append((int(s),nb,[int(np.sign(H[i,idx[k]].real)) for k in nb]))
    return res
if __name__=='__main__':
    p=perm_of(Pg())
    for c,nb,sg in chains():
        print('C',lab(c),'->',lab(p[c]),' leaves',[ (lab(p[l]),sg_) for l,sg_ in zip(nb,sg)])
    iso=[int(s) for i,s in enumerate(S) if not any(abs(H[i,k])>1e-12 for k in range(80))]
    print('iso j0', [lab(p[s]) for s in iso if not (s>>6)&1])

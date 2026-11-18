from sim import *
import numpy as np
st,h,eta=load('etap1')
X0,X1,Y0,Y1,MP,M,QJ=range(7)
def cl(ops,x):
    for o in ops:
        if o[0]=='cx':
            if x>>o[1]&1: x^=1<<o[2]
        elif o[0]=='x': x^=1<<o[1]
    return x
tauf=[("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
new=[cl(tauf,int(s)) for s in st]
def bits(x): return ''.join(str(x>>i&1) for i in range(7))
# components
n=len(st); seen=set()
import collections
for i in range(n):
    if i in seen: continue
    comp=[i]; stack=[i]; seen.add(i)
    while stack:
        a=stack.pop()
        for j in np.nonzero(abs(h[a])>1e-12)[0]:
            if j not in seen: seen.add(j); comp.append(j); stack.append(j)
    pass #print('comp', [ (bits(new[a])) for a in comp])
    for a in []:
        for j in comp:
            pass #('   ',bits(new[a]),bits(new[j]),np.round(h[a,j],4))
    pass #print('   diag', [np.round(h[a,a],3) for a in comp])

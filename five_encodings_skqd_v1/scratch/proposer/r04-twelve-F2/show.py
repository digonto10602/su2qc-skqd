from sim import *
import numpy as np, collections
st,h,eta=load('etap1')
print(len(st), eta)
X0,X1,Y0,Y1,MP,M,QJ=range(7)
def bits(x): return ''.join(str(x>>i&1) for i in range(7))
n=len(st); seen=set()
for i in range(n):
    if i in seen: continue
    comp=[i]; stack=[i]; seen.add(i)
    while stack:
        a=stack.pop()
        for j in np.nonzero(abs(h[a])>1e-12)[0]:
            if j not in seen: seen.add(j); comp.append(j); stack.append(j)
    print('comp', [bits(st[a]) for a in comp], 'diag',[round(h[a,a].real,3) for a in comp])
    for a in comp:
        for j in comp:
            if a<j and abs(h[a,j])>1e-12: print('   ',bits(st[a]),bits(st[j]),np.round(h[a,j],4))

from sim import *
import numpy as np, collections
X0,X1,Y0,Y1,MP,M,QJ=range(7)
tauf=[("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
def cl(ops,x):
    for o in ops:
        if o[0]=='cx':
            if x>>o[1]&1: x^=1<<o[2]
        elif o[0]=='x': x^=1<<o[1]
    return x
for key in ['etap1','etai']:
  st,h,eta=load(key)
  print(key, eta)
  new=[cl(tauf,int(s)) for s in st]
  B=collections.defaultdict(list)
  for i,s in enumerate(new):
    tau=(s>>1&1,s>>2&1,s>>3&1)
    B[tau].append(i)
  for tau in sorted(B):
    print('tau(X1,Y0,Y1)=',tau)
    for i in B[tau]:
        s=new[i]; loc='X0=%d mp=%d m=%d qj=%d'%(s&1,s>>4&1,s>>5&1,s>>6&1)
        nb=[(new[j]&1|(new[j]>>4&1)<<1|(new[j]>>5&1)<<2|(new[j]>>6&1)<<3, np.round(h[i,j],3)) for j in np.nonzero(abs(h[i])>1e-12)[0]]
        nbs=' '.join('[%d%d%d%d]%s'%(c&1,c>>1&1,c>>2&1,c>>3&1,v) for c,v in nb)
        print('   ',loc,'orig',format(int(st[i]),'07b')[::-1], nbs)

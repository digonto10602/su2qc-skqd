import numpy as np, itertools
from sim import *
import parent as pa
an,z,y=7,8,9
V=run(pa.Pg(),7)
# j0 states w4 values after P
for i,s in enumerate(S):
    if (s>>6)&1: continue
    k=np.argmax(abs(V[:,i])); print(format(int(s),'07b')[::-1],'->',format(int(k),'07b')[::-1], 'w4=',(k>>4)&1)
def test(R,name):
    W=pa.Pg()+pa.negr(1,3,an)+R+pa.F
    ok,req,err,Vv=analyze(W,10)
    nz=sorted((s,round(v,3)) for s,v in req.items() if v not in (None,0.0))
    print(name,ok,err,'cost',cost(W), nz==REF)
    return nz
REF=None
REF=test(pa.R,'orig')
rest=[('ch',6,4),('cz',6,0),('ch',an,0)]
test([('x',1),('ccz',1,3,4),('x',1)]+rest,'ccz(!1,3,4)')
test([('x',1),('rccx4ph',)]+rest,'dummy') if False else None
print('--- diag f(w1,w3,w0,w2,w5) * w4 search over truth tables in (w1,w3)')
for tt in range(16):
    ph=[]
    for a in (0,1):
        for b in (0,1):
            if (tt>>(a*2+b))&1: ph.append(('ph',[(1,a),(3,b),(4,1)],-1))
    nz=test(ph+rest,f'tt{tt:04b}')

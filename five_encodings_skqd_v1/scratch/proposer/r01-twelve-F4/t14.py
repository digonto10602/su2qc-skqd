from wb import *
from t13 import variant2
import collections
c=ctx(1); S=np.asarray(c.states); H=np.asarray(c.h)
full=variant2(1,1,'b')
for L in range(len(full.ops)+1):
    C=Circ(7); C.ops=full.ops[:L]
    U=C.U(); V=U[:,S]; Hp=V@H@V.conj().T
    pr=[]
    ok=True
    for i in range(128):
        js=np.where(np.abs(Hp[i])>1e-9)[0]
        if len(js)>1: ok=False
        for j in js:
            if i<j: pr.append((i,j,Hp[i,j].real))
    if not ok or len(pr)!=13: print(L,'not pairs'); continue
    cnt=collections.Counter(bs(a^b) for a,b,_ in pr)
    print(L, full.ops[L-1] if L else '', dict(cnt))

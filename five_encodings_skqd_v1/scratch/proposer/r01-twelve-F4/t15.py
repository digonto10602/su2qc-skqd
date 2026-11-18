from wb import *
from t13 import variant2
c=ctx(1); S=np.asarray(c.states); H=np.asarray(c.h)
full=variant2(1,1,'b')
x0,x1,y0,y1,qmp,qm,qj=range(7)
def stage(L, lin):
    C=Circ(7); C.ops=full.ops[:L]
    for a,b in lin: C.cx(a,b)
    U=C.U(); V=U[:,S]; Hp=V@H@V.conj().T
    out=[]
    for i in range(128):
        for j in range(i+1,128):
            if abs(Hp[i,j])>1e-9: out.append((i,j,round(2*Hp[i,j].real,3)))
    return out
for name,lin in (('L0',[(qj,x1),(qj,y1)]),('L1',[(qj,x1),(qj,y1),(qj,x0),(qj,y0)])):
    pr=stage(14,lin)
    print(name)
    for a,b,w in pr:
        if a^b==64: print('  cell',bs(a&63,6),'ang',w)

import numpy as np, sys
lines = open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
def bs(v): return ''.join(str((v>>i)&1) for i in range(7))
C = np.array([toint(l.split()[0]) for l in lines]); B = np.array([toint(l.split()[1]) for l in lines])
x0,x1,y0,y1,qmp,qm,qj=range(7)
def tof(X,t,c1,v1,c2,v2):
    m=(((X>>c1)&1)==v1)&(((X>>c2)&1)==v2); return X^(m.astype(np.int64)<<t)
for op in eval(sys.argv[2]):
    C=tof(C,*op); B=tof(B,*op)
for c,b in zip(C,B): print(bs(c),bs(b),bs(c^b))

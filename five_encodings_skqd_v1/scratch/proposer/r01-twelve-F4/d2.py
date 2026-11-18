import numpy as np, sys
lines=open('pairs_w1p.txt').read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
def bs(v): return ''.join(str((v>>i)&1) for i in range(7))
C=np.array([toint(l.split()[0]) for l in lines]); B=np.array([toint(l.split()[1]) for l in lines])
x0,x1,y0,y1,qmp,qm,qj=range(7)
def tof(X,t,c1,v1,c2,v2):
    m=(((X>>c1)&1)==v1)&(((X>>c2)&1)==v2); return X^(m.astype(np.int64)<<t)
def cx(X,c,t): return X^((((X>>c)&1))<<t)
for op in eval(sys.argv[1]):
    if op[0]=='t': C=tof(C,*op[1:]); B=tof(B,*op[1:])
    else: C=cx(C,*op[1:]); B=cx(B,*op[1:])
for c,b in zip(C,B): print(bs(c),bs(b),bs(c^b))

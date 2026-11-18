from analyze import *
import importlib.util
X0,X1,Y0,Y1,MP,M,QJ=range(7); A2,A3=7,8
def cs(a,q): return [("t", a), ("t", q), ("cx", a, q), ("tdg", q), ("cx", a, q)]
W = [('sdg', MP), ('s', M), ('z', QJ), ('cz', X1, QJ), ('x', X1), ('cx', M, MP), ('z', MP)] + cs(X1, MP) \
        + [('rccx', MP, X1, M), ('sdg', M), ('cx', M, X0), ('cx', X1, Y1), ('x', Y0), ('rccx', Y0, X1, X0), ('s', X0),
           ('rccx', QJ, X0, M), ('cx', M, X0), ('x', X0), ('cx', MP, M), ('s', M), ('x', X1), ('rccx', M, Y1, MP),
           ('z', MP), ('rccx', QJ, Y0, MP), ('x', Y1), ('x', Y0), ('cx', MP, M)]
flags = [("x", X1), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
ops=tauf+flags+W
n=9
psi=run(ops,n,[int(s) for s in st])
def b9(x): return ''.join(str(x>>i&1) for i in range(9))
for i,s in enumerate(st):
    tau=(new[i]>>1)&7
    if tau in (0,2):  # X1=Y0=Y1=0 or Y0 only
        nz=np.nonzero(abs(psi[:,i])>1e-9)[0]
        print(b9(new[i]), role[new[i]] if 'role' in dir() else '', '->', [(b9(k),np.round(psi[k,i],3)) for k in nz])

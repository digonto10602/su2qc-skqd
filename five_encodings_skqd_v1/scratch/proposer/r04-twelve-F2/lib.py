import numpy as np, math, cmath, itertools, collections
from sim import load, apply, run
X0,X1,Y0,Y1,MP,M,QJ=range(7)
A1,A2=7,8
TAU = [("cx", QJ, X0), ("cx", X0, X1), ("cx", M, X0), ("cx", QJ, Y0), ("cx", Y0, Y1), ("cx", X0, Y0), ("cx", MP, Y0)]
FLAGS = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
WFRAME = [('s', 0), ('s', 5), ('cz', 0, 2), ('cz', 1, 6), ('cx', 4, 0), ('rccx', 0, 6, 5), ('s', 5),
          ('rccx', 1, 5, 0), ('cx', 2, 0), ('x', 0), ('x', 6), ('rccx', 6, 0, 4), ('x', 0), ('x', 6),
          ('rccx', 6, A1, 0), ('x', 3), ('rccx', 3, 5, 4), ('x', 3), ('cx', 0, 4)]
def hmat(key):
    st,h,eta=load(key)
    phi=cmath.phase(eta)
    d=np.exp(1j*phi*(((st>>0)&1)+((st>>1)&1)))
    return st, d.conj()[:,None]*h*d[None,:]
def V_of(ops,n,st):
    return run(ops,n,st)   # 2^n x 80
def G_of(V,h):
    return V@h@V.conj().T
def bitsn(x,n): return ''.join(str(x>>i&1) for i in range(n))

from fsim import *
import numpy as np
# check C2Ry decomposition and margolus on clean target
a=1.234
def mat(gates,n):
    psi=np.eye(2**n,dtype=complex); return run(psi,n,gates)
f,L,v=0,1,2
g=[('ry',v,a/4),('cx',f,v),('ry',v,-a/4),('cx',L,v),('ry',v,a/4),('cx',f,v),('ry',v,-a/4),('cx',L,v)]
U=mat(g,3)
ref=mat([('mcry',[(f,1),(L,1)],v,a)],3)
print('c2ry err',np.abs(U-ref).max())
M=mat([('marg',0,1,2)],3); T=mat([('ccx',0,1,2)],3)
print(np.round(np.diag(T.conj().T@M).real,3))

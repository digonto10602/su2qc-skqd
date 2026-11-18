import numpy as np, exp, lib, math
a=1.234
for impl in ['m4','zL+','zL-','zg+','zg-']:
    ops=exp.c2ry(0,1,2,a,impl)
    # dense sim on 3 qubits
    U=np.zeros((8,8),complex)
    for s in range(8):
        psi=lib._Sp(np.array([s]),np.array([0]),np.array([1+0j]),1)
        for o in ops: lib._sim(psi,o)
        for r,v in zip(psi.r,psi.v): U[r,s]+=v
    print(impl)
    for L in (0,1):
        for g in (0,1):
            idx=[ (L<<1)|(g<<2)|vv for vv in (0,1)]
            print(L,g,np.round(U[np.ix_(idx,idx)].real,3).tolist())

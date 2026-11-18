import importlib.util, numpy as np, scipy.linalg as sl, sys
from qiskit.quantum_info import Operator
import fenc.compress.tasks as T
spec=importlib.util.spec_from_file_location('c',sys.argv[1]); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
t=T.get("twelve-hop")
for c in t.cases("full"):
    for th in (0.37,-0.91,1.7):
        ctx=c.context(th)
        b=P.build(ctx)
        U=Operator(b.circuit()).data
        S=np.asarray(ctx.states); n=U.shape[0]
        Ut=sl.expm(-1j*th*np.asarray(ctx.h))
        sub=U[np.ix_(S,S)]
        k=np.argmax(np.abs(Ut)); ph=sub.flat[k]/Ut.flat[k]
        err=np.abs(sub-ph*Ut).max()
        leak=np.abs(U[:,S]).sum()-np.abs(sub).sum()
        print(c.key, th, round(abs(ph),12), err, leak)

import sys, importlib.util, numpy as np, scipy.linalg as sl
from qiskit.quantum_info import Operator
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location("cand",sys.argv[1]); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
for c in tasks.get("twelve-hop").cases("full"):
    for th in (0.37,-0.91,1.7):
        ctx=c.context(th)
        b=mod.build(ctx)
        qc=b.circuit() if callable(b.circuit) else b.circuit
        U=Operator(qc).data
        nq=qc.num_qubits
        st=[int(s) for s in ctx.states]
        Ut=sl.expm(-1j*th*ctx.h)
        sub=U[np.ix_(st,st)]
        ph=np.vdot(Ut.ravel(),sub.ravel()); ph/=abs(ph)
        err=np.abs(sub-ph*Ut).max()
        leak=1-np.min(np.sum(np.abs(sub)**2,axis=0))
        print(ctx.case, th, nq, "err %.2e leak %.2e"%(err,leak))

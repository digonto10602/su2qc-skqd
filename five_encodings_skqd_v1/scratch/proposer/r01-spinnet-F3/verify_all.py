import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
import numpy as np
from fenc.compress import tasks
from qiskit.quantum_info import Statevector
from qiskit import transpile
spec=importlib.util.spec_from_file_location("prog",sys.argv[1]); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
T=tasks.get("spinnet-hop")
only=sys.argv[2:]
worst=0
for c in T.cases("full"):
    for th in (0.37,-0.91,1.7):
        ctx=c.context(th)
        if only and ctx.case not in only: continue
        b=P.build(ctx); qc=b.circuit(); nq=qc.num_qubits; n=ctx.n_data
        st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h)
        w,V=np.linalg.eigh(h); U=(V*np.exp(-1j*th*w))@V.conj().T
        err=0; ph=None
        for i,s in enumerate(st):
            sv=Statevector.from_int(s,2**nq).evolve(qc).data
            tgt=np.zeros(2**nq,complex); tgt[st]=U[:,i]
            if ph is None:
                k=np.argmax(np.abs(tgt)); ph=sv[k]/tgt[k]
            err=max(err,np.abs(sv-ph*tgt).max())
        ops=qc.count_ops()
        worst=max(worst,err)
        print(ctx.case,th,"qubits",nq,"err %.2e"%err,"cx-ish",{k:v for k,v in ops.items() if k in('cx','ch','cz','rccx','ccx')},flush=True)
print("worst",worst)

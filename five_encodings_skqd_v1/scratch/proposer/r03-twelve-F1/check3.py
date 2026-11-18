import sys, importlib.util, numpy as np
from scipy.linalg import expm
from qiskit.quantum_info import Operator
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('prog',sys.argv[1]); prog=importlib.util.module_from_spec(spec); spec.loader.exec_module(prog)
t=tasks.get('twelve-hop')
for c in t.cases('full'):
    for th in (0.37,-0.91,1.7):
        ctx=c.context(th)
        b=prog.build(ctx); qc=b.circuit()
        U=Operator(qc).data
        S=np.asarray(ctx.states); Ht=np.asarray(ctx.h)
        Vc=U[:,S]   # ancillas 0 in input; output restricted
        T=expm(-1j*th*Ht)
        M=Vc[S,:]
        leak=np.linalg.norm(Vc,axis=0)**2 - np.linalg.norm(M,axis=0)**2
        k=np.argmax(np.abs(T)); ph=M.flat[k]/T.flat[k]
        print(c.key if hasattr(c,'key') else c, th, 'err',np.abs(M-ph*T).max(), 'leak',np.abs(leak).max(), qc.num_qubits)

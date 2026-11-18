import importlib.util, numpy as np, scipy.linalg as sl
from common import *
from qiskit.quantum_info import Operator
spec=importlib.util.spec_from_file_location('prog','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F1/001-endframe-givens.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for th in (0.37,-0.91,1.7):
    for c in ctxs(th,'full'):
        b=m.build(c); U=Operator(b.circuit()).data; nq=b.circuit().num_qubits
        S=np.asarray(c.states); T=sl.expm(-1j*th*np.asarray(c.h))
        V=U[:,S]  # ancillas 0 in input
        sub=V[S,:]; leak=np.linalg.norm(V)**2-np.linalg.norm(sub)**2
        ph=np.vdot(T.flatten(),sub.flatten()); ph/=abs(ph)
        print(c.case, th, np.max(abs(sub-ph*T)), leak)

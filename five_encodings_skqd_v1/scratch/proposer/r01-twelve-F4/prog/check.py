import sys, importlib.util, numpy as np, scipy.linalg as sl
from fenc.compress import tasks
from qiskit.quantum_info import Statevector
from qiskit import transpile
spec=importlib.util.spec_from_file_location('prog',sys.argv[1]); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
T=tasks.get('twelve-hop')
cases=T.cases('full')
ks=[int(a) for a in sys.argv[2].split(',')] if len(sys.argv)>2 else [0,1,2]
ths=(0.37,-0.91,1.7)
for k in ks:
    cs=cases[k]
    for th in ths:
        c=cs.context(th)
        qc=mod.build(c).circuit()
        n=qc.num_qubits; S=np.asarray(c.states); Hm=np.asarray(c.h)
        tgt=sl.expm(-1j*th*Hm)
        cols=[]; leak=0
        for s in S:
            sv=Statevector.from_int(int(s),2**n).evolve(qc).data
            leak=max(leak,1-np.linalg.norm(sv[S])**2)
            cols.append(sv[S])
        V=np.array(cols).T
        ph=np.vdot(tgt.ravel(),V.ravel()); ph/=abs(ph)
        print(k,c.eta,th,'err %.2e leak %.2e'%(np.abs(V-ph*tgt).max(),leak),flush=True)
qc=mod.build(cases[0].context(0.37)).circuit()
print('qubits',qc.num_qubits,'cx',transpile(qc,basis_gates=['cx','h','s','sdg','t','tdg','x','z','rz','p','u'],optimization_level=0).count_ops().get('cx'))

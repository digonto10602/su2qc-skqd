import sys, time, numpy as np
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from scipy.linalg import expm
from qiskit.quantum_info import Operator
from fenc.terms import twelve_hop_structured as S
from fenc import counts
states, T = S._local_problem()
for eta in (1j, 1.0, -1.0):
    for theta in (0.245, 1.3):
        t0=time.time(); qc = S.hop_core(eta, theta); dt=time.time()-t0
        K = -0.5*eta*T; K = K+K.conj().T
        W = expm(-1j*theta*K)
        n=qc.num_qubits
        # sparse sim of the codes: use dense Operator if small, else statevector per code
        from qiskit.quantum_info import Statevector
        M=np.zeros((80,80),complex); leak=0
        for j,s in enumerate(states):
            sv=Statevector.from_int(int(s), 2**n).evolve(qc).data
            M[:,j]=sv[states]; leak=max(leak,1-np.sum(abs(M[:,j])**2))
        ph=np.trace(W.conj().T@M)/80
        err=np.abs(M-ph*W).max()
        c=counts.logical(qc)
        print(f"eta={eta} theta={theta}: n_anc={n-7} err={err:.2e} |ph|={abs(ph):.12f} leak={leak:.1e} cx={c['cx']} rot={c['n_rot']} ({dt:.1f}s) ops={dict(qc.count_ops())}",flush=True)

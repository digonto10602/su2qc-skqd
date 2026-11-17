import sys, types, numpy as np, scipy.sparse as sp
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from skqd.circuits_ir import structured_term_gates, gate_counts
from skqd.fermions import PSI, PARITY
from su2plaq.encodings.twelve import TwelveQubit
from su2plaq.su2.algebra import PAULO_ORDER, paulo_U
code3=[int(TwelveQubit.LINK_CODE[nm]) for nm in PAULO_ORDER]
fb=lambda c:(c>>1)|((c&1)<<1)
states=[fb(cx)|(fb(cy)<<2)|(code3[p]<<4) for cx in range(4) for cy in range(4) for p in range(5)]
U=paulo_U()
T=sum(np.kron(np.kron(PSI[a].conj().T@PARITY,PSI[b]),U[a][b]) for a in range(2) for b in range(2))
K=-0.5j*T; K=K+K.conj().T
cw=np.array([[(s>>q)&1 for q in range(7)] for s in states],dtype=np.int8)
st=[]
g=structured_term_gates(types.SimpleNamespace(basis=types.SimpleNamespace(dim=80)),sp.csr_matrix(K),list(range(7)),0.3,stats=st,codec=types.SimpleNamespace(n_qubits=7,all_codewords=lambda:cw))
print(gate_counts(g))
for e in st: print(e)

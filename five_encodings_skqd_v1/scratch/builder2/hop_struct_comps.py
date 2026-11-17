import sys, numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as csg
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from skqd.fermions import PSI, PARITY
from su2plaq.encodings.twelve import TwelveQubit
from su2plaq.su2.algebra import PAULO_ORDER, paulo_U
code3=[int(TwelveQubit.LINK_CODE[nm]) for nm in PAULO_ORDER]
fb=lambda c:(c>>1)|((c&1)<<1)
states=[fb(cx)|(fb(cy)<<2)|(code3[p]<<4) for cx in range(4) for cy in range(4) for p in range(5)]
U=paulo_U()
T=sum(np.kron(np.kron(PSI[a].conj().T@PARITY,PSI[b]),U[a][b]) for a in range(2) for b in range(2))
eta=1j
K=-0.5*eta*T; K=K+K.conj().T
kap=1/(2*np.sqrt(2))
A=np.abs(K)>1e-12
nc,lab=csg.connected_components(sp.csr_matrix(A),directed=False)
sb=lambda s: f"x{s&3:02b}"[::1]
def fmt(s): # q0..q6
    return "".join(str((s>>q)&1) for q in range(7))
for c in range(nc):
    idx=np.where(lab==c)[0]
    if len(idx)==1: continue
    deg=[int(A[i].sum()) for i in idx]
    print("comp size",len(idx))
    for i in idx:
        print("  ",fmt(states[i]),"deg",int(A[i].sum()),"nbrs",[(fmt(states[j]),np.round(K[i,j]/kap,2)) for j in range(80) if A[i,j]])

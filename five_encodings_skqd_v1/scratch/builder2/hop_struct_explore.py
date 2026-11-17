import sys, numpy as np
sys.path[:0]=["src","../src","vendor/su2qc-encoding-0eb4b72/src"]
from fenc.terms import twelve as t
from su2plaq.encodings.twelve import TwelveQubit
from su2plaq.su2.algebra import PAULO_ORDER, paulo_U
from skqd.fermions import PSI, PARITY
print({nm:format(TwelveQubit.LINK_CODE[nm],'03b') for nm in PAULO_ORDER})
codes = t._codes80() if hasattr(t,'_codes80') else None
code3=[int(TwelveQubit.LINK_CODE[nm]) for nm in PAULO_ORDER]
fb=lambda c:(c>>1)|((c&1)<<1)
states=[fb(cx)|(fb(cy)<<2)|(code3[p]<<4) for cx in range(4) for cy in range(4) for p in range(5)]
U=paulo_U()
T=sum(np.kron(np.kron(PSI[a].conj().T@PARITY,PSI[b]),U[a][b]) for a in range(2) for b in range(2))
for eta in (1j,1.0):
    K=-0.5*eta*T; K=K+K.conj().T
    print("eta",eta)
    ds={}
    for i in range(80):
        for j in range(i+1,80):
            if abs(K[i,j])>1e-12:
                d=states[i]^states[j]; ds.setdefault(d,[]).append((format(states[i],'07b')[::-1],format(states[j],'07b')[::-1],np.round(K[i,j]*2*np.sqrt(2),3)))
    print(len(ds),"distinct flip patterns")
    for d,v in sorted(ds.items()): print(format(d,'07b')[::-1],len(v),v[0])

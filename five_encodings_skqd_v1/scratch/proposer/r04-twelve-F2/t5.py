from t3 import *
from sim import run, load
from scipy.linalg import expm
import numpy as np
st,h,eta=load('etap1')
th=0.37
for b in [[('s',M),('h',M)],[('sdg',M),('h',M)]]:
  for sgn in [1,-1]:
    for trick in [False]:
        ops=mk(len(WFRAME),b,sgn,th,trick)
        psi=run(ops,10,st); U=psi[st,:]; T=expm(-1j*th*h)
        D=U-T
        bad=np.nonzero(np.linalg.norm(D,axis=0)>1e-6)[0]
        print(sgn,b,[format(int(st[i]),'07b')[::-1] for i in bad][:12], len(bad))

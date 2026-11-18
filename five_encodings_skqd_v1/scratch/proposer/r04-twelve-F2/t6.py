from cand import *
from sim import run, load
from scipy.linalg import expm
import numpy as np
st,h,eta=load('etap1')
SF=[('h',X0),('cx',M,MP),('sdg',M),('x',M),('ch',QJ,M),('x',M),('rccx',MP,M,QJ)]
A3=9; th=0.37
T=expm(-1j*th*h)
cols=[i for i,s in enumerate(st) if format(int(s),'07b')[::-1] in ['0011000', '0101011', '0110111', '1001001', '1010101', '1100000']]
for b in [[('h',M)],[('s',M),('h',M)],[('sdg',M),('h',M)]]:
  for sgn in [1,-1,2,-2,.5,-.5]:
    smux=[('ccx',Y0,A2,A3)]+b+mux(M,[X0,A3,QJ], lambda c: sgn*2*th if c==(1,1,0) else 0.0)+inv(b)+[('ccx',Y0,A2,A3)]
    F=TAU+FLAGS+WFRAME+SF
    ops=F+smux+inv(F)
    psi=run(ops,10,st); U=psi[st,:]
    sub=U[np.ix_(cols,cols)]; Ts=T[np.ix_(cols,cols)]
    print(b,sgn,np.round(np.linalg.norm(sub-Ts),3), np.round(abs(np.vdot(Ts.flatten(),sub.flatten()))/6,3))

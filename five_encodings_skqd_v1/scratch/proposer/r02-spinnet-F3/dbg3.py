import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
ctx=load('2x3-hop5'); P=Prob(ctx,nanc=1)
L=3; a1,a2=0,2; b=4; vx,vy=5,6; f=7
for zz in ([],[('z',vy)]):
  ops=[('ccx',a1,a2,f),('cx',a1,L),('cx',a2,L),('cx',a1,b),('cx',a2,b)]+zz+[('cx',vx,vy),('ch',vy,vx),('s',L)]
  WC=P.frame(ops)
  Hf=WC@P.h@WC.conj().T
  print(zz)
  for i,j in zip(*np.nonzero(np.abs(Hf)>1e-9)):
    if i<j and (i>>b)&1:
        print(format(i,'08b')[::-1],format(j,'08b')[::-1],np.round(Hf[i,j],3), '' if i^j==1<<L else 'BAD')

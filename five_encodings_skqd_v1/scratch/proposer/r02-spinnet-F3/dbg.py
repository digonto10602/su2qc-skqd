import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
ctx=load('2x2-hop0'); P=Prob(ctx)
L,a,b,vx,vy,w=0,1,3,4,5,2
for ph in ([],[('s',L)],[('sdg',L)]):
  ops=[('cx',a,L),('cx',a,b),('cx',vx,vy),('ch',vy,vx)]+ph
  WC=P.frame(ops)
  # effective h in frame: H' = WC h WC^dag restricted
  Hf=WC@P.h@WC.conj().T
  n=P.n
  bad=0
  for i,j in zip(*np.nonzero(np.abs(Hf)>1e-9)):
      if i<j:
          f=format(i,'06b')[::-1]; g=format(j,'06b')[::-1]
          print(ph, f,g,np.round(Hf[i,j],3), 'Q=',(i>>b)&1, 'Lflip' if i^j==1<<L else '')
  print()

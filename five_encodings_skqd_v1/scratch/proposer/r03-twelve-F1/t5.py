from parentP import *
from z8 import smith_left, v2, solve_mod8
VCCZ=('vph', lambda c: 4*(1-bit(c,1))*bit(c,3)*bit(c,4))
VCZ=('vph', lambda c: 4*bit(c,6)*bit(c,0))
tail=[VCCZ,VCZ]
out=[]
for kinds in itertools.product(['rccx','rccxc'],repeat=4):
  kinds=list(kinds)+['ccx']
  for sw in itertools.product([0,1],repeat=4):
    ops=P_ops(kinds)
    ti=[i for i,o in enumerate(ops) if o[0]=='tof']
    for j,i in enumerate(ti[:4]):
        if sw[j]: ops[i]=swapc(ops[i])
    for sf in (False,True):
      for even in (False,True):
        A,r,names=system2(ops+tail,signflip=sf)
        if even:
            nv=len([n for n in names if n[0]=='p']); A=A.copy(); A[:,:nv]=(2*A[:,:nv])%8
        k=solve_mod8(A,r)
        if k is not None:
            out.append((sf,even,kinds,sw))
for o in out: print(o)

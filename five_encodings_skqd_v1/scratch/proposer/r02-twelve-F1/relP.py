import numpy as np, itertools
from sim import *
import parent as pa
an,z,y=7,8,9
def Pvar(choice):
    out=[]; k=0
    for kind,a in pa.P:
        if kind=='cx': out.append(('cx',)+a); continue
        c1,p1,c2,p2,t=a
        ch=choice[k]; k+=1
        if ch==0:
            if not p1: out.append(('x',c1))
            if not p2: out.append(('x',c2))
            out.append(('ccx',c1,c2,t))
            if not p1: out.append(('x',c1))
            if not p2: out.append(('x',c2))
        else:
            out.append(('rccx4',c1,p1,c2,p2,t,1 if ch==1 else -1))
    return out
if __name__=='__main__':
  good=[]
  for choice in itertools.product([0,1,2],repeat=6):
    W=Pvar(choice)+pa.negr(1,3,an)+pa.R+pa.F
    ok,req,err,V=analyze(W,10)
    nrel=sum(1 for c in choice if c)
    if ok: good.append((nrel,choice))
  print(good)

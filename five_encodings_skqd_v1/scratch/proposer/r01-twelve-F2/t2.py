import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np
from sim import *; from circ import *
from data import load, desc
ctx,S,H=load()
n=9
idx={int(s):i for i,s in enumerate(S)}
A=[i for i in range(len(S)) if desc(S[i]) in ("[-|y0y1|j=0 m=0 m'=0]","[x0x1|-|j=0 m=0 m'=0]")]
v=np.zeros(2**n,complex); 
for i in A: v[S[i]]=1/np.sqrt(2)
hv=np.zeros(2**n,complex); hv[S]=H@np.where(np.isin(np.arange(len(S)),A),1/np.sqrt(2),0)
def show(vec,ops,label):
    w=apply(ops,vec[:,None],n)[:,0]
    print(label, {''.join(str((k>>q)&1) for q in (X0,M,MP,QJ))+'|'+''.join(str((k>>q)&1) for q in (X1,Y0,Y1,A1,A2)): np.round(w[k],3) for k in np.nonzero(np.abs(w)>1e-9)[0]})
print(np.linalg.norm(hv))
for name,ops in [('T',tauf),('post',tauf+flag+W+D+CH)]:
    show(v,ops,name+' Phi'); show(hv,ops,name+' wb')

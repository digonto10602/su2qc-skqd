import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, cmath, itertools
from sim import *; import circ; from circ import *
from data import load
ctx,S,Hm=load(theta=0.37)
eflag=[('cx',Y0,Y1),('x',X1),('x',Y1),('rccx',X1,Y1,A2),('x',X1),('x',Y1),('cx',Y0,Y1)]
pos=[i for i,o in enumerate(W) if o[0] in ('ccx','cswap')]
for mask in itertools.product((0,1),repeat=len(pos)):
    W2=list(W)
    for p,mk in zip(pos,mask):
        if mk: W2[p]=({'ccx':'rccx','cswap':'rcswap'}[W2[p][0]],)+W2[p][1:]
    pre=tauf+flag+W2+D+CH
    rot=[('h',QJ)]+walsh_mux(QJ,[M,MP,A2],lambda c: ctx.theta if c==(0,0,0) else 0.0)+[('h',QJ)]
    ops=pre+eflag+rot+inv(eflag)+inv(pre)
    err,bad=check(ops,ctx,2)
    print(mask,len(bad),cx_count(ops))

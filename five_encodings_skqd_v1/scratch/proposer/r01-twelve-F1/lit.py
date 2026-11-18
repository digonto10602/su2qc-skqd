import itertools, numpy as np
from common import *
from chains import get_chains
c=ctxs()[1]
weak,strong=get_chains(c)
par=lambda v: bin(v).count('1')&1
S=[int(s) for s in c.states]
vx=0b0100011; vy=0b0011100; ve=0b0001111
# bits: wire0 x0 ... encode as int with bit w = wire w
vx=(1<<0)|(1<<1)|(1<<5); vy=(1<<2)|(1<<3)|(1<<4); ve=(1<<0)|(1<<1)|(1<<2)|(1<<3)
chainstates=set()
need={vx:set(),vy:set(),ve:set()}
for (cc,l1,l2,_,_) in weak:
    chainstates|={cc,l1,l2}; need[l1^l2]|={l1,l2}
A,B=strong[0]; Ms=strong[1]
chainstates|={A,B}|set(Ms)
need[ve]|={A,B}; need[vx]|=set(Ms); need[vy]|=set(Ms)
for v in (vx,vy,ve):
    forbid=chainstates-need[v]
    gs=[]
    for g in range(128):
        if par(g&v): continue
        for k in (0,1):
            val=lambda s: par(g&s)^k
            if all(val(s)==1 for s in need[v]) and all(val(s)==0 for s in forbid):
                gs.append((g,k))
    print(bs(v), 'single-literal affine controls:', [(bs(g),k) for g,k in gs])

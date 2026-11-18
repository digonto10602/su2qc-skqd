import numpy as np
from sim import *
from mc import muxcost
from v4 import P2,NEG,R2,T
import parent as pa
an,z,y=7,8,9
F=pa.F
def evalW(W,name,wires=(0,1,2,3,4,5,7,8,9)):
    ok,req,err,V=analyze(W,10)
    if not ok: print(name,'NOT ok',err); return
    mcst,sel=muxcost(req,list(wires))
    print(name,'ok frame cost/side',cost(W),'mux',mcst,'terms',len(sel),'total',2*cost(W)+(mcst or 999))
evalW(P2+NEG+R2+F,'base')
t4=T(0,1,1,0,5)
i=[k for k in range(len(P2)) if P2[k:k+len(t4)]==t4][0]
Pb=P2[:i]+[('cx',0,5)]+P2[i+len(t4):]
evalW(Pb+NEG+R2+F[1:],'B: T4->cx(0,5), no rccx(0,1,5)')
Pa=P2[:i]+P2[i+len(t4):]+[('cx',0,5)]
evalW(Pa+NEG+R2+F[1:],'A: T4->cx(0,5) after T6, no rccx(0,1,5)')
Pa2=P2[:i]+P2[i+len(t4):]+T(0,1,1,0,5)
evalW(Pa2+NEG+R2+F,'A2: T4 after T6')

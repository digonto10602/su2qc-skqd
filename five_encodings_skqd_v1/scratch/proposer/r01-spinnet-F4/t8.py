import t4, pipe
from t4 import *
orig=t4.core_ops
def core(info,d,zfix):
    ops=orig(info,d,False); out=[]
    for o in ops:
        if o[0]=='marg': o=('ccx',)+o[1:]
        if o[0]=='ch' and zfix: out.append(('z',info['vy']))
        out.append(o)
    return out
t4.core_ops=core
oa=pipe.apply
def ap(qc,op,inv=False):
    if op[0]=='ccx': qc.ccx(*op[1:])
    else: oa(qc,op,inv)
pipe.apply=ap; t4.apply=ap
import pipe as P2
for key in D:
    r=[]
    for zf in (0,1):
        info,core_,F,Hp,occ,ms=analyse(key,zf)
        dg=max(abs(Hp[i,i]) for i in range(len(Hp)))
        r.append((zf,{bin(m):c for m,c in ms.items()}, round(dg,3)))
    print(key,r)

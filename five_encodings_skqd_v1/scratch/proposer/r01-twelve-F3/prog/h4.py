import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
from fr import *
from common import ctxs
import itertools
cs=ctxs(); ctx=cs['eta=+1']
ops=fwd_ops()
# Fredkin rewrite
new=ops[:2]+[('cx',0,5),('ccx',1,1,5,1,0)]+ops[6:12]+[('cx',3,4),('ccx',2,1,4,1,3)]+ops[16:]
for i,o in enumerate(new): print(i,o)
lam,bad=pivot_table(ctx,new,1,1); print('fredkin bad',bad, max(abs(v.imag) for v in lam.values()))
idx=[i for i,o in enumerate(new) if o[0] in ('ccx','cch')]
def variants(o):
    nm,a,pa,c,pc,t=o
    one='cx' if nm=='ccx' else 'ch'
    vs=[o]
    for cc,pp in ((a,pa),(c,pc)):
        if pp==1: vs.append((one,cc,t))
        else: vs.append(('n'+one,cc,t))
    return vs
good=[]
for choice in itertools.product(range(3),repeat=len(idx)):
    if sum(1 for k in choice if k)==0: continue
    o2=list(new)
    for k,i in zip(choice,idx): o2[i]=variants(new[i])[k]
    lam,bad=pivot_table(ctx,o2,1,1)
    im=max(abs(v.imag) for v in lam.values())
    if bad<1e-9 and im<1e-9: good.append(choice); print('GOOD',choice,flush=True)
print('done',len(good))

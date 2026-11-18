import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
from fr import *
from common import ctxs
import itertools
cs=ctxs(); ctx=cs['eta=+1']
ops=fwd_ops()
new=ops[:2]+[('cx',0,5),('ccx',1,1,5,1,0)]+ops[6:12]+[('cx',3,4),('ccx',2,1,4,1,3)]+ops[16:]
idx=[i for i,o in enumerate(new) if o[0] in ('ccx','cch')]
for ch in itertools.product((0,1),repeat=len(idx)):
    if not any(ch): continue
    o2=list(new); an=8
    for k,i in zip(ch,idx):
        if k: o2[i]=('f'+new[i][0],)+new[i][1:]+(an,); an+=1
    lam,bad=pivot_table(ctx,o2,an-7,1)
    im=max(abs(v.imag) for v in lam.values())
    print('GOOD' if bad<1e-9 and im<1e-9 else 'bad ',ch,f"{bad:.1e} {im:.1e}",flush=True)

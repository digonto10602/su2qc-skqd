import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
from fr import *
from common import ctxs
import itertools
cs=ctxs()
ctx=cs['eta=+1']
base=fwd_ops()
lam,bad=pivot_table(ctx,base,1,1); print('base bad',bad,len(lam), max(abs(v.imag) for v in lam.values()))
idx=[i for i,it in enumerate(base) if it[0] in ('ccx','cch')]
print(idx,[base[i] for i in idx])
for sub in itertools.product((0,1),repeat=len(idx)):
    ops=list(base)
    for k,i in zip(sub,idx):
        if k: ops[i]=('r'+ops[i][0],)+ops[i][1:]
    lam,bad=pivot_table(ctx,ops,1,1)
    im=max(abs(v.imag) for v in lam.values())
    print(sub, f"bad {bad:.2e} imag {im:.2e}", len(lam))

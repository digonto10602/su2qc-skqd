import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
from fr import *
from common import ctxs
import itertools
from qiskit.quantum_info import Operator
cs=ctxs(); ctx=cs['eta=+1']
# sanity: accx vs ccx
for nm in ('accx','bccx','acch','bcch'):
    fb=ctx.new_builder(); emit_op(fb,(nm,0,1,1,1,2),False); U=Operator(fb.circuit()).data
    fb=ctx.new_builder(); emit_op(fb,(nm[1:],0,1,1,1,2),False); U0=Operator(fb.circuit()).data
    D=U0.conj().T@U; print(nm, np.round(np.diag(D)[:8],3), np.abs(D-np.diag(np.diag(D))).max())
ops=fwd_ops()
new=ops[:2]+[('cx',0,5),('ccx',1,1,5,1,0)]+ops[6:12]+[('cx',3,4),('ccx',2,1,4,1,3)]+ops[16:]
idx=[i for i,o in enumerate(new) if o[0] in ('ccx','cch')]
for ch in itertools.product(('','a','b'),repeat=len(idx)):
    if not any(ch): continue
    o2=list(new)
    for k,i in zip(ch,idx): o2[i]=(k+new[i][0],)+new[i][1:]
    lam,bad=pivot_table(ctx,o2,1,1)
    im=max(abs(v.imag) for v in lam.values())
    if bad<1e-9 and im<1e-9: print('GOOD',ch,flush=True)
print('done')

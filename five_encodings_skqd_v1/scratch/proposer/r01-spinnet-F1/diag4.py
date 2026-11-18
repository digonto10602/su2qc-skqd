import sys
from common import *
from harness import load
m=load(sys.argv[1]); case=sys.argv[2]
c=[c for c in TASK.cases('full') if c.key==case][0]; ctx=c.context(0.37)
sc,fops,terms,imag=m.plan(ctx)
n=ctx.n_data; L=ctx.roles['link']; st=[int(s) for s in ctx.states]
A=m.run_ops(fops,n,st); B=A@np.asarray(ctx.h)@A.conj().T; wgt=np.sum(np.abs(A)**2,1)
rest=[q for q in range(n) if q!=L]
print(ctx.roles,'rest',rest, 'zs/frame head', [o for o in fops if o[0]=='z'][:3])
rows={}
for s in range(2**n):
    if (s>>L)&1: continue
    s1=s|(1<<L); k=''.join(str((s>>q)&1) for q in rest)
    if wgt[s]>1e-9 or wgt[s1]>1e-9:
        e=B[s1,s]; v=(e.imag if imag else e.real); rows[k]=round(v,3)
    else: rows[k]='.'
for k in sorted(rows, key=lambda k:k[::-1]): print(k, rows[k])

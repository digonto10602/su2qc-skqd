import sys, importlib.util
from common import *
from harness import load, expmh
from qiskit.quantum_info import Operator
m=load(sys.argv[1]); case=sys.argv[2]; th=float(sys.argv[3]) if len(sys.argv)>3 else 0.37
c=[c for c in TASK.cases('full') if c.key==case][0]; ctx=c.context(th)
b=m.build(ctx); qc=b.circuit(); U=Operator(qc).data
st=[int(s) for s in ctx.states]; sub=U[np.ix_(st,st)]; tgt=expmh(np.asarray(ctx.h),th)
ph=np.vdot(tgt.ravel(),sub.ravel()); ph/=abs(ph)
D=sub-ph*tgt; n=ctx.n_data
fmt=lambda s: ''.join(str((s>>q)&1) for q in range(n))
cols=np.linalg.norm(D,axis=0); o=np.argsort(-cols)[:8]
print('roles',ctx.roles)
for j in o: print(fmt(st[j]), '%.2e'%cols[j], 'leak %.2e'%(1-np.linalg.norm(U[st,st[j]])**2))

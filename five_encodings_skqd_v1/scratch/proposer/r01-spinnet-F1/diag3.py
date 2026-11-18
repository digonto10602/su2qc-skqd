import sys, importlib.util
from common import *
from harness import load
from qiskit.quantum_info import Operator
m=load(sys.argv[1]); case=sys.argv[2]
c=[c for c in TASK.cases('full') if c.key==case][0]; ctx=c.context(0.37)
n=ctx.n_data; L,vx,vy,xo,yo=m.analyse(ctx)
fops,w=m.frame_ops(ctx)
F=Operator(m.to_qc(fops,n)).data
st=[int(s) for s in ctx.states]; N=2**n
H=np.zeros((N,N),complex); H[np.ix_(st,st)]=np.asarray(ctx.h)
Hp=F@H@F.conj().T
weight=np.sum(np.abs(F[:,st])**2,axis=1)
rest=[q for q in range(n) if q!=L]
print('rest wires',rest,'(L=%d vx=%d vy=%d w(M)=%d xo=%s yo=%s)'%(L,vx,vy,w,xo,yo))
for s in range(N):
    if (s>>L)&1: continue
    s1=s|(1<<L); k=''.join(str((s>>q)&1) for q in rest)
    if weight[s]>1e-9 or weight[s1]>1e-9:
        e=Hp[s1,s]; print(k, 'w0 %.2f w1 %.2f'%(weight[s],weight[s1]), np.round(e,3))
    else: print(k,'free')

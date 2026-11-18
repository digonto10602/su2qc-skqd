import sys, importlib.util
from common import *
from qiskit.quantum_info import Operator
spec=importlib.util.spec_from_file_location('p',sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
case=sys.argv[2]
c=[c for c in TASK.cases('full') if c.key==case][0]; ctx=c.context(0.37)
n=ctx.n_data; L,vx,vy,xo,yo=m.analyse(ctx)
fops,w=m.frame_ops(ctx)
F=Operator(m.to_qc(fops,n)).data
st=[int(s) for s in ctx.states]; N=2**n
H=np.zeros((N,N),complex); H[np.ix_(st,st)]=np.asarray(ctx.h)
Hp=F@H@F.conj().T
np.set_printoptions(precision=3,suppress=True,linewidth=200)
fmt=lambda s: ''.join(str((s>>q)&1) for q in range(n))
print('L',L,'vx',vx,'vy',vy,'xo',xo,'yo',yo,'w',w,' (bitstrings little-endian wire0..)')
for i,s in enumerate(st):
    v=F[:,s]; nz=[(fmt(t),np.round(v[t],3)) for t in range(N) if abs(v[t])>1e-9]
    hv=Hp@v; nzh=[(fmt(t),np.round(hv[t],3)) for t in range(N) if abs(hv[t])>1e-9]
    print(fmt(s),'->',nz,' H\'->',nzh)

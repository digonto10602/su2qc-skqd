import sys, time, importlib.util
import fenc.compress.tasks as T, fenc.counts as C
path=sys.argv[1]
spec=importlib.util.spec_from_file_location('cand',path); M=importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
t=T.get('spinnet-hop')
tot=[0,0]; dmax=0; qmax=0; tt=0
for c in t.cases('full'):
    ctx=c.context(0.37); t0=time.time()
    memo_hit=None
    if hasattr(M,'_from_memo'):
        import numpy as np
        ends=M.ends_info(ctx); lab=M.label_map(ctx,ends)
        memo_hit=M._from_memo(ctx,ends,lab,[int(s) for s in ctx.states],np.asarray(ctx.h)) is not None
    b=M.build(ctx); dt=time.time()-t0; tt+=dt
    qc=b.circuit() if callable(b.circuit) else b.circuit
    m=C.logical(qc); T_=C.t_count(qc,1e-6)
    tot[0]+=m['cx']; tot[1]+=T_; dmax=max(dmax,m['depth']); qmax=max(qmax,m['qubits'])
    print(c.key,m['cx'],T_,m['depth'],m['qubits'],'memo',memo_hit,'%.2fs'%dt,flush=True)
print('KEY',tot[0],tot[1],dmax,qmax,'build total %.1fs'%tt)

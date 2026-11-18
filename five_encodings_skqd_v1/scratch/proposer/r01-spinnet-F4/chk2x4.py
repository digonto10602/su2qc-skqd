import sys, time, importlib.util
import numpy as np, scipy.linalg as sl
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('m', sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
t=tasks.get("spinnet-hop")
for c in t.cases("full"):
    if not c.key.startswith('2x4'): continue
    for th in (0.37,-0.91,1.7):
        ctx=c.context(th); t0=time.time()
        b=m.build(ctx)  # exercise build
        p=m._analyse(ctx,*m._CHOICE[(str(ctx.case),int(ctx.n_data),tuple(int(x) for x in ctx.states))])
        ops=p.F+p.R+[o if o[0]=='rccx' else m._inv(o) for o in reversed(p.F)]
        st=[int(s) for s in ctx.states]; mm=len(st)
        psi=m._Sp(np.array(st,np.int64),np.arange(mm),np.ones(mm,complex),mm)
        for o in ops:
            if o[0]=='margi':
                for oo in m._expand(('marg',)+o[1:],inv=True): m._sim(psi,p.nq,oo)
            else: m._sim(psi,p.nq,o)
        rows={s:i for i,s in enumerate(st)}
        assert all(int(r) in rows for r,v in zip(psi.r,psi.v) if abs(v)>1e-12), 'leak'
        U=np.zeros((mm,mm),complex)
        for r,cc,v in zip(psi.r,psi.c,psi.v): U[rows[int(r)],cc]+=v
        T=sl.expm(-1j*th*np.asarray(ctx.h))
        ph=np.vdot(U.ravel(),T.ravel()); ph/=abs(ph)
        print(c.key, th, p.cx, '%.2e'%np.max(np.abs(U*ph-T)), '%.1fs'%(time.time()-t0), flush=True)

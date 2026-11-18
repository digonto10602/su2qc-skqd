import pickle, time, importlib.util
spec=importlib.util.spec_from_file_location('prog','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/spinnet-hop/F4/002-phasepoly-sign-classframe.py')
P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
D=pickle.load(open("cases.pkl","rb"))
tot=0
for k in sorted(D):
    d=D[k]; t0=time.time()
    c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    (desc,sup),r=P.choose(c)
    _,F,nq,terms,ph=r
    ops=P.full_ops(F,P.rotation_ops(c.L,terms,ph,0.37))
    err=P.check_exact(c,ops,nq,0.37)
    cx=sum(1 for o in P._lower(ops) if o[0]=='cx') if hasattr(P,'_lower') else None
    tot+=r[0][0]
    print(k,r[0],'hint' if sup is not None else 'FALLBACK','err %.1e'%err,'%.2fs'%(time.time()-t0),flush=True)
print('total',tot)

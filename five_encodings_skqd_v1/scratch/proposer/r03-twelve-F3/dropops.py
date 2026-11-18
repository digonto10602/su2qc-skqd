from evalk import *
K=[('rccx',0,0,7,0,6),('rccx',2,0,3,0,0)]
ns=loadk((0,3,0,3,3,2),[('s',19,0)],K)
OPS=list(ns['OPS']); n=len(OPS)
print(n, OPS)
for i in range(n-2):
    ns2=loadk((0,3,0,3,3,2),[('s',19,0)],K)
    ops=OPS[:i]+OPS[i+1:]
    ns2['OPS']=ops
    ns2['TOF']=[j for j,o in enumerate(ops) if o[0] in ('ccx','cch')]
    # keep variants aligned: map original variants
    var=dict(zip([j for j,o in enumerate(OPS) if o[0] in ('ccx','cch')],(0,3,0,3,3,2)))
    newvar=[var[j] for j,o in enumerate(OPS) if o[0] in ('ccx','cch') and j!=i]
    ns2['VARIANT']=tuple(newvar)
    fx=[('s',19 if i>=19 else 18,0)]
    ns2['FIXES']=fx
    try:
        lam=lam_of(ns2)
    except Exception as e:
        lam=None
    print(i, OPS[i], 'ok' if lam is not None else '-', flush=True)

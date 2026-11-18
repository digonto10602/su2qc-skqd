import sys, time, importlib.util, itertools
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
keys=sys.argv[2:]
tot=[0,0]
for c in t.cases("full"):
    if keys and c.key not in keys: continue
    ctx=c.context(0.37); t0=time.time(); res=[]
    for fi in (7,8):
        fr=cand.FRAMES[fi]
        for toff in itertools.product((1,2),repeat=3):
            for z in (False,True):
                for g in range(4):
                    p=cand._analyse(ctx,fr,toff,z,g)
                    if p: res.append((p.cx,p.rot,fi,toff,z,g))
    res.sort(); b=res[0]; tot[0]+=b[0]; tot[1]+=b[1]
    print(c.key, b, 'n_at_best', sum(1 for r in res if r[:2]==b[:2]), [r for r in res if r[:2]==b[:2]][:6], '%.0fs'%(time.time()-t0), flush=True)
print('TOTAL',tot)

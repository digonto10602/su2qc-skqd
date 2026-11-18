import sys, time, pickle, importlib.util, numpy as np
sys.path.insert(0,'.')
D=pickle.load(open("cases.pkl","rb"))
name=sys.argv[1]
class Ctx: pass
tot=0; worst=0; t0=time.time()
res={}
for k in D:
    for th in (0.37,-0.91,1.7):
        spec=importlib.util.spec_from_file_location("m",name); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
        c=m.Case(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
        t=time.time()
        (desc,sup),r=m.choose(c)
        R=m.rotation_ops(c.L,r[3],r[4],th)
        gl=m.basic(m.full_ops(r[1],R))
        err=m.check_exact(c,gl,r[2],th)
        dt=time.time()-t; worst=max(worst,dt)
        assert err<1e-9,(k,err)
        res[k]=r[0]
    print(k, r[0], round(dt,2), flush=True)
print('total cx', sum(v[0] for v in res.values()), 'time', round(time.time()-t0,1), 'worst build', round(worst,2))

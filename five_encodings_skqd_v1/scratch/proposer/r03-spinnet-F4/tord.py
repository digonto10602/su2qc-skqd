import sys, time, pickle, importlib.util, numpy as np
D=pickle.load(open("cases.pkl","rb"))
spec=importlib.util.spec_from_file_location("m","prog2_nohint.py"); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for k in sys.argv[1:]:
    c=m.Case(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
    out=[]; t0=time.time()
    for i,desc in enumerate(m._rule_descs(c)):
        if i>=600 or len(out)>=6: break
        t=time.time(); r=c.evaluate(desc,maxs=1)
        if r is not None: out.append((i,r[0],round(time.time()-t,2)))
    print(k,out,round(time.time()-t0,2),flush=True)

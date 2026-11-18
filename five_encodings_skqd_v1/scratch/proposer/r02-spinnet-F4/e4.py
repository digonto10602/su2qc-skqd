import pickle, time, ast, prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
ns={}; exec(open('hints0.txt').read(),ns); H=ns['H']
for k in ['2x4-hop0','2x4-hop1','2x4-hop2','2x4-hop4','2x4-hop6','2x4-hop7','2x4-hop8','2x4-hop9']:
    d=D[k]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    for desc,sup in H.get(c.signature(),[]):
        t0=time.time(); r=c.evaluate(desc,maxs=2)
        print(k, r[0] if r else None, round(time.time()-t0,2), flush=True)

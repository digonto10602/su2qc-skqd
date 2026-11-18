import pickle, sys, time, glob
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
allres={}
for f in ['off_a.pkl']: allres.update(pickle.load(open(f,'rb')))
out={}
keys=sys.argv[2:] if len(sys.argv)>2 else sorted(allres)
for key in keys:
    if key not in allres: continue
    sig,res=allres[key]
    d=D[key]; c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    t0=time.time()
    bases=[]
    for cost,desc in res:
        b=desc[:2]+(0,)+desc[3:8]+('marg',0)+desc[10:12]
        if b not in bases: bases.append(b)
        if len(bases)>=8: break
    inter=any(c.ends[E]['ang'] is not None for E in 'xy')
    found=[]
    for b in bases:
        for fs in range(4):
            for csh in ((0,1,-1) if inter else (0,)):
                for mk in ('marg','margn'):
                    for o in (0,1):
                        desc=b[:2]+(csh,)+b[3:8]+(mk,o)+b[10:12]+(fs,)
                        r=c.evaluate(desc)
                        if r is not None: found.append((r[0],desc))
    found.sort()
    out[key]=(sig,found[:20])
    print(key,sig,'old',res[0][0],'new',found[0] if found else None,round(time.time()-t0,1),flush=True)
    pickle.dump(out,open('off2_'+sys.argv[1]+'.pkl','wb'))

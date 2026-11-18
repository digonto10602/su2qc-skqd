import pickle, sys, time, itertools
import numpy as np
import prog_dev as P
D=pickle.load(open("cases.pkl","rb"))
out={}
tag=sys.argv[1]
for key in sys.argv[2:]:
    d=D[key]
    c=P.Case(d['n'],d['roles'],d['states'],d['h'])
    t0=time.time(); res=[]; ne=0
    core = all(len(c.ends[E]['o'])<2 for E in 'xy')
    for pe in 'xy':
        for fm in c.mode_options(pe):
            for gz in range(4):
                for bell in range(2):
                    for t in 'xy':
                        for k in ([0] if core else [0,1,2]):
                            for sub in itertools.permutations(range(4),k):
                                for perm in itertools.permutations(range(k+1)):
                                    desc=(pe,fm,0,gz,bell,t,0,0,'marg',0,sub,perm)
                                    ne+=1
                                    r=c.evaluate(desc)
                                    if r is not None: res.append((r[0],desc))
    res.sort()
    # stage 2: variations of the best 6 distinct
    top=[x[1] for x in res[:6]]
    seen=set(x[1] for x in res)
    for base in top:
        for cshift in ((0,1,-1) if any(c.ends[E]['ang'] is not None for E in 'xy') else (0,)):
            for p1 in (0,1):
                for p2 in (0,1):
                    for mk in ('marg','margn'):
                        for o in (0,1):
                            desc=base[:2]+(cshift,)+base[3:6]+(p1,p2,mk,o)+base[10:]
                            if desc in seen: continue
                            seen.add(desc); ne+=1
                            r=c.evaluate(desc)
                            if r is not None: res.append((r[0],desc))
    res.sort()
    out[key]=(c.signature(),res[:40])
    print(key,c.signature(),'n_eval',ne,'found',len(res),'time',round(time.time()-t0,1),res[0] if res else None,flush=True)
    pickle.dump(out,open('off_'+tag+'.pkl','wb'))

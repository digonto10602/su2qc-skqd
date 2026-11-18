from base import *
import exp, itertools, sys
k=sys.argv[1]; step=int(sys.argv[2])
c=exp.Case2(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
(desc,sup),r=lib.choose(c)
base=r[0]; print(k,'base',base,desc,flush=True)
desc=tuple(desc)+((0,)*(13-len(desc)))
subs=[(desc[10],desc[11])]
res=[]; n=0; t0=time.time()
for sub,perm in subs:
  for bell in (0,1):
    for ph in itertools.product(range(0,8,step),repeat=5):
        d2=desc[:3]+(0,bell)+desc[5:10]+(sub,perm,desc[12],None,('m4','m4'),ph)
        rr=c.evaluate(d2,maxs=1); n+=1
        if rr is not None: res.append((rr[0],sub,perm,bell,ph))
  print(sub,perm,n,len(res),min(res)[:1] if res else None,round(time.time()-t0),flush=True)
res.sort()
for x in res[:10]: print(x)

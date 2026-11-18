from base import *
import exp, itertools, sys
k=sys.argv[1]
c=exp.Case2(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
(desc,sup),r=lib.choose(c)
base=r[0]
desc=tuple(desc)+((0,)*(13-len(desc)))
ends=[E for E in 'xy' if c.ends[E]['ang'] is not None]
impls=sys.argv[2].split(',')
t0=time.time(); n=0
res=[]
for c2 in itertools.product(impls, repeat=len(ends)):
    cc=dict(zip(ends,c2)); c2t=(cc.get('x','m4'),cc.get('y','m4'))
    best=None
    for gi in [None]+list(range(len(exp.GAD))):
      for sub in ((),(0,),(1,),(2,),(3,),(0,2),(1,3),(0,3),(1,2)):
        for perm in itertools.permutations(range(len(sub)+1)):
          for cshift in (0,1):
           for gz in range(4):
            for orient in (0,1):
              d2=(desc[0],desc[1],cshift,gz,desc[4],desc[5],desc[6],desc[7],desc[8],orient,sub,perm,desc[12],gi,c2t)
              rr=c.evaluate(d2,maxs=1); n+=1
              if rr is not None:
                  res.append((rr[0],lib._cx_cost(rr[1]),d2))
                  if best is None or rr[0]<best[0]: best=(rr[0],d2)
    print(k,c2t,best,round(time.time()-t0,1),n,flush=True)
res.sort(key=lambda x:x[0])
print(k,'base',base,'best',res[:5])

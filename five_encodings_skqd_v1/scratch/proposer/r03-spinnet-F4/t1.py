from base import *
import exp, itertools
best0={}
# parent descs
for k in ['2x3-hop0','2x3-hop2','2x3-hop3','2x3-hop4','2x4-hop3','2x4-hop5','2x3-hop5']:
    c=exp.Case2(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
    (desc,sup),r=lib.choose(c)
    base=r[0]
    desc=tuple(desc)+((0,)*(13-len(desc)))
    res=[]
    ends=[E for E in 'xy' if c.ends[E]['ang'] is not None]
    impls=['m4','zL+','zL-','zg+','zg-']
    t0=time.time()
    for c2 in itertools.product(impls, repeat=len(ends)):
        cc=dict(zip(ends,c2)); c2t=(cc.get('x','m4'),cc.get('y','m4'))
        for gi in [None]+list(range(len(exp.GAD))):
          for sub in ((),(0,),(1,),(2,),(3,),(0,2),(1,3),(0,3),(1,2)):
            for perm in itertools.permutations(range(len(sub)+1)):
              for cshift in (0,1):
                for gz in (desc[3],):
                  for orient in (desc[9],):
                   for p1 in (desc[6],):
                    for p2 in (desc[7],):
                      d2=(desc[0],desc[1],cshift,gz,desc[4],desc[5],p1,p2,desc[8],orient,sub,perm,desc[12],gi,c2t)
                      rr=c.evaluate(d2,maxs=1)
                      if rr is not None: res.append((rr[0],d2))
    res.sort(key=lambda x:x[0])
    print(k, 'base',base, 'best', res[:3], len(res), round(time.time()-t0,1), flush=True)

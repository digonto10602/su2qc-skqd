from base import *
import exp, itertools, sys
# replace each CH in the frame by Clifford alternatives and test alignment
ALT=[]
for g in ('cx','cz'):
    for pre in ((),('h',),('s',),('sdg',)):
        for post in ((),('h',),('s',),('sdg',)):
            ALT.append((g,pre,post))
def variants(ops):
    idx=[i for i,o in enumerate(ops) if o[0]=='ch']
    for i in idx:
        c_,t_=ops[i][1],ops[i][2]
        for g,pre,post in ALT:
            for tgt_pre in (t_,c_):
              for tgt_post in (t_,c_):
                rep=[(p,tgt_pre) for p in pre]+[(g,c_,t_)]+[(p,tgt_post) for p in post]
                yield i,(g,pre,post,tgt_pre,tgt_post),ops[:i]+rep+ops[i+1:]
for k in sys.argv[1:]:
    c=exp.Case2(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
    (desc,sup),r=lib.choose(c)
    F=r[1]; nq=r[2]
    cand=sorted(set(c.btw+list(range(c.n,nq))+c.xo+c.yo))
    found=[]
    for i,v,ops in variants(F):
        a=lib.align(c.states,c.h,ops,nq,c.L,cand,1)
        if a is not None: found.append((2*lib._cx_cost(ops)+a[0],i,v))
    print(k,r[0],sorted(found)[:5],flush=True)

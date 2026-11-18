from solveW import *
import time
tr0,ph0=run_classical(OLD, st)
base=TAUp+FLAGS
ops=base+WCORE
def ok(ops2, even=True):
    vp=[(t,w) for t in range(0,len(ops2)+1) for w in range(7)]
    A,r,_,_=build_system(ops2,vp,np.zeros(80,dtype=np.int64),even,(tr0,ph0))
    return solve_mod8(A,r)
t0=time.time()
print('none', ok(ops) is not None, ok(ops,False) is not None, time.time()-t0)
pairs=list(itertools.combinations(range(9),2))
res=[]
for pos in range(len(ops)+1):
    for p in pairs:
        for kd in ['cz','cs']:
            o2=ops[:pos]+[(kd,)+p]+ops[pos:]
            if ok(o2) is not None: res.append((pos,kd,p))
print(len(res), res[:20], time.time()-t0)

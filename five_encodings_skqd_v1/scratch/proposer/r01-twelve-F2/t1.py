import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, cmath
from sim import *; from circ import *
from fenc.compress import tasks
def cases():
    for c in tasks.get('twelve-hop').cases('full'):
        yield c
eflag=[('cx',Y0,Y1),('x',X1),('x',Y1),('rccx',X1,Y1,A2),('x',X1),('x',Y1),('cx',Y0,Y1)]
def core(theta, strong=[]):
    pre=tauf+flag+W+D+CH
    rot=[('h',QJ)]+walsh_mux(QJ,[M,MP,A2],lambda c: theta if c==(0,0,0) else 0.0)+[('h',QJ)]
    return pre+eflag+rot+inv(eflag)+inv(pre)
def full(ctx,strong_fn=None):
    phi=cmath.phase(ctx.eta)
    ops=[('p',-phi,X0),('p',-phi,X1)]+core(ctx.theta)+(strong_fn(ctx.theta) if strong_fn else [])+[('p',phi,X0),('p',phi,X1)]
    return ops
if __name__=='__main__':
    for c in cases():
        ctx=c.context(0.37)
        ops=full(ctx)
        err,bad=check(ops,ctx,2)
        S=np.asarray(ctx.states)
        print(c.key, 'err',err,'nbad',len(bad),'cx',cx_count(ops))
        from data import desc
        print(sorted(set(desc(S[i]) for i in bad))[:12])

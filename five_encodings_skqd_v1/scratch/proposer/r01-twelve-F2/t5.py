import sys; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
import numpy as np, cmath, itertools
from sim import *; from circ import *
from fenc.compress import tasks
A3=9
eflag=[('cx',Y0,Y1),('x',X1),('x',Y1),('rccx',X1,Y1,A2),('x',X1),('x',Y1),('cx',Y0,Y1)]
sflag=[('rccx',A1,A2,A3)]
Sfr=[('ch',QJ,M),('ch',QJ,MP),('x',QJ),('ch',QJ,X0),('x',QJ),('x',MP),('rccx',M,MP,QJ),('x',MP)]
def core(theta, alpha, sgn):
    strong=Sfr+[('p',alpha,M),('h',M)]+walsh_mux(M,[X0,QJ,A3],lambda c: sgn*2*theta if c==(0,0,1) else 0.0)+[('h',M),('p',-alpha,M)]+inv(Sfr)
    pre=tauf+flag+eflag
    wk=W+D+CH
    rot=[('h',QJ)]+walsh_mux(QJ,[M,MP,A2],lambda c: theta if c==(0,0,0) else 0.0)+[('h',QJ)]
    return pre+sflag+strong+inv(sflag)+wk+rot+inv(wk)+inv(pre)
def full(ctx,alpha,sgn):
    phi=cmath.phase(ctx.eta)
    return [('p',-phi,X0),('p',-phi,X1)]+core(ctx.theta,alpha,sgn)+[('p',phi,X0),('p',phi,X1)]
if __name__=='__main__':
    for c in tasks.get('twelve-hop').cases('full'):
        ctx=c.context(0.37)
        for alpha,sgn in itertools.product([0,np.pi/2,np.pi,-np.pi/2],[1,-1]):
            ops=full(ctx,alpha,sgn)
            err,bad=check(ops,ctx,3)
            if err<1e-8 or c.key=='eta=+1': print(c.key,alpha,sgn,'err',err,'nbad',len(bad),'cx',cx_count(ops))

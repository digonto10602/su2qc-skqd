import sys, math, importlib.util
from pfix import *
spec=importlib.util.spec_from_file_location('pp','p004b.py'); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
X0,X1,Y0,Y1,MP,M,QJ=range(7); A2=7
def raw(ctx, variant):
    th=float(ctx.theta); phi=math.atan2(ctx.eta.imag,ctx.eta.real)
    flags=[("x",X1),("x",Y1),("rccx",X1,Y1,A2),("x",X1),("x",Y1)]
    sfn=lambda c: 2*th if c==(1,0,1) else 0.0
    smux=[("rccx",Y0,A2,M) if g==("cx","A3",M) else g for g in P._mux(M,[X0,QJ,"A3"],sfn)]
    strong=P.GSTRONG+[("cz",Y0,QJ)]+P.SCONJ+smux+P._inv(P.SCONJ)+P._inv(P.GSTRONG)
    wfn=lambda c: th if c==(0,0,1) else 0.0
    rot=[("h",QJ)]+P._mux(QJ,[M,A2,MP],wfn,closing=False)+[("h",QJ)]
    wf=variant['wf']
    pre=P.TAU+flags
    core=pre+wf+strong+[("ch",QJ,M)]+rot+P._inv(wf+[("ch",QJ,M)])+P._inv(pre)
    ops=[("p",-phi,X0),("p",-phi,X1)]+core+[("p",phi,X0),("p",phi,X1)]
    nL=2+len(pre)+len(wf); nR=len(ops)-nL
    return ops,nL,nR
def rc3(order):
    q=[(QJ,0),(X1,1),(Y0,1)]; q=[q[i] for i in order]
    neg=[("x",w) for w,n in q if n]
    return neg+P._rc3x(q[0][0],q[1][0],q[2][0],X0)+neg
WF0=[("s",0),("s",5),("cz",1,6),("cx",4,0),("rccx",0,6,5),("s",5),("rccx",1,5,0),("cx",2,0),("x",0),("x",6),("rccx",6,0,4),("x",0),("x",6),"RC3",("x",3),("rccx",3,5,4),("x",3),("cx",0,4)]
def mkwf(order):
    out=[]
    for g in WF0:
        if g=="RC3": out+=rc3(order)
        else: out.append(g)
    return out
if __name__=='__main__':
    cs=ctxs('full',0.37)+ctxs('full',-0.91)
    import itertools
    for order in [(1,2,0),(2,1,0)]:
        v={'wf':mkwf(order)}
        ops,nL,nR=raw(cs[0],v)
        sol=solve(lambda c: raw(c,v)[0], 8, cs, range(0,nL+1), range(nR,len(ops)+1), range(8), verbose=False)
        print(order, sol)

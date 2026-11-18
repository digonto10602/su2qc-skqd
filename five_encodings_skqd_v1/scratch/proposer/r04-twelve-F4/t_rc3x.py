from v4 import *
import v4, itertools, sys
cs=ctxs('full',0.37)+ctxs('full',-0.91)
def rc3x(q0,q1,q2,t):
    return [('h',t),('t',t),('cx',q2,t),('tdg',t),('h',t),('cx',q0,t),('t',t),('cx',q1,t),('tdg',t),('cx',q0,t),('t',t),('cx',q1,t),('tdg',t),('h',t),('t',t),('cx',q2,t),('tdg',t),('h',t)]
WF0=[g for k,g in enumerate(v4.WFRAME) if k!=2]
def mkwf(order, inv_second):
    out=[]
    for g in WF0:
        if g==('rccx',6,A1,0):
            q=[(6,0),(1,1),(2,1)]  # (wire, negated)
            q=[q[i] for i in order]
            pre=[('x',w) for w,n in q if n]
            out+=pre+rc3x(q[0][0],q[1][0],q[2][0],0)+pre
        else: out.append(g)
    return out
base_parts=v4.parts
def parts2(th,o):
    pre,wf,strong,rot=base_parts(th,o)
    pre=[g for g in pre if g not in (("rccx",A2,Y0,A3),("rccx",X1,Y0,A1))]
    strong=[("rccx",Y0,A2,M) if g==("cx",A3,M) else g for g in strong]
    strong=strong[:7]+[("cz",Y0,QJ)]+strong[7:]
    return pre,wf,strong,rot
v4.parts=parts2
o={'wopen':1,'wctrl':[M,A2,MP]}
res=[]
for order in itertools.permutations(range(3)):
    v4.WFRAME=mkwf(order,False)
    nL,nR,tot=layout(o)
    sol=solve(lambda c: build(c,o), 10, cs, range(0,nL+1), range(nR,tot+1), [0,1,2,3,4,5,6,8], verbose=False)
    print(order, sol is not None, cxc(build(cs[0],o)), sol, flush=True)

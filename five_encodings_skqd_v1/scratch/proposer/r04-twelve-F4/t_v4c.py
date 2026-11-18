from v4 import *
import v4
cs=ctxs('full',0.37)+ctxs('full',-0.91)
WF0=list(WFRAME)
v4.WFRAME=[g for k,g in enumerate(WF0) if k!=2]
base_parts=v4.parts
def parts2(th,o):
    pre,wf,strong,rot=base_parts(th,o)
    if o.get('a3trick'):
        pre=[g for g in pre if g!=("rccx",A2,Y0,A3)]
        strong=[("rccx",Y0,A2,M) if g==("cx",A3,M) else g for g in strong]
        if o.get('czpos') is not None:
            strong=strong[:o['czpos']]+[("cz",Y0,QJ)]+strong[o['czpos']:]
    return pre,wf,strong,rot
v4.parts=parts2
for o in [{'wopen':1,'wctrl':[M,A2,MP]}, {'wopen':1,'wctrl':[M,A2,MP],'a3trick':1}]+[{'wopen':1,'wctrl':[M,A2,MP],'a3trick':1,'czpos':p} for p in (0,7,len(GSTRONG)+2+len(mux(M,[0,1,2],lambda c:0))+2)]:
    nL,nR,tot=layout(o)
    sol=solve(lambda c: build(c,o), 10, cs, range(0,nL+1), range(nR,tot+1), range(10), verbose=True)
    print(o, cxc(build(cs[0],o)), 'sol', sol)

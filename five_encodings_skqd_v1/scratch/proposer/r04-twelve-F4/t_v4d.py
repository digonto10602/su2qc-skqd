from v4 import *
import v4, itertools
cs=ctxs('full',0.37)+ctxs('full',-0.91)
WF0=list(WFRAME)
v4.WFRAME=[g for k,g in enumerate(WF0) if k!=2]
base_parts=v4.parts
def parts2(th,o):
    pre,wf,strong,rot=base_parts(th,o)
    pre=[g for g in pre if g!=("rccx",A2,Y0,A3)]
    out=[]; k=0
    for g in strong:
        if g==("cx",A3,M):
            out.append(("rccx",Y0,A2,M) if o['ord'][k%len(o['ord'])]==0 else ("rccx",A2,Y0,M)); k+=1
        else: out.append(g)
    strong=out
    for (pos,gate) in o.get('extra',[]):
        strong=strong[:pos]+[gate]+strong[pos:]
    return pre,wf,strong,rot
v4.parts=parts2
for sct in [[X0,QJ,A3],[QJ,X0,A3]]:
  for ordr in itertools.product((0,1),repeat=2):
    o={'wopen':1,'wctrl':[M,A2,MP],'ord':ordr,'sctrl':list(sct)}
    nL,nR,tot=layout(o)
    sol=solve(lambda c: build(c,o), 10, cs, range(0,nL+1), range(nR,tot+1), range(10), verbose=False)
    print(sct,ordr, cxc(build(cs[0],o)), 'sol', sol is not None)

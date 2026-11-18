from v4 import *
import itertools
cs=ctxs('full',0.37)+ctxs('full',-0.91)
WF0=list(WFRAME)
import v4
opts=[]
for i in (2,3):
    opts.append(('dropcz%d'%i,{'drop':[i]}))
for perm in itertools.permutations([MP,M,A2]):
    opts.append(('wopen',{'wopen':1,'wctrl':list(perm)}))
for perm in itertools.permutations([X0,QJ,A3]):
    opts.append(('sopen',{'sopen':1,'sctrl':list(perm)}))
for name,o in opts:
    if 'drop' in o:
        v4.WFRAME=[g for k,g in enumerate(WF0) if k not in o['drop']]
    else: v4.WFRAME=WF0
    nL,nR,tot=layout(o)
    sol=solve(lambda c: build(c,o), 10, cs, range(0,nL+1), range(nR,tot+1), range(10), verbose=False)
    print(name,o, cxc(build(cs[0],o)), 'sol', sol)

from v4 import *
cs=ctxs('full',0.37)+ctxs('full',-0.91)
for o in [{}, {'nocz':1}, {'wopen':1}, {'sopen':1},{'sopen':1,'sctrl':[X0,A3,QJ]}]:
    nL,nR,tot=layout(o)
    sol=solve(lambda c: build(c,o), 10, cs, range(0,nL+1), range(nR,tot+1), range(10), verbose=True)
    print(o, cxc(build(cs[0],o)), 'sol', sol)

from wb import *
c = ctx(1)
x0,x1,y0,y1,qmp,qm,qj = range(7)
def W1p():
    C = Circ(7)
    C.cx(x0,x1).cx(y0,y1).cx(x0,y0)
    C.mch([x1,y1], x0, '00')
    C.cx(x0,y0)
    C.cx(qm,x0).cx(qmp,y0)
    C.mch([qj,x1], qm, '11')
    C.mch([qj,y1], qmp, '11')
    return C
C = W1p()
Hp, comps, V = analyze(C, c, show=False)
print('wires: x0 x1 y0 y1 qmp qm qj')
for comp in comps:
    if len(comp)!=2: print('BAD', comp); continue
    a,b = comp
    if (a>>6)&1: a,b=b,a
    print(bs(a), bs(b), 'diff', bs(a^b), np.round(Hp[a,b].real,3))
occ = np.where(np.abs(V).sum(1)>1e-9)[0]
print('occupied qj=0:', [bs(s) for s in occ if not (s>>6)&1])

from wb import *
import sys
c = ctx(1)
x0,x1,y0,y1,qmp,qm,qj = range(7)
def W():
    C = Circ(7)
    C.cx(x0,x1).cx(y0,y1).cx(x0,y0)
    C.mch([x1,y1], x0, '00')
    C.cx(x0,y0)
    C.cx(qm,x0).cx(qmp,y0)
    C.mch([qj,x1], qm, '11')
    C.z(qmp)
    C.mch([qj,y1], qmp, '11')
    C.mcx_([x1,x0], qm, '11')
    C.mcx_([y1,y0], qmp, '01')   # ctrl_state big-endian: y0=0 (first char -> last ctrl)... careful
    return C
C = W()
Hp, comps, V = analyze(C, c, show=False)
out=[]
for comp in comps:
    if len(comp)!=2: print('BAD', [bs(a) for a in comp]); continue
    a,b = comp
    if (a>>6)&1: a,b=b,a
    out.append(f"{bs(a)} {bs(b)}")
    print(bs(a), bs(b), 'diff', bs(a^b), np.round(Hp[a,b],3))
open(sys.argv[1],'w').write('\n'.join(out)+'\n')

# angle tables for frame variants: returns dict cell(6-bit int over x0..qm) -> angle/theta, check pairs diff qj
from wb import *
import t7
x0,x1,y0,y1,qmp,qm,qj = range(7)
def Wbase():
    C = t7.W(); C.ops = C.ops[:-2]; return C
def variant(tq, tm, gmode):
    C = Wbase()
    if tq: C.mcx_([y1,y0], qmp, '01')
    if tm: C.mcx_([x1,x0], qm, '11')
    if gmode=='b':   # toggle x0,y0 when qj=1,x1=0,y1=0
        C.mcx_([qj,x1,y1], x0, '001'); C.mcx_([qj,x1,y1], y0, '001')
    elif gmode=='c':
        C.mcx_([qj,x1,y1], x0, '000'); C.mcx_([qj,x1,y1], y0, '000')
    return C
def table(C, k=1, theta=1.0):
    c = ctx(k)
    Hp, comps, V = analyze(C, c, show=False)
    ang = {}
    for comp in comps:
        assert len(comp)==2
        a,b = comp
        assert a^b == 1<<qj, (bs(a),bs(b))
        u = a & 63
        # exp(-i theta h): h = kappa X on pair (real) -> Rx(2 kappa theta)
        kap = Hp[a|0, a|64] if not (a>>6)&1 else Hp[b,a]
        ang[u] = 2*kap.real
    return ang
if __name__=='__main__':
    for tq in (0,1):
        for tm in (0,1):
            for g in ('b','c'):
                t = table(variant(tq,tm,g))
                print(tq,tm,g, sorted((bs(u,6),round(v,3)) for u,v in t.items()))

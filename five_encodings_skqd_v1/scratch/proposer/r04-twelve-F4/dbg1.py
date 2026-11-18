from chains import *
from gf2 import *
def fn(mask,s): return par(mask & int(s))
mX=0b11; mY=0b1100; mj=1<<6; me0=0b0110101
rows=[0b10001,0b100,0b1,mX,mY,mj,me0]
def mp(s,tof=True):
    v=[fn(r,s) for r in rows]
    if tof:
        if v[3]==0: v[1]^=v[0]
        if v[4]==0: v[2]^=v[0]
    return v
nm='b c d X Y j e'.split()
for C,L in WEAK:
    print('C',mp(C),' L',[(mp(l),round(g*2.83)) for l,g in L], [ [a^b for a,b in zip(mp(L[0][0],False),mp(L[1][0],False))]])
print()
def toint(v): return sum(b<<k for k,b in enumerate(v))
cls={}
for C,L in WEAK:
    c=mp(C); (l0,g0),(l1,g1)=L
    a,b=mp(l0),mp(l1)
    if a[0]==1: a,b=b,a; g0,g1=g1,g0
    beta=0 if (g0>0)==(g1>0) else 1
    B=b if beta else a
    D=[x^y for x,y in zip(c,B)]
    k=(c[3],c[4])
    cls.setdefault(k,[]).append((c,B,D))
for k,v in cls.items():
    print('class XY of center',k)
    for c,B,D in v: print('   C',c,'B',B,'D',D)
    pairs=[(toint(c),toint(B)) for c,B,D in v]
    print('   affine:',solve_affine(pairs))

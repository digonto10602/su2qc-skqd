import itertools, sys
from chains import *
from gf2 import *
def fn(mask,s): return par(mask & int(s))
mX=0b11; mY=0b1100; mj=1<<6; me0=0b0110101
span4=[0]
for g in (mX,mY,mj,me0): span4=span4+[v^g for v in span4]
span3=[0]
for g in (mX,mY,mj): span3=span3+[v^g for v in span3]
b0=0b10001; c0=0b100; d0=0b1
res=[]
weak=[(int(C),[(int(l),g) for l,g in L]) for C,L in WEAK]
for sb in span4:
  for sc in span4:
    for sd in span4:
      for se in span3:
        for g1 in (0,1):
          for g2 in (0,1):
            rows=[b0^sb,c0^sc,d0^sd,mX^(mj if g1 else 0),mY^(mj if g2 else 0),mj,me0^se]
            if rank(rows)<7: continue
            def mp(s):
                v=[fn(r,s) for r in rows]
                # T1: c ^= b if (X-wire == g1)  ; T2: d ^= b if (Y-wire==g2)
                if v[3]==g1: v[1]^=v[0]
                if v[4]==g2: v[2]^=v[0]
                return sum(bit<<k for k,bit in enumerate(v))
            ok=True; pairs=[]
            for C,L in weak:
                (l0,g0),(l1,gg1)=L
                a,b=mp(l0),mp(l1)
                if a^b!=1: ok=False;break
                beta = 0 if (g0>0)==(gg1>0) else 1
                # leaf at b=0 has coupling? need sign of the leaf at b=0
                if a&1: a,b=b,a; g0,gg1=gg1,g0
                beta = 0 if (g0>0)==(gg1>0) else 1
                B = b if beta else a
                pairs.append((mp(C),B))
            if not ok: continue
            r=solve_affine(pairs)
            if r is None: continue
            res.append((r[0],sb,sc,sd,se,g1,g2))
res.sort()
print(len(res)); print(res[:20])
from collections import Counter
print(Counter(r[0] for r in res))

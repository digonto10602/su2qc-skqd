import itertools, sys, numpy as np
from chains import *
from gf2 import *
mX=0b11; mY=0b1100; mj=1<<6; me0=0b0110101
span4=[0]
for g in (mX,mY,mj,me0): span4=span4+[v^g for v in span4]
span3=[0]
for g in (mX,mY,mj): span3=span3+[v^g for v in span3]
b0=0b10001; c0=0b100; d0=0b1
weak=[(int(C),[(int(l),g) for l,g in L]) for C,L in WEAK]
# state list: C_i, L_i0, L_i1
st=[]; sg=[]
for C,L in weak:
    st+= [C, L[0][0], L[1][0]]; sg.append((L[0][1],L[1][1]))
st=np.array(st,dtype=np.int64)
def bitsof(mask):
    v=np.zeros(len(st),dtype=np.int64)
    for k in range(7):
        if (mask>>k)&1: v^=(st>>k)&1
    return v
# extra toffoli candidates over wires (1..6) excluding b(0) as control; target any except controls; include j(5) as control only
W=[1,2,3,4,5,6]
cands=[]
for u,v in itertools.combinations(W,2):
    for t in range(7):
        if t in (u,v) or t==5: continue
        for pu in (0,1):
            for pv in (0,1):
                cands.append((u,v,t,pu,pv))
print('cands',len(cands))
def score(V):
    # V: (n,7) bit matrix
    vals=(V*(1<<np.arange(7))).sum(1)
    C=vals[0::3]; L0=vals[1::3]; L1=vals[2::3]
    if np.any((L0^L1)!=1): return None
    Ds=[]
    for i in range(12):
        a,b_=L0[i],L1[i]; g0,g1=sg[i]
        if a&1: a,b_=b_,a; g0,g1=g1,g0
        beta=0 if (g0>0)==(g1>0) else 1
        B=b_ if beta else a
        Ds.append(int(C[i]^B))
    return Ds
best=[]
cnt=0
for sb in span4:
  for sc in span4:
    for sd in span4:
      for se in span3:
        for g1 in (0,1):
          for g2 in (0,1):
            rows=[b0^sb,c0^sc,d0^sd,mX^(mj if g1 else 0),mY^(mj if g2 else 0),mj,me0^se]
            if rank(rows)<7: continue
            V=np.stack([bitsof(r) for r in rows],1)
            m1=V[:,3]==g1; V[m1,1]^=V[m1,0]
            m2=V[:,4]==g2; V[m2,2]^=V[m2,0]
            Ds=score(V)
            nd=len(set(Ds))
            if nd<=2: best.append((nd,'none',sb,sc,sd,se,g1,g2))
            for (u,v,t,pu,pv) in cands:
                V2=V.copy()
                m=(V2[:,u]==pu)&(V2[:,v]==pv)
                V2[m,t]^=1
                Ds=score(V2)
                if Ds is None: continue
                nd=len(set(Ds))
                if nd<=2: best.append((nd,(u,v,t,pu,pv),sb,sc,sd,se,g1,g2))
            cnt+=1
    print(sb,cnt,len(best),flush=True)
best.sort(key=lambda r:r[0])
print(best[:30])

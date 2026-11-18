import sys, itertools; sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from pipe import *
odd=[(1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1),(1,1,1,0),(1,1,0,1),(1,0,1,1),(0,1,1,1)]
Q=[X0,X1,Y0,Y1]
def frame_ops(phx,phy,wv):
    ops=[('cx',M,X0),('cx',M,X1),('cx',MP,Y0),('cx',MP,Y1),('cx',QJ,phx),('cx',QJ,phy)]
    # canonical: choose pivot wire p in support of wv; make w-bit = wv.x on wire p, then cx p -> others
    p=[Q[k] for k in range(4) if wv[k]][0]
    for k in range(4):
        if wv[k] and Q[k]!=p: ops.append(('cx',Q[k],p))
    for q in Q:
        if q!=p: ops.append(('cx',p,q))
    return ops,p
def analyze(phx,phy,wv,verbose=False):
    ops,p=frame_ops(phx,phy,wv)
    tw=[q for q in Q if q!=p]
    blocks={}
    for c,ls in weak:
        Cs=apply(ops,int(S[c])); L=[apply(ops,int(S[l])) for l in ls]
        tau=tuple(bit(Cs,w) for w in tw)
        cc=bit(Cs,p)
        assert all(tuple(bit(x,w) for w in tw)==tau for x in L)
        assert bit(Cs,M)==0 and bit(Cs,MP)==0
        d1=L[0]^L[1]
        cls={1<<p:'w',1<<M:'m',1<<MP:'mp'}[d1]
        blocks.setdefault(tau,{})[cc]=(cls,[(bit(x,p),bit(x,M),bit(x,MP)) for x in L])
    res={}
    for tau,bd in blocks.items():
        cls=bd[0][0]; assert bd[1][0]==cls
        # offsets after generic pipeline: compute leaf (w,m,mp) after pipeline for each c
        out={}
        for cc,(cl,Ls) in bd.items():
            Ls2=[]
            for (w,m,mp) in Ls:
                mp^=m
                if cls=='m': m^=mp
                # J: swap w,m (j1)
                w,m=m,w
                if cls=='w': m,mp=mp,m
                Ls2.append((w,m,mp))
            # leaves should differ in mp only
            assert Ls2[0][:2]==Ls2[1][:2], (tau,cls,Ls,Ls2)
            out[cc]=Ls2[0][:2]
        offw=out[0][0]^0; offm=out[0][1]
        assert out[1][0]==1^offw and out[1][1]==offm, (tau,out)
        res[tau]=(cls,offw,offm)
    return res
def affine_ok(taus_val):
    # taus_val: dict tau->0/1 required; check affine function exists
    for coef in itertools.product((0,1),repeat=4):
        if all((sum(a*b for a,b in zip(coef[:3],t))+coef[3])%2==v for t,v in taus_val.items()): return coef
    return None
best=[]
for phx in (X0,X1):
  for phy in (Y0,Y1):
    for wv in odd:
        try: r=analyze(phx,phy,wv)
        except AssertionError as e: print('fail',phx,phy,wv,e); continue
        fm=affine_ok({t:int(v[0]=='m') for t,v in r.items()})
        fw=affine_ok({t:int(v[0]=='w') for t,v in r.items()})
        ow=affine_ok({t:v[1] for t,v in r.items()}); om=affine_ok({t:v[2] for t,v in r.items()})
        nw=sum(v[1] for v in r.values()); nm=sum(v[2] for v in r.values())
        print(phx,phy,wv,'Fm',fm is not None,'Fw',fw is not None,'offw',nw,ow is not None,'offm',nm,om is not None, sorted(r.items()))

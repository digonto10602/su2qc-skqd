from parentP import *
from z8 import smith_left, v2
import pickle, sys
VCCZ=('vph', lambda c: 4*(1-bit(c,1))*bit(c,3)*bit(c,4))
VCZ=('vph', lambda c: 4*bit(c,6)*bit(c,0))
tail=[VCCZ,VCZ]
PAIRS=[(s,comp[0]) for comp in COMPS for s in comp[1:]]
PA=np.array([p[0] for p in PAIRS]); PB=np.array([p[1] for p in PAIRS])
def modvec(d): return np.array([8 if x%8==0 else 2**v2(x) for x in d])
def extras(ops):
    pos,_=trace(ops)
    names=[];cols=[];ecs=[]
    for p,codes in enumerate(pos):
        for a in range(7):
            for b in range(a+1,7):
                q=bit(codes,a)*bit(codes,b)
                names.append(('cz',p,a,b)); cols.append(4*q); ecs.append(1)
                names.append(('cs',p,a,b)); cols.append(2*q); ecs.append(2)
    C=np.array(cols).T
    return names,(C[PA]-C[PB])%8,np.array(ecs)
sp0=np.array((0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0))
res=pickle.load(open(sys.argv[1],'rb'))
best=res[0][0]
targets=[np.array(r[2]) for r in res if r[0]<=best+int(sys.argv[2])]
print('targets',len(targets))
for kinds in itertools.product(['rccx','rccxc'],repeat=5):
  for sw in itertools.product([0,1],repeat=5):
    ops=P_ops(list(kinds))
    ti=[i for i,o in enumerate(ops) if o[0]=='tof']
    for j,i in enumerate(ti):
        if sw[j]: ops[i]=swapc(ops[i])
    A,r,names=system2(ops+tail,signflip=False)
    U,d=smith_left(A); mv=modvec(d)
    en,E,ecs=extras(ops+tail); UE=(U@E)%8
    nc=len(COMPS)
    # sign columns
    Sg=[]
    for ci,comp in enumerate(COMPS):
        col=[]
        for c2,comp2 in enumerate(COMPS):
            for s in comp2[1:]:
                col.append(4*((s in CENT)-(comp2[0] in CENT)) if c2==ci else 0)
        Sg.append(col)
    Sg=np.array(Sg).T%8
    for ti_,T in enumerate(targets):
        sv=(sp0+T)%2
        rr=(r-Sg@sv)%8; Ur=(U@rr)%8
        if ((Ur%mv)==0).all(): print('FREE',kinds,sw,ti_,res[[tuple(x[2]) for x in res].index(tuple(T))][0],flush=True); continue
        for t in range(1,8):
            ok=(((Ur[:,None]-t*UE)%8)%mv[:,None]==0).all(axis=0)
            for idx in np.nonzero(ok)[0]:
                if ecs[idx]==1: print('CZ',kinds,sw,ti_,en[idx],t,flush=True)

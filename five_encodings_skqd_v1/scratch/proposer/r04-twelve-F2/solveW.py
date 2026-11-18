import numpy as np, itertools
from phase import *
from lib import hmat
X0,X1,Y0,Y1,MP,M,QJ=range(7); A1,A2=7,8
st,h=hmat('etap1')
st=np.array(st,dtype=np.int64)
comps=chains(h,st)
weak=[c for c in comps if len(c)==3]; strong=[c for c in comps if len(c)==6][0]
def sgn8(a,b): return 0 if h[a,b].real>0 else 4
TAUp=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",MP,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0)]
FLAGS=[("x",X1),("x",Y0),("rccx",X1,Y0,A1),("x",Y0),("x",Y1),("rccx",X1,Y1,A2),("x",X1),("x",Y1)]
WCORE=[('rccx',0,6,5),('rccx',1,5,0),('cx',2,0),('x',0),('x',6),('rccx',6,0,4),('x',0),('x',6),
       ('rccx',6,A1,0),('x',3),('rccx',3,5,4),('x',3),('cx',0,4)]
OLD=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]+FLAGS+\
    [('s', 0), ('s', 5), ('cz', 0, 2), ('cz', 1, 6), ('cx', 4, 0), ('rccx', 0, 6, 5), ('s', 5),
          ('rccx', 1, 5, 0), ('cx', 2, 0), ('x', 0), ('x', 6), ('rccx', 6, 0, 4), ('x', 0), ('x', 6),
          ('rccx', 6, A1, 0), ('x', 3), ('rccx', 3, 5, 4), ('x', 3), ('cx', 0, 4)]
def classify(ops):
    """center/leaf structure after ops; returns dict for weak chains"""
    traj,ph=run_classical(ops, st)
    return traj,ph
def build_system(ops, varpos, extras_ph, even=True, strong_ref=None):
    """ops: classical frame (no free phases). varpos: list of (t,w). extras_ph: fixed extra phase per code (Z/8).
       unknowns: k[(t,w)] (multiplied by 2 if even), A (weak coupling phase), a,b (strong).
       returns (A_mat, rhs, names)"""
    traj,ph=run_classical(ops, st); ph=(ph+extras_ph)%8
    mul=2 if even else 1
    Fv=np.zeros((80,len(varpos)),dtype=np.int64)
    for j,(t,w) in enumerate(varpos): Fv[:,j]=mul*((traj[t]>>w)&1)
    rows=[]; rhs=[]
    nv=len(varpos)
    # extra unknowns: A
    for c in weak:
        # center = the one with 2 neighbours
        cen=[i for i in c if np.sum(abs(h[i,c])>1e-12)==2][0]; lv=[i for i in c if i!=cen]
        for l in lv:
            # phi_c - phi_l + s - A = 0
            row=np.concatenate([Fv[cen]-Fv[l],[-1,0,0]]); rows.append(row); rhs.append(-(ph[cen]-ph[l]+sgn8(cen,l)))
    if strong_ref is not None:
        tr0,ph0=strong_ref
        cen=[i for i in strong if np.sum(abs(h[i,strong])>1e-12)==4]; mids=[i for i in strong if i not in cen]
        for grp,col in ((cen,1),(mids,2)):
            for i in grp:
                e=np.zeros(nv+3,dtype=np.int64); e[:nv]=Fv[i]; e[nv+col]=-1
                rows.append(e); rhs.append(-(ph[i]-ph0[i]))
    return np.array(rows)%8, np.array(rhs)%8, traj, ph
if __name__=='__main__':
    tr0,ph0=run_classical(OLD, st)
    base=TAUp+FLAGS
    ops=base+WCORE
    # check final slots identical
    tr,ph=run_classical(ops,st)
    print('same slots', (tr[-1]==tr0[-1]).all())
    T=len(ops)
    varpos=[(t,w) for t in range(len(base),T+1) for w in range(7)]
    for even in [True,False]:
        A,r,_,_=build_system(ops,varpos,np.zeros(80,dtype=np.int64),even,(tr0,ph0))
        k=solve_mod8(A,r)
        print('even',even,'solvable',k is not None)
    # with extra cz options at the start of W
    pairs=list(itertools.combinations(range(9),2))
    for npair in [1,2]:
        found=[]
        for P in itertools.combinations(pairs,npair):
            for kinds in itertools.product(['cz','cs'],repeat=npair):
                for pos in [len(base)]:
                    ex=[(kd,)+p for kd,p in zip(kinds,P)]
                    ops2=ops[:pos]+ex+ops[pos:]
                    vp=[(t,w) for t in range(len(base),len(ops2)+1) for w in range(7)]
                    A,r,_,_=build_system(ops2,vp,np.zeros(80,dtype=np.int64),True,(tr0,ph0))
                    if solve_mod8(A,r) is not None: found.append(ex)
        print(npair, len(found), found[:10])
        if found: break

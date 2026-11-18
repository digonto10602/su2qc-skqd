import numpy as np, itertools
from phase import run_classical
from lib import hmat
from solveW import TAUp, FLAGS, WCORE, weak, strong, st, h
X0,X1,Y0,Y1,MP,M,QJ=range(7); A1,A2=7,8
st=np.array(st,dtype=np.int64)
cen_of={}
for c in weak:
    cen=[i for i in c if np.sum(abs(h[i,c])>1e-12)==2][0]
    cen_of[tuple(c)]=cen
blk=lambda x: ((x>>1)&1, (x>>2)&1, (x>>3)&1)
weak_idx=set(i for c in weak for i in c)
def pred(ops):
    tr,_=run_classical(ops,st); f=tr[-1]
    b=lambda i,w: (int(f[i])>>w)&1
    for c in weak:
        cen=cen_of[tuple(c)]; lv=[i for i in c if i!=cen]
        if not (b(cen,QJ)==0 and b(cen,MP)==1 and b(cen,M)==0 and b(cen,A2)==0): return False
        for l in lv:
            if not (b(l,QJ)==1 and b(l,MP)==1 and b(l,X0)==b(cen,X0)): return False
        if b(lv[0],M)==b(lv[1],M): return False
    # all other states of weak blocks (A2=0) must be at mp=0 (qj=1) or qj=0 & not cell
    for i in range(80):
        if i in weak_idx: continue
        if b(i,A2)==0:
            if b(i,MP)==1 and (b(i,M)==0 or b(i,QJ)==1): return False
    return True
if __name__=='__main__':
    print('base',pred(TAUp+FLAGS+WCORE))
    # replace A1 toffoli by alternatives
    ia=[i for i,o in enumerate(WCORE) if o[0]=='rccx' and A1 in o][0]
    lits=[X0,X1,Y0,Y1,MP,M,QJ,A2]
    alts=[]
    for c1,c2 in itertools.combinations(lits,2):
        for t in [X0,MP,M]:
            if t in (c1,c2): continue
            for p1 in (0,1):
                for p2 in (0,1):
                    g=[('x',c1)]*(1-p1)+[('x',c2)]*(1-p2)
                    alts.append(g+[('rccx',c1,c2,t)]+g)
    print(len(alts))
    for a in alts:
        W=WCORE[:ia]+a+WCORE[ia+1:]
        if pred(TAUp+FLAGS+W): print('repl',a)
    # replace + extra cx anywhere
    cxs=[('cx',c,t) for c in lits for t in [X0,MP,M] if c!=t]
    for a in alts:
        W0=WCORE[:ia]+a+WCORE[ia+1:]
        for pos in range(len(W0)+1):
            for g in cxs:
                W=W0[:pos]+[g]+W0[pos:]
                if pred(TAUp+FLAGS+W): print('repl+cx',a,pos,g)

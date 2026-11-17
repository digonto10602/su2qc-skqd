import sys, time, itertools
sys.path.insert(0,'scratch/builder3')
from search_site import *
rows=interior_table()
def stage1(code):  # CX(l12->lv1), CX(l12->l2v)
    l12=code&1; 
    if l12: code^= (1<<2)|(1<<1)
    return code
start=tuple(stage1(to_int(r[0])) for r in rows)
# wires: 0=P 1=F2 2=F1 3=a 4=b 5=c ; targets only on wires T=(0,3,4,5)
Tw=(0,3,4,5)
gs=[]
for t in Tw:
    gs.append(('x',(t,),0))
    for c in range(6):
        if c!=t: gs.append(('cx',(c,t),1))
    for c1 in range(6):
        for c2 in range(c1+1,6):
            if t not in (c1,c2): gs.append(('ccx',(c1,c2,t),6))
print(len(gs))
def layers(s0,depth):
    best={s0:(0,None)}   # state -> (cost, (prev, gate))
    frontier=[s0]
    for d in range(depth):
        nf=[]
        for st in frontier:
            c0=best[st][0]
            for g in gs:
                ns=apply(g,st); nc=c0+g[2]
                if ns not in best or best[ns][0]>nc:
                    if ns not in best: nf.append(ns)
                    best[ns]=(nc,(st,g))
        frontier=nf
        print('depth',d+1,len(best),flush=True)
    return best
D=int(sys.argv[1])
F=layers(start,D)
results=[]
for fw in Tw:
    for vw in Tw:
        if fw==vw: continue
        tgt=tuple((r[1][0]<<2)|(r[1][1]<<1)|(r[1][2]<<fw)|(r[1][3]<<vw) for r in rows)
        # f1 stays at wire 2, f2 at wire 1 : fix bits
        tgt=tuple((r[1][0]<<2)|(r[1][1]<<1)|(r[1][2]<<fw)|(r[1][3]<<vw) for r in rows)
        # careful: fw may equal a wire index in 1,2? no, Tw excludes them
        B=layers(tgt,D) if False else None
        results.append((fw,vw,tgt))
import pickle
# backward search per target (self-inverse gates)
best_all=None
for fw,vw,tgt in results:
    Bk=layers(tgt,D)
    common=set(F)&set(Bk)
    if not common: print(fw,vw,'no meet'); continue
    st=min(common,key=lambda s:F[s][0]+Bk[s][0])
    cost=F[st][0]+Bk[st][0]
    print('assign f3->',fw,'v->',vw,'cost',cost,flush=True)
    # reconstruct
    fwd=[];s=st
    while F[s][1] is not None:
        p,g=F[s][1]; fwd.append(g); s=p
    fwd=fwd[::-1]
    bwd=[];s=st
    while Bk[s][1] is not None:
        p,g=Bk[s][1]; bwd.append(g); s=p
    path=fwd+bwd
    print(path,flush=True)
    if best_all is None or cost<best_all[0]: best_all=(cost,fw,vw,path)
print('BEST',best_all)

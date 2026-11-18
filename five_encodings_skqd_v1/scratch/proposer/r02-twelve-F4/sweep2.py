import sys,time,itertools,pickle; sys.path.insert(0,".")
import numpy as np
from tool import apply
from inframe import trace_labels, W, H1
from fast import col_single, col_pair
from fast2 import smithP, synd
from dsolve import flat
from wtest2 import expand, find_d, tau7, flags, wires, QJ
def ptab(kind):
    T={}
    for c1,c2,t in itertools.product((0,1),repeat=3):
        st=np.zeros((2,2,2),complex); st[t,c2,c1]=1
        a=apply(st,(kind,0,1,2),3); b=apply(st,("ccx",0,1,2),3)
        idx=np.argmax(abs(b)); T[(c1,c2,t)]=a.reshape(-1)[idx]/b.reshape(-1)[idx]
    return T
PT={k:ptab(k) for k in ("ccx","rccx","mrg")}
def rhs(labs,phs,d,q):
    rows=[];b=[]
    for c,a,bb in W:
        lc,la,lb=labs[c][-1],labs[a][-1],labs[bb][-1]
        if la^lb!=(1<<d) or (lc^(1<<q))!=(la if not (la>>d)&1 else lb): return None
        ca=H1[a,c]*phs[a]/phs[c]; cb=H1[bb,c]*phs[bb]/phs[c]
        if (la>>d)&1: a,bb,la,lb,ca,cb=bb,a,lb,la,cb,ca
        r=np.angle(cb/ca)/(np.pi/4); r2=np.angle(ca)/(np.pi/4)
        if abs(r-round(r))>1e-6 or abs(r2-round(r2))>1e-6: return "nonz8"
        rows.append((bb,a)); b.append((4*((lc>>d)&1)-int(round(r)))%8)
        rows.append((a,c)); b.append((-int(round(r2)))%8)
    return rows,np.array(b)
C={"ccx":6,"rccx":3,"mrg":3}
good=pickle.load(open("wsols.pkl","rb"))
lo,hi=int(sys.argv[1]),int(sys.argv[2]); kindset=sys.argv[3].split(",")
for si,(tot,cost,(k,K),seq) in enumerate(good[lo:hi]):
    d=find_d(seq); nt=sum(1 for g in seq if g[0]=="tof")
    ops0=flat(expand(seq,[0]*nt,["ccx"]*nt))
    labs,phs0=trace_labels(tau7+flags,ops0,9)
    rb=rhs(labs,phs0,d,QJ)
    if not isinstance(rb,tuple): print("SOL",lo+si,"base",rb); continue
    rows,_=rb
    T=len(labs[0]); var=[(t,j) for t in range(T) for j in wires]
    base=np.array([col_single(labs,rows,t,j) for (t,j) in var]).T%8
    P,mods=smithP(base)
    table={}
    for t in range(T):
        for (j,l) in itertools.combinations(wires,2):
            cz=col_pair(labs,rows,t,j,l,4); cs=col_pair(labs,rows,t,j,l,2)
            for key,cv,w in (((t,j,l,"cz"),cz,1),((t,j,l,"cs"),cs,2),((t,j,l,"csdg"),-cs,2)):
                s=synd(P,mods,cv)
                if s not in table or table[s][0]>w: table[s]=(w,key)
    tlist=list(table.items()); SA=np.array([k_ for k_,_ in tlist],dtype=np.int64)
    tofpos=[i for i,g in enumerate(ops0) if g[0]=="ccx"]
    print("SOL",lo+si,"d",d,"T",T,"nsynd",len(table),flush=True)
    best=None
    for kinds in itertools.product(kindset,repeat=nt):
      for orient in itertools.product((0,1),repeat=nt):
        phs=list(phs0)
        for n_,pos in enumerate(tofpos):
            _,c1,c2,tt=ops0[pos]
            if orient[n_]: c1,c2=c2,c1
            f=PT[kinds[n_]]
            for s_ in range(80):
                x=labs[s_][pos]; phs[s_]*=f[((x>>c1)&1,(x>>c2)&1,(x>>tt)&1)]
        rb=rhs(labs,phs,d,QJ)
        if not isinstance(rb,tuple): continue
        _,b=rb
        for c0 in (0,4):
            b2=b.copy(); b2[1::2]=(b2[1::2]+c0)%8; sb=synd(P,mods,b2)
            gc=sum(C[x] for x in kinds)
            if not any(sb): cand=(gc,())
            else:
                cand=None
                if sb in table: cand=(gc+table[sb][0],(table[sb][1],))
                NEED=(np.array(sb)[None,:]-SA)%mods[None,:]
                for i_ in range(len(tlist)):
                    nd=tuple(int(v) for v in NEED[i_])
                    if nd in table:
                        w,key=tlist[i_][1]; tot2=gc+w+table[nd][0]
                        if cand is None or tot2<cand[0]: cand=(tot2,(key,table[nd][1]))
            if cand and (best is None or cand[0]<best[0]):
                best=cand+(kinds,orient,c0); print("  best",best,flush=True)
    print("SOL",lo+si,"result",best,flush=True)

import sys, itertools, pickle; sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F4")
import numpy as np
from inframe import solve_inframe, images
X0, X1, Y0, Y1, MP, M, QJ = range(7); A1,A2=7,8
tau7=[("cx",QJ,X0),("cx",X0,X1),("cx",M,X0),("cx",QJ,Y0),("cx",Y0,Y1),("cx",X0,Y0),("cx",MP,Y0)]
flags = [("x", X1), ("x", Y0), ("rccx", X1, Y0, A1), ("x", Y0), ("x", Y1), ("rccx", X1, Y1, A2), ("x", X1), ("x", Y1)]
W_=np.load("weak.npy")
def expand(seq,orient,kinds):
    out=[];k=0
    for g in seq:
        if g[0]=="tof":
            c1,v1,c2,v2,t=g[1:]
            neg=[("x",c) for c,v in ((c1,v1),(c2,v2)) if not v]
            if orient[k]: c1,c2=c2,c1
            out+=neg+[(kinds[k],c1,c2,t)]+neg; k+=1
        else: out.append(g)
    return out
def find_d(seq):
    V=images(tau7+flags+expand(seq,[0]*9,["ccx"]*9),9)
    lab=lambda k:int(np.argmax(abs(V[:,k])))
    c,a,b=W_[0]; return (lab(a)^lab(b)).bit_length()-1
wires=[X0,X1,Y0,Y1,MP,M,QJ,A1,A2]
good=pickle.load(open("wsols.pkl","rb"))
maxcz=int(sys.argv[1])
for tot,cost,(k,K),seq in good:
    d=find_d(seq); nt=sum(1 for g in seq if g[0]=="tof")
    pairs=[pr for pr in itertools.combinations(wires,2) if d in pr or QJ in pr]
    print("SOL",cost,K,d,seq,flush=True)
    for nc in range(0,nt+1):
      found=False
      for cset in itertools.combinations(range(nt),nc):
        kinds=["ccx" if i in cset else "rccx" for i in range(nt)]
        for orient in itertools.product((0,1),repeat=nt):
            if nc and any(orient[i] for i in cset): continue
            for ncz in range(maxcz+1):
                for cz in itertools.combinations(pairs,ncz):
                    r=solve_inframe(tau7+flags,expand(seq,orient,kinds),9,d,QJ,wires,extra_cz=cz)
                    if r[0] is not None:
                        print("  OK nccx",nc,"orient",orient,"cz",cz,"extra",3*nc+ncz,r,flush=True); found=True; break
                if found: break
            if found: break
        if found: break
      if found: break

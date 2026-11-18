import sys
sys.path.insert(0, 'scratch/proposer/r02-spinnet-F1')
from search1 import *
from collections import defaultdict
t = tasks.get("spinnet-hop")
key=sys.argv[1]; want=eval(sys.argv[2])
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); L=ctx.roles['link']
Lw, vx, vy, xo, yo, btw = analyse(ctx)
for opt, ops, nanc in variants(ctx):
    if not all(opt[k]==v for k,v in want.items()): continue
    n=ctx.n_data+nanc
    idx,col,amp,m=run(start(st),ops)
    A=defaultdict(dict)
    for i,cc,a in zip(idx,col,amp): A[cc][int(i)]=a
    # per u: collect couplings
    spect=[w for w in range(ctx.n_data) if w not in (Lw,vx,vy)]
    bad=0
    # for each codeword column k, W h psi_k vs image: compute G entries <L1,u|WhW+|L0,u'> over images
    N=len(st)
    img={}
    for k in range(N): img[k]=A[k]
    # build G in image-row space
    rows=sorted(set(r for k in range(N) for r in img[k]))
    ri={r:i for i,r in enumerate(rows)}
    Am=np.zeros((len(rows),N),complex)
    for k in range(N):
        for r,a in img[k].items(): Am[ri[r],k]=a
    G=Am@h@Am.conj().T
    off=[]
    for i,r in enumerate(rows):
        for j,s in enumerate(rows):
            if j>i and abs(G[i,j])>1e-9 and (r^s)!=(1<<Lw):
                off.append((format(r,'0%db'%n)[::-1],format(s,'0%db'%n)[::-1],np.round(G[i,j],3)))
    print(opt, "nonpivot couplings:",len(off))
    for o in off[:12]: print("  ",o)
    break

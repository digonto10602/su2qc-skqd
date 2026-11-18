import sys,itertools,pickle; sys.path.insert(0,".")
import numpy as np
src=open("sweep2.py").read(); exec(src[:src.index('C={"ccx"')])
from gen import write, PH
from z8 import solve_mod8
from dsolve import images
sol=int(sys.argv[1]); kinds=sys.argv[2].split(","); orient=tuple(int(x) for x in sys.argv[3].split(","))
c0=int(sys.argv[4]); extras=eval(sys.argv[5]); sgn=int(sys.argv[6]) if len(sys.argv)>6 else 1
out=sys.argv[7] if len(sys.argv)>7 else "progs/wp.py"
good=pickle.load(open("wsols.pkl","rb")); tot,cost,(k,K),seq=good[sol]
d=find_d(seq); nt=sum(1 for g in seq if g[0]=="tof")
ops=flat(expand(seq,orient,kinds))
labs,phs=trace_labels(tau7+flags,ops,9)
rows,b=rhs(labs,phs,d,QJ)
b[1::2]=(b[1::2]+c0)%8
T=len(labs[0]); var=[(t,j) for t in range(T) for j in wires]
base=np.array([col_single(labs,rows,t,j) for (t,j) in var]).T%8
bb=b.copy()
for (t,j,l,kind) in extras:
    w={"cz":4,"cs":2,"csdg":-2}[kind]; bb=(bb-col_pair(labs,rows,t,j,l,w))%8
s=solve_mod8(base,bb); assert s is not None
ph={var[i]:int(s[i])*sgn%8 for i in range(len(var)) if s[i]%8}
print("phases",ph)
wf=[]
def add(t):
    for (tt,w),v in sorted(ph.items()):
        if tt==t: wf.extend((g,w) for g in PH[v])
    for (tt,j,l,kind) in extras:
        if tt==t: wf.extend({"cz":[("cz",j,l)],"cs":[("cp",np.pi/2,j,l)],"csdg":[("cp",-np.pi/2,j,l)]}[kind])
add(0)
for i,o in enumerate(ops): wf.append(o); add(i+1)
# mux controls
V=images(tau7+flags+wf+[("ch",QJ,d)],9)
centers=set(); brights=set()
for c,a,bq in W:
    centers.add(int(np.argmax(abs(V[:,c]))))
occ=set(np.nonzero(abs(V).sum(1)>1e-9)[0].tolist())
others=[x for x in occ if x not in centers and (x^(1<<QJ)) not in centers]
nonq=[w for w in wires if w!=QJ]
found=None
for nc in range(1,5):
    for ctrl in itertools.combinations(nonq,nc):
        cell=lambda x: tuple((x>>w)&1 for w in ctrl)
        rc={cell(x) for x in centers}
        if all(cell(x) not in rc for x in others): found=(ctrl,rc); break
    if found: break
print("d",d,"mux",found)
ctrl,rc=found
write(out,wf,d,{c:1 for c in rc},list(ctrl),"wp test")

import numpy as np, sys
exec(open('s6.py').read().split("d=C^B; vals")[0])
for cc,tt in eval(sys.argv[2]):
    C=C^(((C>>cc)&1)<<tt); B=B^(((B>>cc)&1)<<tt)
d=C^B; vals=sorted(set(d.tolist()))
a=(d==vals[1]).astype(int); v=vals[0]^vals[1]
t=int(sys.argv[3]); mask=127^(1<<t)
# union-find with parity
par={}
def find(x):
    if par[x][0]==x: return x,0
    r,p=find(par[x][0]); par[x]=(r,p^par[x][1]); return par[x]
for s in list(C)+list(B): par.setdefault(int(s)&mask,(int(s)&mask,0))
ok=True
for c,b,ak in zip(C,B,a):
    rc,pc=find(int(c)&mask); rb,pb=find(int(b)&mask)
    if rc==rb:
        if pc^pb!=ak: ok=False; print('conflict', bs(c), bs(b))
    else: par[rc]=(rb,pc^pb^ak)
print('feasible', ok)
for c,b,ak in zip(C,B,a): print(bs(c),bs(b),ak)

import numpy as np, itertools, sys
exec(open('s6.py').read().split("d=C^B; vals")[0])
x0,x1,y0,y1,qmp,qm,qj=range(7)
# apply linear CX list given
for cc,tt in eval(sys.argv[2]):
    C=C^(((C>>cc)&1)<<tt); B=B^(((B>>cc)&1)<<tt)
d=C^B; vals=sorted(set(d.tolist())); print([bs(v) for v in vals])
a=(d==vals[1]).astype(int); v=vals[0]^vals[1]
tw=[i for i in range(7) if (v>>i)&1]; print('vec', [names[i] for i in tw])
for t in tw:
  for need in (a,1-a):
    r=sols_for(C,B,t,need)
    print(names[t], len(r), [(w,fs(f),fs(g)) for w,f,g in r[:12]])

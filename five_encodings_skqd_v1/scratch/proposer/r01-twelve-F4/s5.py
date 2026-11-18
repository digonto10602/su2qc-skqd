import numpy as np, itertools, sys
lines=open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
C=np.array([toint(l.split()[0]) for l in lines]); B=np.array([toint(l.split()[1]) for l in lines])
d=C^B
vals=sorted(set(d.tolist())); print([format(v,'07b')[::-1] for v in vals])
v = vals[0]^vals[1]
a = (d==vals[1]).astype(int)
names=['x0','x1','y0','y1','qmp','qm','qj']
popc=np.array([bin(i).count('1')&1 for i in range(128)])
forms=[(w,k) for w in range(128) for k in (0,1) if popc[w&v]==0 and (w or k)]
FC=np.array([popc[C&w]^k for w,k in forms]); FB=np.array([popc[B&w]^k for w,k in forms])
def fs(f):
    w,k=f; s='^'.join(names[i] for i in range(7) if (w>>i)&1) or '0'; return ('~' if k else '')+'('+s+')'
res=[]
for i in range(len(forms)):
    for j in range(i+1,len(forms)):
        fc=FC[i]&FC[j]; fb=FB[i]&FB[j]
        x=fc^fb
        if (x==a).all() or (x==1-a).all():
            wt=bin(forms[i][0]).count('1')+bin(forms[j][0]).count('1')
            res.append((wt,fs(forms[i]),fs(forms[j])))
res.sort()
print(len(res)); print(res[:20])

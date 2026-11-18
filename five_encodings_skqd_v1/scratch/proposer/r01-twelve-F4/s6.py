import numpy as np, itertools, sys
lines=open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
C=np.array([toint(l.split()[0]) for l in lines]); B=np.array([toint(l.split()[1]) for l in lines])
names=['x0','x1','y0','y1','qmp','qm','qj']
popc=np.array([bin(i).count('1')&1 for i in range(128)])
def fs(f):
    w,k=f; s='^'.join(names[i] for i in range(7) if (w>>i)&1) or '0'; return ('~' if k else '')+'('+s+')'
def bs(v): return ''.join(str((v>>i)&1) for i in range(7))
def sols_for(C,B,t,need, nf=2):
    forms=[(w,k) for w in range(128) for k in (0,1) if not (w>>t)&1 and (w or k)]
    FC=np.array([popc[C&w]^k for w,k in forms]); FB=np.array([popc[B&w]^k for w,k in forms])
    res=[]
    for i in range(len(forms)):
        for j in range(i+1,len(forms)):
            x=(FC[i]&FC[j])^(FB[i]&FB[j])
            if (x==need).all():
                res.append((bin(forms[i][0]).count('1')+bin(forms[j][0]).count('1'), forms[i],forms[j]))
    res.sort(key=lambda r:r[0]); return res
d=C^B; vals=sorted(set(d.tolist())); a=(d==vals[1]).astype(int)
v=vals[0]^vals[1]; tw=[i for i in range(7) if (v>>i)&1]
print('a-vector wires', [names[i] for i in tw])
for t in tw:
    for need in (a,1-a):
        r=sols_for(C,B,t,need)
        print(names[t], 'need', ''.join(map(str,need)), len(r), [(w,fs(f),fs(g)) for w,f,g in r[:8]])

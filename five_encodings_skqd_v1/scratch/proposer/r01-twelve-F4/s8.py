import numpy as np, itertools, sys
exec(open('s6.py').read().split("d=C^B; vals")[0])
for cc,tt in eval(sys.argv[2]):
    C=C^(((C>>cc)&1)<<tt); B=B^(((B>>cc)&1)<<tt)
d=C^B; vals=sorted(set(d.tolist()))
a=(d==vals[1]).astype(int); v=vals[0]^vals[1]
tw=[i for i in range(7) if (v>>i)&1]; assert len(tw)==1; t=tw[0]
print('target', names[t])
forms=[(w,k) for w in range(128) for k in (0,1) if not (w>>t)&1 and w]
FC=np.array([popc[C&w]^k for w,k in forms]); FB=np.array([popc[B&w]^k for w,k in forms])
n=len(forms); res=[]
for i in range(n):
    for j in range(i+1,n):
        pc=FC[i]&FC[j]; pb=FB[i]&FB[j]
        X=(pc[None,:]&FC[j+1:])^(pb[None,:]&FB[j+1:])
        ok=np.where(((X==a).all(1))|((X==1-a).all(1)))[0]
        for kk in ok:
            k=j+1+kk
            wt=sum(bin(forms[q][0]).count('1') for q in (i,j,k))
            res.append((wt,fs(forms[i]),fs(forms[j]),fs(forms[k])))
res.sort(); print(len(res)); print(res[:30])

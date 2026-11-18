import numpy as np, itertools, sys
from jsearch import table
maxw=int(sys.argv[1])
def bits(v,n): return [(v>>i)&1 for i in range(n)]
forms=[]
for m in range(1,128):
    if bin(m).count('1')<=maxw:
        for k in (0,1): forms.append((m,k))
def ev(form,X):  # X: array of ints (7-bit)
    m,k=form; return np.array([(bin(x&m).count('1')+k)&1 for x in X],np.uint8)
def toint(rows): return np.array([sum(b<<i for i,b in enumerate(r)) for r in rows])
def vec2int(v): return sum(int(b)<<i for i,b in enumerate(v))
for tg in itertools.product([0,1],repeat=3):
    rows=table(tg)
    C=toint([r[0]+(0,) for r in rows]); B=toint([r[1]+(1,) for r in rows])
    D=C^B; n=13; ONE=(1<<n)-1
    cols=[vec2int([(d>>t)&1 for d in D]) for t in range(7)]
    # reduce: columns mod constant: represent each column as (col if col's bit0==0 else col^ONE)
    def norm(x): return x^ONE if x&1 else x
    var=[norm(c) for c in cols]
    # basis of V
    def reduce(x,basis):
        for b in basis: x=min(x,x^b)
        return x
    basis=[]
    for x in var:
        x=reduce(x,basis)
        if x: basis.append(x)
    dimV=len(basis)
    ev_c={f:ev(f,C) for f in forms}; ev_b={f:ev(f,B) for f in forms}
    phis={}
    for i,f1 in enumerate(forms):
        for f2 in forms[i+1:]:
            if f1[0]==f2[0]: continue
            phi=norm(vec2int(ev_c[f1]&ev_c[f2] ^ ev_b[f1]&ev_b[f2]))
            if phi==0 or reduce(phi,basis)!=0: continue
            w=bin(f1[0]).count('1')+bin(f2[0]).count('1')
            phis.setdefault(phi,[]).append((w,f1,f2))
    keys=list(phis)
    sols=[]
    for trip in itertools.combinations(keys,dimV):
        bb=[]
        ok=True
        for x in trip:
            x=reduce(x,bb)
            if not x: ok=False;break
            bb.append(x)
        if not ok: continue
        # solve alpha: for each column t, var[t] = sum alpha_kt phi_k
        alpha=[]
        for t in range(7):
            found=None
            for a in itertools.product([0,1],repeat=dimV):
                s=0
                for k in range(dimV):
                    if a[k]: s^=trip[k]
                if s==var[t]: found=a;break
            alpha.append(found)
        u=[sum(alpha[t][k]<<t for t in range(7)) for k in range(dimV)]
        # choose control realizations and order satisfying orthogonality
        for order in itertools.permutations(range(dimV)):
            for real in itertools.product(*[phis[trip[k]] for k in order]):
                good=True
                for pos,k in enumerate(order):
                    w,f1,f2=real[pos]
                    for kk in order[:pos+1]:
                        if bin(f1[0]&u[kk]).count('1')&1 or bin(f2[0]&u[kk]).count('1')&1: good=False;break
                    if not good: break
                if good:
                    sols.append((sum(r[0] for r in real),[(r[1],r[2]) for r in real],[u[k] for k in order]))
    sols.sort(key=lambda s:s[0])
    print(tg,'dimV',dimV,'nphis',len(keys),'nsols',len(sols))
    for s in sols[:4]: print('   ',s[0],[(bin(f1[0]),f1[1],bin(f2[0]),f2[1]) for f1,f2 in s[1]],[bin(x) for x in s[2]])

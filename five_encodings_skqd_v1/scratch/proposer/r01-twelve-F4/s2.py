import itertools, numpy as np, sys
pairs_s = open(sys.argv[1]).read().strip()
def tobits(s): return [int(ch) for ch in s]
P = [(tobits(a), tobits(b)) for a,b in (l.split() for l in pairs_s.splitlines())]
n=7
def toint(v): return sum(b<<i for i,b in enumerate(v))
C = np.array([toint(c) for c,b in P]); B = np.array([toint(b) for c,b in P])
d = C ^ B
# span of d ^ d0
def basis(vals):
    rows=[]
    for m in vals:
        m=int(m)
        for r in rows: m=min(m,m^r)
        if m: rows.append(m)
    return rows
Dbasis = basis(d ^ d[0]); r=len(Dbasis)
span=set()
for co in itertools.product([0,1],repeat=r):
    m=0
    for c_,b in zip(co,Dbasis):
        if c_: m^=b
    span.add(m)
print('dim', r)
popc = np.array([bin(i).count('1') for i in range(256)])
# affine forms: (w, k): value = parity(w & x) ^ k ; w in 0..127, k in 0,1 -> encode as f = w | k<<7
def evalf(f, X):
    w = f & 127; k = f>>7
    return (popc[(X & w)] & 1) ^ k
forms = np.arange(256)
def form_vals(X):  # matrix forms x states
    return np.array([evalf(f, X) for f in forms])  # 256 x len
best=[]
Dv = sorted(span - {0})
def search(Cs, Bs, depth, ops, maxdepth):
    dd = Cs ^ Bs
    if len(set(dd.tolist()))==1:
        best.append(list(ops)); return True
    if depth==maxdepth: return False
    # remaining diffs must lie in affine space of dimension <= maxdepth-depth
    if len(basis(dd ^ dd[0])) > maxdepth-depth: return False
    FC = form_vals(Cs); FB = form_vals(Bs)
    found=False
    for v in Dv:
        # need q(B)^q(C) to make progress: try all quadratic q = l1*l2 with l1(v)=l2(v)=0 (linear part)
        okf = [f for f in forms if (popc[(f&127)&v]&1)==0]
        okf = np.array(okf)
        QB = FB[okf]; QC = FC[okf]
        # pairs
        for i in range(len(okf)):
            for j in range(i, len(okf)):
                qb = QB[i]&QB[j]; qc = QC[i]&QC[j]
                delta = qb ^ qc
                if not delta.any(): continue
                nB = Bs ^ (qb*v); nC = Cs ^ (qc*v)
                nd = nB ^ nC
                if len(basis(nd ^ nd[0])) > maxdepth-depth-1: continue
                ops.append((v, int(okf[i]), int(okf[j])))
                if search(nC, nB, depth+1, ops, maxdepth): found=True
                ops.pop()
                if len(best)>=int(sys.argv[3]): return True
    return found
search(C.copy(), B.copy(), 0, [], int(sys.argv[2]))
def fs(f):
    w=f&127;k=f>>7
    names=['x0','x1','y0','y1','qmp','qm','qj']
    s='+'.join(names[i] for i in range(7) if (w>>i)&1) or '0'
    return s+('+1' if k else '')
for ops in best[:20]:
    print([ (''.join(str((v>>i)&1) for i in range(7)), fs(a), fs(b)) for v,a,b in ops])

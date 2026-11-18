# search: 3 quadratic ops (qj or ~qj controlled, affine-form second control) to equalize diffs
import itertools, numpy as np
pairs_s = """0100000 0001001
1100000 1001011
0010000 1101011
0110000 1001001
1110000 0001011
0001000 1110111
1001000 1100111
0101000 0000101
1101000 1000111
0011000 1100011
1011000 1110011
0111000 0010001
1111000 1010011"""
def tobits(s): return np.array([int(ch) for ch in s], dtype=np.uint8)  # index = wire
P = [(tobits(a), tobits(b)) for a,b in (l.split() for l in pairs_s.splitlines())]
QJ = 6
d = [ (b ^ c) for c,b in P ]
D = [x ^ d[0] for x in d]
# basis of span D
def rank(vs):
    M = [int(''.join(map(str,v)),2) for v in vs]
    r=0; rows=[]
    for m in M:
        for b in rows: m = min(m, m^b)
        if m: rows.append(m); r+=1
    return r, rows
print('dim D', rank(D)[0])
allv = [np.array([(i>>w)&1 for w in range(7)],dtype=np.uint8) for i in range(1,128)]
# span of D
r, rows = rank(D)
spanD = set()
for coeffs in itertools.product([0,1], repeat=r):
    m=0
    for c_,b in zip(coeffs, rows):
        if c_: m ^= b
    spanD.add(m)
def toint(v): return int(''.join(map(str,v)),2)
Dvecs = [v for v in allv if toint(v) in spanD]
print(len(Dvecs))
def solve_affine(X, y):
    # find affine form l (vector w over 7 bits, const k) with w.x + k = y for all rows; w_qj forced 0; return list of solutions (w,k) maybe first
    A = np.hstack([X, np.ones((X.shape[0],1),dtype=np.uint8)])
    A = A.copy(); y = y.copy()
    n = A.shape[1]
    # gaussian elimination GF2
    rows = A.shape[0]; piv=[]; r=0
    A = A.astype(np.uint8); y = y.astype(np.uint8)
    for col in range(n):
        if col == QJ: continue
        p = None
        for i in range(r, rows):
            if A[i,col]: p=i;break
        if p is None: continue
        A[[r,p]] = A[[p,r]]; y[[r,p]] = y[[p,r]]
        for i in range(rows):
            if i!=r and A[i,col]:
                A[i]^=A[r]; y[i]^=y[r]
        piv.append(col); r+=1
    for i in range(r, rows):
        if y[i]: return None
    sol = np.zeros(n,dtype=np.uint8)
    for i,col in enumerate(piv): sol[col]=y[i]
    return sol
results=[]
for vs in itertools.permutations(Dvecs, 3):
    if rank(list(vs))[0] < 3: continue
    for u0 in Dvecs + [np.zeros(7,dtype=np.uint8)]:
        u = d[0] ^ u0
        for types in itertools.product('BC', repeat=3):
            cs = [c.copy() for c,b in P]; bs_ = [b.copy() for c,b in P]
            ok=True; forms=[]
            # coefficients: d_k ^ u = sum alpha_ik v_i  -> solve per k
            V = np.array(vs).T  # 7x3
            alphas=[]
            for k in range(len(P)):
                target = d[k]^u
                found=None
                for co in itertools.product([0,1],repeat=3):
                    if np.array_equal((V@np.array(co))%2, target): found=co;break
                if found is None: ok=False;break
                alphas.append(found)
            if not ok: continue
            alphas=np.array(alphas)
            for i,(v,tp) in enumerate(zip(vs,types)):
                X = np.array(bs_ if tp=='B' else cs)
                # require form l with l(v)=0 : add constraint row v with value 0 (no const) -> handle by adding row [v,0] -> y=0
                Xa = np.vstack([X, v[None,:]])
                ya = np.concatenate([alphas[:,i], [0]])
                # but const shouldn't apply to v-row: handle: v-row has const col 0 -> custom
                A = np.hstack([Xa, np.ones((Xa.shape[0],1),dtype=np.uint8)]); A[-1,-1]=0
                sol = None
                # reuse solver with custom matrix
                Xs = A[:, :7]; 
                # simple: brute force over const k
                for k in (0,1):
                    yy = ya.copy(); yy[:-1] ^= k
                    s = solve_affine(Xs, yy) if False else None
                    # direct elimination without const column
                    M = Xs.copy().astype(np.uint8); y2 = yy.copy().astype(np.uint8)
                    rr=0; pv=[]
                    for col in range(7):
                        if col==QJ: continue
                        p=None
                        for ii in range(rr, M.shape[0]):
                            if M[ii,col]: p=ii;break
                        if p is None: continue
                        M[[rr,p]]=M[[p,rr]]; y2[[rr,p]]=y2[[p,rr]]
                        for ii in range(M.shape[0]):
                            if ii!=rr and M[ii,col]: M[ii]^=M[rr]; y2[ii]^=y2[rr]
                        pv.append(col); rr+=1
                    if any(y2[rr:]): continue
                    w = np.zeros(7,dtype=np.uint8)
                    for ii,col in enumerate(pv): w[col]=y2[ii]
                    sol=(w,k); break
                if sol is None: ok=False;break
                forms.append(sol)
                # apply
                for k in range(len(P)):
                    if tp=='B': bs_[k] = bs_[k] ^ (alphas[k,i]*v).astype(np.uint8)
                    else: cs[k] = cs[k] ^ (alphas[k,i]*v).astype(np.uint8)
            if ok:
                wt = sum(int(f[0].sum()) for f in forms) + sum(int(v.sum()) for v in vs)
                results.append((wt, [''.join(map(str,v)) for v in vs], ''.join(map(str,u)), types, [(''.join(map(str,f[0])),f[1]) for f in forms]))
results.sort(key=lambda r:r[0])
print(len(results))
for r in results[:30]: print(r)

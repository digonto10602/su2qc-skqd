import itertools, numpy as np, sys
lines = open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
C0 = np.array([toint(l.split()[0]) for l in lines]); B0 = np.array([toint(l.split()[1]) for l in lines])
names=['x0','x1','y0','y1','qmp','qm','qj']
def dim(vals):
    rows=[]
    for m in vals:
        m=int(m)
        for r in rows: m=min(m,m^r)
        if m: rows.append(m)
    return len(rows)
popc = np.array([bin(i).count('1')&1 for i in range(128)])
forms=[]
for w in range(1,128):
    if bin(w).count('1')<=int(sys.argv[3]):
        for k in (0,1): forms.append((w,k))
targets=[]
for t in range(1,128):
    if bin(t).count('1')<=int(sys.argv[4]): targets.append(t)
def ev(X,f): return popc[X & f[0]] ^ f[1]
maxd=int(sys.argv[2])
sols=[]
def rec(C,B,depth,seq):
    d=C^B; k=dim(d^d[0])
    if k==0: sols.append(list(seq)); return
    if depth==maxd or k>maxd-depth: return
    FC=[ev(C,f) for f in forms]; FB=[ev(B,f) for f in forms]
    for v in targets:
        okf=[i for i,f in enumerate(forms) if popc[f[0]&v]==0]
        for a_,b_ in itertools.combinations(okf,2):
            if forms[a_][0]==forms[b_][0]: continue
            mc = FC[a_]&FC[b_]; mb = FB[a_]&FB[b_]
            if not (mc^mb).any(): continue
            C2=C^(mc*v); B2=B^(mb*v); d2=C2^B2
            if dim(d2^d2[0])>maxd-depth-1: continue
            seq.append((v,forms[a_],forms[b_])); rec(C2,B2,depth+1,seq); seq.pop()
            if len(sols)>200: return
rec(C0,B0,0,[])
def fs(f):
    w,k=f; s='^'.join(names[i] for i in range(7) if (w>>i)&1); return ('~' if k else '')+'('+s+')'
def vs(v): return '+'.join(names[i] for i in range(7) if (v>>i)&1)
print(len(sols))
seen=set()
for s in sols:
    key=str(s)
    if key in seen: continue
    seen.add(key)
    print([f"{vs(v)} ^= {fs(a)}&{fs(b)}" for v,a,b in s])
    if len(seen)>40: break

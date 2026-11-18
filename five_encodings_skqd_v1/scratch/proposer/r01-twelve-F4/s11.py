import numpy as np, itertools, sys
lines=open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
C=np.array([toint(l.split()[0]) for l in lines]); B=np.array([toint(l.split()[1]) for l in lines])
names=['x0','x1','y0','y1','qmp','qm','qj']
popc=np.array([bin(i).count('1')&1 for i in range(128)])
def fs(f):
    w,k=f; s='^'.join(names[i] for i in range(7) if (w>>i)&1) or '0'; return ('~' if k else '')+'('+s+')'
def ndist(C,B): return len(set((C^B).tolist()))
def dimd(C,B):
    d=C^B; rows=[]
    for m in (d^d[0]).tolist():
        for r in rows: m=min(m,m^r)
        if m: rows.append(m)
    return len(rows)
maxw=int(sys.argv[2]); targets=eval(sys.argv[3]); depth=int(sys.argv[4])
def quad_ops(C,B,t):
    forms=[(w,k) for w in range(1,128) for k in (0,1) if not (w>>t)&1 and bin(w).count('1')<=maxw]
    FC=np.array([popc[C&w]^k for w,k in forms]); FB=np.array([popc[B&w]^k for w,k in forms])
    for i in range(len(forms)):
        PC=FC[i]&FC[i+1:]; PB=FB[i]&FB[i+1:]
        for jj in range(PC.shape[0]):
            yield forms[i], forms[i+1+jj], PC[jj], PB[jj]
cnt=0
def rec(C,B,lev,seq):
    global cnt
    k=dimd(C,B)
    if k==0:
        print(seq); cnt+=1
        if cnt>20: sys.exit()
        return
    if lev==depth or k>depth-lev: return
    for t in targets:
        for f,g,pc,pb in quad_ops(C,B,t):
            C1=C^(pc<<t); B1=B^(pb<<t)
            if dimd(C1,B1)>depth-lev-1: continue
            rec(C1,B1,lev+1,seq+[(names[t],fs(f),fs(g))])
rec(C,B,0,[])
print('done',cnt)

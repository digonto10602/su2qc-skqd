import numpy as np, itertools, sys
lines=open(sys.argv[1]).read().strip().splitlines()
def toint(s): return sum(int(ch)<<i for i,ch in enumerate(s))
C=np.array([toint(l.split()[0]) for l in lines]); B=np.array([toint(l.split()[1]) for l in lines])
names=['x0','x1','y0','y1','qmp','qm','qj']
popc=np.array([bin(i).count('1')&1 for i in range(128)])
def fs(f):
    w,k=f; s='^'.join(names[i] for i in range(7) if (w>>i)&1) or '0'; return ('~' if k else '')+'('+s+')'
def nd(C,B):
    d=C^B; return len(set(d.tolist()))
maxw=int(sys.argv[2]); targets=eval(sys.argv[3])
def quad_ops(C,B,t):
    forms=[(w,k) for w in range(1,128) for k in (0,1) if not (w>>t)&1 and bin(w).count('1')<=maxw]
    FC=np.array([popc[C&w]^k for w,k in forms]); FB=np.array([popc[B&w]^k for w,k in forms])
    for i in range(len(forms)):
        PC=FC[i]&FC[i+1:]; PB=FB[i]&FB[i+1:]
        for jj in range(PC.shape[0]):
            yield forms[i], forms[i+1+jj], PC[jj], PB[jj]
found=0
for t1 in targets:
    for f1,g1,pc,pb in quad_ops(C,B,t1):
        C1=C^(pc<<t1); B1=B^(pb<<t1)
        if nd(C1,B1)>2: continue
        if nd(C1,B1)==1: print('ONE', names[t1],fs(f1),fs(g1)); found+=1; continue
        d=C1^B1; vals=sorted(set(d.tolist())); a=(d==vals[1]).astype(int); v=vals[0]^vals[1]
        for t2 in targets:
            if not (v>>t2)&1: continue
            # need single-wire v? allow if v == 1<<t2 only
            if v != (1<<t2): continue
            for f2,g2,pc2,pb2 in quad_ops(C1,B1,t2):
                x=pc2^pb2
                if (x==a).all() or (x==1-a).all():
                    print(names[t1],fs(f1),fs(g1),'|',names[t2],fs(f2),fs(g2)); found+=1
                    if found>30: sys.exit()
print('done',found)

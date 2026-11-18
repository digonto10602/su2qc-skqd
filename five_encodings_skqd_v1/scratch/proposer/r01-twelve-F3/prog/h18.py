import sys, itertools, time; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h12.py').read().split("def walshw")[0])
lam,bad=pivot_table(ctx,pre+post,1,1)
slots=sorted(lam); n=len(slots); FULL=(1<<n)-1
vals=[round(lam[s].real,6) for s in slots]
def bs(f): return sum(1<<i for i in range(n) if f(i))
wire={w:bs(lambda i,w=w:(slots[i]>>w)&1) for w in [0,2,3,4,5,6,7]}
wire[8]=0; wire[9]=0
Lv=[bs(lambda i,v=v:vals[i]==v) for v in sorted(set(vals))]
classes=[]
for c in range(8):
    m=FULL
    for k,w in enumerate((2,3,6)):
        m&= wire[w] if (c>>k)&1 else FULL^wire[w]
    classes.append(m)
def ok(f):
    for cm in classes:
        for g in (cm&f, cm&~f&FULL):
            if g and not any(g&L==g for L in Lv): return False
    return True
TG=[4,5,7,8,9]; CT=[0,2,3,4,5,6,7,8,9]
gates=[]
for t in TG:
    for c in CT:
        if c!=t: gates.append((1,('cx',c,t)))
    for c1,c2 in itertools.combinations([c for c in CT if c!=t],2):
        for p1 in (0,1):
            for p2 in (0,1): gates.append((3,('rccx',c1,p1,c2,p2,t)))
print(len(gates),flush=True)
def apply(st,g):
    st=dict(st)
    if g[0]=='cx': st[g[2]]^=st[g[1]]
    else:
        _,c1,p1,c2,p2,t=g
        a=st[c1] if p1 else FULL^st[c1]; b=st[c2] if p2 else FULL^st[c2]
        st[t]^=a&b
    return st
best=[]
MAXC=int(sys.argv[1]); MAXG=int(sys.argv[2])
t0=time.time()
def dfs(st,seq,cost):
    for f in TG:
        if st[f] not in (0,FULL) and ok(st[f]):
            best.append((cost,f,[g for _,g in seq]))
    if cost>=MAXC or len(seq)>=MAXG: return
    for c,g in gates:
        if cost+c>MAXC: continue
        seq.append((c,g)); dfs(apply(st,g),seq,cost+c); seq.pop()
dfs(wire,[],0)
best.sort(key=lambda x:x[0])
print(time.time()-t0, len(best))
for b in best[:10]: print(b)

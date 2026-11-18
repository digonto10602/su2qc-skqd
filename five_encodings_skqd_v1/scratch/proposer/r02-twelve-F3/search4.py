import itertools, numpy as np
exec(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/search1.py').read().split("res=[]")[0])
el=[g for g in gates if bin(g[1]).count('1')==1 and bin(g[2]).count('1')==1 and bin(g[0][0]).count('1')<=2]
uni=[((0,1),f,v) for (f,v) in trans if bin(f).count('1')==1 and bin(v).count('1')==1]
lib=el+uni
weak.sort()
# collect alignments
aligns=[]
for seq in itertools.product(lib,repeat=4):
    nt=sum(1 for g in seq if g[0]!=(0,1))
    if nt>2: continue
    W=None; ok=True
    for tau,y,C,P1,P2 in weak:
        p1,p2=P1,P2
        for g in seq: p1=apply(g,tau,p1);p2=apply(g,tau,p2)
        if W is None: W=p1^p2
        elif p1^p2!=W: ok=False;break
    if ok: aligns.append(seq)
print('aligns',len(aligns))
# j0 shift gates: Tof(notj, a -> b): a in wires m(4),mp(2),u(1),t1,t2,t3 with polarity; b in data
# center state: (x3bits, tau)
def shiftgate(a,pol,b):
    def f(x,tau):
        if a in ('t1','t2','t3'):
            v=tau[('t1','t2','t3').index(a)]
        else:
            v=(x>>a)&1
        if v^pol: return x^(1<<b)
        return x
    return f
sg=[]
for a in [2,1,0,'t1','t2','t3']:
    for pol in (0,1):
        for b in (2,1,0):
            if a==b: continue
            sg.append(((a,pol,b),shiftgate(a,pol,b)))
print(len(sg))
found=[]
for ai,seq in enumerate(aligns):
    # per chain: after-alignment center, and allowed targets
    ch=[]
    for tau,y,C,P1,P2 in weak:
        c,p1,p2=C,P1,P2
        for g in seq: c=apply(g,tau,c);p1=apply(g,tau,p1);p2=apply(g,tau,p2)
        ch.append((tau,c,p1,p2))
    for depth in (1,2,3):
        for ss in itertools.product(sg,repeat=depth):
            Us=None
            for tau,c,p1,p2 in ch:
                x=c
                for _,f in ss: x=f(x,tau)
                s={x^p1,x^p2}
                Us = s if Us is None else Us & s
                if not Us: break
            if Us:
                found.append((depth,ai,[k for k,_ in ss],sorted(Us)))
        if any(f[0]==depth and f[1]==ai for f in found): break
found.sort(key=lambda f:f[0])
print(len(found))
for f in found[:20]: print(f, aligns[f[1]])

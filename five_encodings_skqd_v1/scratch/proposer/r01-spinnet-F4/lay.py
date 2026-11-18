import numpy as np, sys, math
FR=sys.argv[1]; sys.argv=[sys.argv[0],"1"]
exec(open("search1b.py").read().split('gates=[]')[0].replace("X3=int(sys.argv[4]); Y3=int(sys.argv[5])","X3=1;Y3=1"))
# label states
lab={}
names={0:'0',1:'1',2:'2'}
for (a,b) in states: lab[idx(a,b)]=f"{a}{b}"
for i in extra: lab[i]="d"+format(i,'04b')[::-1]
def parse(g):
    if g.startswith('ccx'):
        body,t=g[3:].split('>'); ctl=[];i=0
        while i<len(body):
            neg=body[i]=='~'; i+=neg; ctl.append((int(body[i]),neg)); i+=1
        return ('ccx',ctl,int(t))
    if g.startswith('cx'): return ('cx',[(int(g[2]),False)],int(g[3]))
    body,t=g[2:].split('>'); return ('ch',[(int(body[-1]),body[0]=='~')],int(t))
def gm(g):
    k,ctl,t=parse(g)
    if k=='ch': return ctrl(Hd,ctl[0][0],t,int(ctl[0][1]))
    def f(i):
        if all(((i>>c)&1)^(1 if ng else 0) for c,ng in ctl): return i^(1<<t)
        return i
    return perm_gate(f)
frame=FR.split(',')
F=np.eye(16)
for g in frame: F=gm(g)@F
Hp=F@H@F.T
cols=F[:,codes]
for s in range(16):
    comp=[(lab[codes[k]],round(cols[s,k],3)) for k in range(len(codes)) if abs(cols[s,k])>1e-9]
    pr=[(t,round(Hp[s,t],3)) for t in range(16) if abs(Hp[s,t])>1e-9]
    print(format(s,'04b')[::-1], comp, pr)

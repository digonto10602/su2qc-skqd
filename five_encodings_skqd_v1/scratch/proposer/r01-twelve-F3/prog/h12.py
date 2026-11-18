import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h2.py').read().split("txt=open")[0])
from tsp import tsp, tcost
pre=[('cx',6,7),('cx',0,1),('cx',0,5),('ccx',1,1,5,1,0),('cch',1,1,6,1,0),('cx',0,5),('cx',1,6),('cx',6,0),('z',4),('cx',3,2),('cx',3,4),('ccx',2,1,4,1,3),('cch',2,1,7,1,3),('cx',3,4),('cx',2,7),('cx',7,3)]
post=[('cx',0,3),('cx',1,2),('cch',3,1,2,0,0),('ccx',1,0,3,0,0),('cx',1,0),('cx',1,3)]
def walshw(lam,wfun):
    nb=len(W); masks=range(2**nb); rows=[];rhs=[]
    for s,v in lam.items():
        bv=[(s>>w)&1 for w in W]
        rows.append([(-1)**sum(bv[k] for k in range(nb) if (m>>k)&1) for m in masks]); rhs.append(v.real)
    A=np.array(rows,float); b=np.array(rhs); n=2**nb
    c=np.array([wfun(m) for m in masks],float)
    res=linprog(np.concatenate([c,c]),A_eq=np.hstack([A,-A]),b_eq=b,bounds=[(0,None)]*(2*n),method='highs')
    x=res.x[:n]-res.x[n:]
    return [m for m in masks if abs(x[m])>1e-7]
for kill in ([('rccx',3,0,5,1,6)],[('rccx',3,0,5,0,6),('rccx',0,0,7,0,6)],[('rccx',3,0,5,1,6),('rccx',0,0,7,0,6)],[('rccx',5,1,6,0,2),('rccx',0,0,2,0,6)]):
    lam,bad=pivot_table(ctx,pre+post+kill,1,1); assert bad<1e-9
    for wn,wf in [('1',lambda m:1),('pc',lambda m:1+bin(m).count('1')),('pc2',lambda m:1+0.3*bin(m).count('1'))]:
        ms=walshw(lam,wf); p=tsp(ms,30); print(kill,wn,len(ms),tcost(p)+6*len(kill),flush=True)

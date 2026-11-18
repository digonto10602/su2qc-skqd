import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
from fr import *
from common import ctxs
from scipy.optimize import linprog
import ast
cs=ctxs(); ctx=cs['eta=+1']
W=[0,2,3,4,5,6,7]
def walsh(lam):
    nb=len(W); masks=range(2**nb); rows=[];rhs=[]
    for s,v in lam.items():
        bv=[(s>>w)&1 for w in W]
        rows.append([(-1)**sum(bv[k] for k in range(nb) if (m>>k)&1) for m in masks]); rhs.append(v.real)
    A=np.array(rows,float); b=np.array(rhs); n=2**nb
    res=linprog(np.ones(2*n),A_eq=np.hstack([A,-A]),b_eq=b,bounds=[(0,None)]*(2*n),method='highs')
    x=res.x[:n]-res.x[n:]
    return [m for m in masks if abs(x[m])>1e-7]
def gray_cost(ms):
    path=[0]; left=set(m for m in ms if m)
    while left:
        cur=path[-1]; nxt=min(left,key=lambda m:(bin(m^cur).count('1'),m)); path.append(nxt); left.remove(nxt)
    path.append(0)
    cost=lambda p: sum(bin(p[i]^p[i+1]).count('1') for i in range(len(p)-1))
    imp=True
    while imp:
        imp=False
        for i in range(1,len(path)-2):
            for j in range(i+1,len(path)-1):
                q=path[:i]+path[i:j+1][::-1]+path[j+1:]
                if cost(q)<cost(path): path=q; imp=True
    return cost(path)
txt=open('/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/tasks/b8izdqmfy.output').read()
pairs=ast.literal_eval(txt.strip().splitlines()[0])
out=[]
for n,g1,g2 in pairs:
    ops=fwd_ops()+[('r'+g1[0],)+g1[1:],('r'+g2[0],)+g2[1:]]
    lam,bad=pivot_table(ctx,ops,1,1)
    im=max(abs(v.imag) for v in lam.values())
    ms=walsh(lam); gc=gray_cost(ms)
    out.append((gc,len(ms),g1,g2,bad,im)); print(out[-1],flush=True)

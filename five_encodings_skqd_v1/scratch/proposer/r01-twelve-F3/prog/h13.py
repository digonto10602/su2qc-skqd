import sys, ast; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h12.py').read().split("for kill in")[0])
def rw(lam, iters=8):
    nb=len(W); masks=range(2**nb); rows=[];rhs=[]
    for s,v in lam.items():
        bv=[(s>>w)&1 for w in W]
        rows.append([(-1)**sum(bv[k] for k in range(nb) if (m>>k)&1) for m in masks]); rhs.append(v.real)
    A=np.array(rows,float); b=np.array(rhs); n=2**nb
    c=np.ones(n); best=None
    for it in range(iters):
        res=linprog(np.concatenate([c,c]),A_eq=np.hstack([A,-A]),b_eq=b,bounds=[(0,None)]*(2*n),method='highs')
        x=res.x[:n]-res.x[n:]
        ms=[m for m in masks if abs(x[m])>1e-7]
        # verify exact on support
        As=A[:,ms]; cc,*_=np.linalg.lstsq(As,b,rcond=None)
        if np.abs(As@cc-b).max()<1e-9 and (best is None or len(ms)<len(best)): best=ms
        c=1/(np.abs(x)+1e-3)
    return best
L=open('prog/h7.out').read().splitlines()
singles=ast.literal_eval(L[0][len('single '):]); pairs=ast.literal_eval(L[1][len('pairs '):])
cands=[[g] for _,g in singles]+[[g1,g2] for _,g1,g2 in pairs]
for kill in cands:
    lam,bad=pivot_table(ctx,pre+post+kill,1,1); assert bad<1e-9
    ms=rw(lam); p=tsp(ms,30); print(kill,len(ms),tcost(p)+6*len(kill),flush=True)

import sys, ast; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h12.py').read().split("for kill in")[0])
L=open('prog/h7.out').read().splitlines()
singles=ast.literal_eval(L[0][len('single '):]); pairs=ast.literal_eval(L[1][len('pairs '):])
cands=[[g] for _,g in singles]+[[g1,g2] for _,g1,g2 in pairs]
for kill in cands:
    lam,bad=pivot_table(ctx,pre+post+kill,1,1); assert bad<1e-9
    for wn,wf in [('1',lambda m:1),('pc2',lambda m:1+0.3*bin(m).count('1'))]:
        ms=walshw(lam,wf); p=tsp(ms,60); print(kill,wn,len(ms),tcost(p),tcost(p)+6*len(kill),flush=True)

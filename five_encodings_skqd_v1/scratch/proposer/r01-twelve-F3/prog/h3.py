import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h2.py').read().split("txt=open")[0])
g1=('rccx',5,1,6,0,2); g2=('rccx',0,0,2,0,6)
for key,ctx in cs.items():
    lam,bad=pivot_table(ctx,fwd_ops()+[g1,g2],1,1)
    ms=walsh(lam); print(key, len(ms), ms)

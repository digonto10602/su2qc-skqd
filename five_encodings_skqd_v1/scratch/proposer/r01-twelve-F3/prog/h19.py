import sys; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h12.py').read().split("for kill in")[0])
kill=[('rccx',3,0,5,0,6),('rccx',0,0,7,0,6)]
for key,c in cs.items():
    lam,bad=pivot_table(c,pre+post+kill,1,1); assert bad<1e-9
    ms=walshw(lam,lambda m:1); p=tsp(ms,60); print(key,len(ms),tcost(p),ms,p)

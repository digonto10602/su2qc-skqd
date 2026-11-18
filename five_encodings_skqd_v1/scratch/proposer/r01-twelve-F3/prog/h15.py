import sys, ast; sys.path.insert(0,'prog'); sys.path.insert(0,'.')
exec(open('prog/h12.py').read().split("def walshw")[0])
lam,bad=pivot_table(ctx,pre+post,1,1)
from collections import defaultdict
tab=defaultdict(dict)
for s,v in sorted(lam.items()):
    b={w:(s>>w)&1 for w in range(8)}
    key=(b[0],b[2],b[3],b[6],b[7]); tab[key][(b[5],b[4])]=round(v.real,3)
for k in sorted(tab): print('w0 w2 w3 w6 w7',k,' (w5,w4)->',tab[k])

import pickle, numpy as np, sys
D=pickle.load(open("cases.pkl","rb"))
np.set_printoptions(precision=3, suppress=True, linewidth=200)
key=sys.argv[1]
d=D[key]; h=d['h']; st=[int(s) for s in d['states']]; n=d['n']; r=d['roles']
print(r)
def b(s): return ''.join(str((s>>w)&1) for w in range(n))
print('states', len(st))
for i,s in enumerate(st):
    nz=[(b(st[j]),np.round(h[i,j],4)) for j in range(len(st)) if abs(h[i,j])>1e-12]
    print(b(s), nz)

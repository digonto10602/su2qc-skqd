exec(open('s2.py').read().split("t0=time.time()")[0])
from strongvec import strong_vecs, idx as sidx, code
Cp,L=strong_vecs()
cp=Cp[scols]; l=L[scols]
def b(x,n): return ''.join(str(x>>i&1) for i in range(n))
for ph in ['s','sdg']:
  for phm in ['s','sdg']:
    V=app(base,WB+[(ph,X0),('h',X0),(phm,M),('ch',QJ,M)])
    print('==',ph,phm)
    for name,v in (('C+',cp),('L',l)):
        w=V@v; nz=np.nonzero(abs(w)>1e-9)[0]
        print(name,' + '.join('%s*%s'%(np.round(w[k],3),b(k,n)) for k in nz))
    occ=np.nonzero(np.linalg.norm(V,axis=1)>1e-9)[0]
    print('occupied rows (x0 x1 y0 y1 mp m qj A2 A3):',[b(k,n) for k in occ])

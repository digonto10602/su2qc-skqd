from t4 import *
import sys
key=sys.argv[1]; z=sys.argv[2]=='1'
info,core,F,Hp,occ,ms=analyse(key,z)
n=info['nq']
print(info)
for i in occ:
    for j in occ:
        if i<j and abs(Hp[i,j])>1e-9:
            print(format(i,f'0{n}b')[::-1], format(j,f'0{n}b')[::-1], np.round(Hp[i,j],4))
print('nocc',len(occ))
H,st=fullH(D[key],info['nq'])
print(np.round(sorted(np.linalg.eigvalsh(H)),3))
print(np.round(sorted(np.linalg.eigvalsh(Hp)),3))
nz=[(i,j) for i in range(2**n) for j in range(2**n) if i<j and abs(Hp[i,j])>1e-9]
print(len(nz), [ (format(i,f'0{n}b')[::-1],format(j,f'0{n}b')[::-1]) for i,j in nz if i not in occ or j not in occ])
dg=[(format(i,f'0{n}b')[::-1],np.round(Hp[i,i],3)) for i in range(2**n) if abs(Hp[i,i])>1e-9]
print('diag',dg)

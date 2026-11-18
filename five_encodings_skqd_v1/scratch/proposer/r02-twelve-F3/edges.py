import pickle, numpy as np, itertools
d=pickle.load(open('data.pkl','rb'))
eta,S,H=d['eta=+1']; S=[int(s) for s in S]; H=H.real
E=[]
for i in range(80):
    for j in range(i+1,80):
        if abs(H[i,j])>1e-12: E.append((S[i],S[j],H[i,j]*2*np.sqrt(2)))
print(len(E))
D=sorted(set(a^b for a,b,_ in E)); print([format(x,'07b') for x in D])
# orthogonal complement
fs=[f for f in range(1,128) if all(bin(f&x).count('1')%2==0 for x in D)]
print('invariant functionals', [format(f,'07b') for f in fs])

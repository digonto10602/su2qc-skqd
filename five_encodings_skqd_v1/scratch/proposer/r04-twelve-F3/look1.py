import pickle, numpy as np, collections
D=pickle.load(open('scratch/proposer/r02-twelve-F3/data.pkl','rb'))
for key in ['eta=+1','eta=i']:
    eta,S,H=D[key]; S=[int(s) for s in S]; H=np.asarray(H)
    f=lambda s:''.join(str((s>>w)&1) for w in range(7))
    print(key)
    for i,s in enumerate(S):
        nb=[(S[k],H[i,k]) for k in range(80) if abs(H[i,k])>1e-12]
        if len(nb)>=2 or (len(nb)==1 and abs(nb[0][1])>0.36):
            print(f(s), [(f(l), np.round(v*2*np.sqrt(2),3)) for l,v in nb])

import pickle, numpy as np
d=pickle.load(open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r02-twelve-F3/data.pkl','rb'))
eta,S,H=d['eta=+1']; S=[int(s) for s in S]; H=H.real
bit=lambda s,w:(s>>w)&1
X0,X1,Y0,Y1,MP,M,J=range(7)
def newc(s):
    j,m,mp,y1=bit(s,J),bit(s,M),bit(s,MP),bit(s,Y1)
    u=mp^y1
    t1=bit(s,X0)^bit(s,X1)^bit(s,Y0)^bit(s,Y1)
    t2=bit(s,J)^bit(s,X0)^bit(s,X1)
    t3=bit(s,M)^bit(s,MP)^bit(s,X0)^bit(s,Y0)
    return (j,m,mp,u,t1,t2,t3)
idx={s:i for i,s in enumerate(S)}
chains=[]  # (center, [(leaf,sign)...])
for i,s in enumerate(S):
    if bit(s,J)==0:
        nb=[(S[k],int(round(H[i,k]*2*np.sqrt(2)))) for k in range(80) if abs(H[i,k])>1e-12]
        if nb: chains.append((s,nb))

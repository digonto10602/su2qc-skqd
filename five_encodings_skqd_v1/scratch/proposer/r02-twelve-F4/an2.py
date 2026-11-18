import numpy as np
S=np.load("S.npy"); H=np.load("H1.npy").real
bit=lambda s,w:(int(s)>>w)&1
def tau(s):
    x0,x1,y0,y1,mp,m,qj=[bit(s,w) for w in range(7)]
    u=x0^m; X=x0^x1; v=y0^mp; Y=y0^y1
    return dict(qj=qj,m=m,mp=mp,u=u,v=v,Xt=X^qj,Yt=Y^qj)
def lab(s):
    t=tau(s); return f"q{t['qj']} m{t['m']} p{t['mp']} u{t['u']} v{t['v']}"
n=len(S)
for i in range(n):
    if bit(S[i],6)==0:
        nb=[j for j in range(n) if abs(H[i,j])>1e-12]
        if nb:
            t=tau(S[i]); print("class",(t['Xt'],t['Yt']),"center",lab(S[i]),"->",[(lab(S[j]),round(H[i,j]*2*np.sqrt(2))) for j in nb])

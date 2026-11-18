from tool import *
# chain data in original coordinates, for eta=+1
def par(x): return bin(x).count('1')&1
comp=components(CTX)
WEAK=[]; STRONG=None
for c in comp:
    if len(c)==3:
        js=[i for i in c if not (S[i]>>QJ)&1]; assert len(js)==1
        C=js[0]; L=[i for i in c if i!=C]
        WEAK.append((S[C],[(S[l],H[c[0]*0+C,l].real) for l in L]))
    elif len(c)==6:
        cs=[i for i in c if not (S[i]>>QJ)&1]; ms=[i for i in c if (S[i]>>QJ)&1]
        STRONG=([S[i] for i in cs],[S[i] for i in ms],{(S[a],S[b]):H[a,b].real for a in cs for b in ms})
ISO=[S[c[0]] for c in comp if len(c)==1]
if __name__=='__main__':
    print(len(WEAK),STRONG,len(ISO))

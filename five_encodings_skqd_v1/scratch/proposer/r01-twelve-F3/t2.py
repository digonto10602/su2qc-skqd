from sim8 import *
ctx = ctxs()['eta=+1']
# no frames: show TT couplings in raw 8-bit
G,V = transformed(ctx, [])
def raw(a):
    b=[(a>>w)&1 for w in range(8)]
    return f"L[x{b[0]}{b[1]} q{b[5]} J{b[6]}] R[y{b[2]}{b[3]} q{b[4]} J{b[7]}]"
D=G.shape[0]
for a in range(D):
    for c in range(a+1,D):
        if abs(G[a,c])>1e-9 and ((a>>5)&1)==0 and (a>>6)&1==0 and (a&3) in (0,3) and ((a>>2)&3) in (0,3): print(raw(a),'--',raw(c), f"{G[a,c].real:+.4f}")

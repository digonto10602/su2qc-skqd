from sim8 import *
ctx = ctxs()['eta=+1']
G,V = transformed(ctx, frames())
D=G.shape[0]
for a in range(D):
    for c in range(a+1,D):
        if abs(G[a,c])>1e-9: print(fmt8(a),'--',fmt8(c), f"{G[a,c].real:+.4f}")

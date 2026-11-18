from common import *
import sys
cs = ctxs(); ctx = cs['eta=+1']
def fmt(a):
    b=[(a>>w)&1 for w in range(7)]
    return f"A{b[0]}M{b[5]}p{b[1]} | B{b[2]}M{b[4]}p{b[3]} | j{b[6]}"
def cswap(b,c,t1,t2):
    b.cx(t2,t1); b.ccx(c,t1,t2); b.cx(t2,t1)
def fill(b):
    b.cx(0,1); b.cx(2,3)
    b.x(1); cswap(b,1,0,5); b.x(1)
    b.x(3); cswap(b,3,2,4); b.x(3)
G,V,n = transformed(ctx, fill)
show(G,n,fmt=fmt)

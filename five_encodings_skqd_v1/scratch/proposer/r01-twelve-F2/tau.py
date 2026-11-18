import numpy as np, sys
sys.path.insert(0,'scratch/proposer/r01-twelve-F2')
from data import *
ctx,S,H = load()
X0,X1,Y0,Y1,MP,M,QJ = range(7)
def bit(s,w): return (s>>w)&1
def cx(s,c,t): return s ^ (bit(s,c)<<t)
ops = [(M,X0),(M,X1),(MP,Y0),(MP,Y1),(QJ,X0),(QJ,Y0),(X0,X1),(X0,Y0),(X0,Y1)]
def f(s):
    for c,t in ops: s = cx(s,c,t)
    return s
F = np.array([f(int(s)) for s in S])
def nm(s):
    b=[bit(s,w) for w in range(7)]
    return f"tau={b[1]}{b[2]}{b[3]} w={b[0]} m={b[5]} m'={b[4]} j={b[6]}"
# components
n=len(S); seen=[-1]*n; comps=[]
for i in range(n):
    if seen[i]>=0: continue
    st=[i]; seen[i]=len(comps); comp=[]
    while st:
        a=st.pop(); comp.append(a)
        for j in range(n):
            if abs(H[a,j])>1e-12 and seen[j]<0: seen[j]=len(comps); st.append(j)
    comps.append(sorted(comp))
from collections import defaultdict
blk=defaultdict(list)
for i in range(n): blk[(F[i]>>1)&7].append(i)
for t in sorted(blk):
    print('=== tau', format(t,'03b')[::-1], 'n states', len(blk[t]))
    for i in sorted(blk[t], key=lambda i:(bit(F[i],6),F[i])):
        nb=[(nm(F[j]), round(H[i,j].real*2*np.sqrt(2))) for j in range(n) if abs(H[i,j])>1e-12]
        print('  ', nm(F[i]), desc(S[i]), nb)

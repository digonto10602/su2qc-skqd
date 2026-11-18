from common import *
def get_chains(ctx):
    S=np.asarray(ctx.states); H=np.asarray(ctx.h); n=len(S)
    seen=[-1]*n; comps=[]
    for i in range(n):
        if seen[i]>=0: continue
        st=[i]; seen[i]=len(comps); comp=[]
        while st:
            a=st.pop(); comp.append(a)
            for k in range(n):
                if abs(H[a,k])>1e-12 and seen[k]<0: seen[k]=len(comps); st.append(k)
        comps.append(sorted(comp))
    weak=[]; strong=None
    for comp in comps:
        if len(comp)==3:
            deg=[sum(abs(H[a,b])>1e-12 for b in comp) for a in comp]
            ci=comp[deg.index(2)]; ls=[a for a in comp if a!=ci]
            weak.append((int(S[ci]),int(S[ls[0]]),int(S[ls[1]]), H[ci,ls[0]], H[ci,ls[1]]))
        elif len(comp)==6:
            j0=[a for a in comp if not (S[a]>>6)&1]; j1=[a for a in comp if (S[a]>>6)&1]
            strong=([int(S[a]) for a in j0],[int(S[a]) for a in j1], H[np.ix_(j0,j1)])
    return weak, strong
if __name__=="__main__":
    c=ctxs()[1]
    w,s=get_chains(c)
    for x in w: print(label(x[0]),'|',label(x[1]),label(x[2]), x[3].real, x[4].real)
    print(s)

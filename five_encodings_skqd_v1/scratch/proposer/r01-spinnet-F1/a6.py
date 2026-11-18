from common import *
bit=lambda s,w:(s>>w)&1
for ctx in ctxs():
    r=ctx.roles; L=r['link']; n=ctx.n_data
    st=[int(s) for s in ctx.states]; h=np.asarray(ctx.h); idx={s:i for i,s in enumerate(st)}
    out=[]
    for side in ('x','y'):
        v=r[side]['vertex']; oth=[w for w in r[side]['links'] if w!=L]
        if len(oth)<2: out.append(f"{side}:2val"); continue
        vecs=set()
        for i,s in enumerate(st):
            if bit(s,L)==1 and all(bit(s,w) for w in oth) and bit(s,v)==0:
                s1=s|(1<<v)
                if s1 not in idx: continue
                j=idx[s1]
                # couplings of the pair to L0 states
                for k,t in enumerate(st):
                    a,b=h[i,k],h[j,k]
                    if abs(a)>1e-12 or abs(b)>1e-12:
                        nrm=np.hypot(abs(a),abs(b)); vecs.add((round((a/nrm).real,4),round((b/nrm).real,4),round((a/nrm).imag,4)))
        out.append(f"{side}: v={v} oth={oth} vecs={sorted(vecs)}")
    print(ctx.case, r['x']['links'], r['y']['links'], ' | '.join(out))

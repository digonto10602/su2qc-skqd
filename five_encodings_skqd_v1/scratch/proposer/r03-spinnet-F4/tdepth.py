import sys, pickle, importlib.util, numpy as np
D=pickle.load(open("cases.pkl","rb"))
spec=importlib.util.spec_from_file_location("m",sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def lower(gl):
    out=[]
    for o in gl:
        n=o[0]
        if n=='cz': a,b=o[1],o[2]; out+=[('h',b),('cx',a,b),('h',b)]
        elif n=='ch': c,t=o[1],o[2]; out+=[('s',t),('h',t),('t',t),('cx',c,t),('tdg',t),('h',t),('sdg',t)]
        elif n=='rccx': a,b,t=o[1],o[2],o[3]; out+=[('h',t),('t',t),('cx',b,t),('tdg',t),('cx',a,t),('t',t),('cx',b,t),('tdg',t),('h',t)]
        else: out.append(o)
    return out
def depth(gl):
    lev={}; d=0
    for o in gl:
        ws=[o[2]] if o[0]=='rz' else list(o[1:])
        L=max(lev.get(w,0) for w in ws)+1
        for w in ws: lev[w]=L
        d=max(d,L)
    return d
mx=0
for k in D:
    c=m.Case(int(D[k]['n']), D[k]['roles'], [int(s) for s in D[k]['states']], np.asarray(D[k]['h']))
    (desc,sup),r=m.choose(c)
    R=m.rotation_ops(c.L,r[3],r[4],0.37)
    gl=m.basic(m.full_ops(r[1],R)) if hasattr(m,'basic') else None
    d=depth(lower(gl)); mx=max(mx,d)
    print(k,r[0],d)
print('max',mx)

from recipe3 import *
key='2x3-hop0'; d=D[key]
fm={'x':'-','y':'anc'}
import recipe
for shift in (0, 2*np.pi, -2*np.pi):
    orig=recipe.clebsch_ops
    def patched(L,g,v,ang,variant,_o=orig,_s=shift): return _o(L,g,v,ang+_s,variant)
    import recipe3
    recipe3.clebsch_ops=patched
    for pe in ('x','y'):
        pre,nq,info=prefix3(d,pe,fm)
        cand=sorted(set(info['btw']+list(info['flags'].values())+info['xo']+info['yo']))
        best=None
        for desc,seq in blocks(info):
            if len(desc[6])!=2: continue
            e=evaluate(d,pre,nq,info,seq,cand)
            if e and (best is None or e<best[0]): best=(e,desc)
        print(shift,pe,best)
    recipe3.clebsch_ops=orig

from recipe import *
for key in ['2x2-hop1','2x2-hop0']:
    d=D[key]
    pre,nq,info=prefix(d,'x','full')
    L,M,vx,vy=info['L'],info['M'],info['vx'],info['vy']
    seq=[('cx',vx,vy),('ch',vy,vx)]+marg(L,M,vy,0,0,0)
    for gz in range(4):
        G=([('z',vx)] if gz&1 else [])+([('z',vy)] if gz&2 else [])
        F=pre+G+seq
        for cand in (None,):
            rr=align2(d,F,nq,L,maxs=2,cand=cand)
            if rr: print(key,gz,fcost(F),rr[0],rr[1]['nrot'],[sorted(t) for t,_ in rr[1]['terms']])

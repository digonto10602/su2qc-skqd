from s5 import *
import collections
rows_n=int(sys.argv[2]) if len(sys.argv)>2 else 24
ex=extras_list(traj,len(ops0))
for even in [True]:
    L,mods=make(rows_n,even)
    S=collections.defaultdict(list)
    for g,pos,vec in ex:
        S[syn(L,mods,(R[:rows_n]@vec)%8)].append((g,pos))
    cnt=collections.Counter()
    for kinds in itertools.product(['rccx','rccxc'],repeat=5):
        for sw in itertools.product([0,1],repeat=5):
            ops=base+variant(kinds,sw)
            _,ph=run_classical(ops,st)
            tgt=syn(L,mods,(-(R[:rows_n]@ph+const[:rows_n]))%8)
            if tgt in S:
                cnt[(kinds,sw)]+=1
                if len(cnt)<5: print(kinds,sw,S[tgt][:6])
    print(len(cnt))

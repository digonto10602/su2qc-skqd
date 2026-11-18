from tool import *
from gen import *
from irls import sparse_walsh_multi
import sys,time
for key in sys.argv[1:]:
    ctx=ctx_of(key)
    b=best_for_case(ctx)
    fr=b[1]; nanc=b[3]; n=ctx.n_data+nanc; L=ctx.roles['link']
    V=images([int(s) for s in ctx.states],n,fr); typ,D=pivot_D(V,np.asarray(ctx.h),L)
    others,Dr=compress_bits(D,n,L)
    t0=time.time(); sup=sparse_walsh_multi(Dr,n-1,costf=lambda s:(walk_cost(list(s))[0],len(s))); t1=time.time()
    print(key,'LP',b[2]['nrot'],b[2]['walk'],'IRLS',len(sup),walk_cost(list(sup))[0],'%.2fs'%(t1-t0))

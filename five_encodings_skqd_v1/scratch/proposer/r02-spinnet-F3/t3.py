import sys; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
from tool import *
from collections import Counter
import tool
for key in tool._cases:
    ctx=load(key); h=np.asarray(ctx.h)
    w=np.linalg.eigvalsh(h)
    print(key, ctx.n_data, len(ctx.states), sorted(Counter(np.round(np.abs(w),4)).items()))

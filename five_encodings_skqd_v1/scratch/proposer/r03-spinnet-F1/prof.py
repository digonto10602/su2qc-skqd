import sys, cProfile, pstats
sys.path.insert(0,'scratch/proposer/r03-spinnet-F1')
from dmod import *
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
key=sys.argv[1]
c=[c for c in t.cases("full") if c.key==key][0]
ctx=c.context(0.37)
st=[int(s) for s in ctx.states]; hz=hnz(np.asarray(ctx.h))
opt=dict(HINTS[key][0])
cProfile.run('out=frame_eval(ctx,opt,st,hz)','/tmp/claude-1000/prof.out')
print(len(out), min(o[0] for o in out))
pstats.Stats('/tmp/claude-1000/prof.out').sort_stats('cumtime').print_stats(18)

import cProfile,pstats,sys
from common import *
from harness import load
m=load('proto3.py')
c=[c for c in TASK.cases('full') if c.key==sys.argv[1]][0]
ctx=c.context(0.37)
cProfile.run('m.plan(ctx)','/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/p.out')
pstats.Stats('/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/p.out').sort_stats('cumtime').print_stats(14)

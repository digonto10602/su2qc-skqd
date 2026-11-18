import sys, cProfile, pstats, importlib.util
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location("p",sys.argv[1]); p=importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
t=tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key==sys.argv[2]][0]
ctx=c.context(0.37)
cProfile.run('p.plan(ctx)','/tmp/claude-1000/prof2.out')
pstats.Stats('/tmp/claude-1000/prof2.out').sort_stats('cumtime').print_stats(25)

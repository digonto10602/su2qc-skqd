import sys, time, importlib.util, cProfile, pstats; sys.path.insert(0,'scratch/proposer/r02-spinnet-F3')
import tool
spec=importlib.util.spec_from_file_location('cand',sys.argv[1]); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
ctx=tool.load(sys.argv[2])
cProfile.run('b=C._plan_frame(ctx)','/tmp/claude-1000/prof.out')
p=pstats.Stats('/tmp/claude-1000/prof.out'); p.sort_stats('cumtime').print_stats(14)

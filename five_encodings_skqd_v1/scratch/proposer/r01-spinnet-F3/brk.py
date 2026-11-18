import sys, time, importlib.util, cProfile, pstats; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *
spec=importlib.util.spec_from_file_location("prog",sys.argv[1]); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
ctx=get(sys.argv[2])
# monkeypatch to capture best
orig=P._peephole
def pp(ops):
    print("ops before peephole cx", P._cx_cost(ops)); return orig(ops)
P._peephole=pp
if len(sys.argv)>3:
    cProfile.run("pl=P._plan(ctx)","/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/prof")
    pstats.Stats("/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/prof").sort_stats("cumtime").print_stats(12)
else:
    pl=P._plan(ctx)
ops,nanc=pl
for op in ops: print(op if op[0] not in('rz','ry') else (op[0],op[1],round(op[2],3)))

import sys, time, importlib.util; sys.path.insert(0,'scratch/proposer/r01-spinnet-F3')
from common import *
spec=importlib.util.spec_from_file_location("prog",sys.argv[1]); P=importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
for ctx in ctxs():
    pl=P._plan(ctx)
    print(ctx.case, P._LAST[0], P._LAST[1], P._LAST[2])
    for W in P._LAST[3]: print("     ",W)

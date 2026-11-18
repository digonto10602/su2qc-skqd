import numpy as np, sys
exec(open('endbfs.py').read().split("def check(F):")[0].replace("side = sys.argv[1] if len(sys.argv)>1 else 'L'","side=SIDE"), globals()) if False else None

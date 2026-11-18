import sys
import numpy as np
from collections import Counter
from fenc.compress import tasks
t=tasks.get("spinnet-hop")
c=[c for c in t.cases("full") if c.key==sys.argv[1]][0]
ctx=c.context(0.37); st=[int(s) for s in ctx.states]
wires=[int(x) for x in sys.argv[2].split(',')]
print(ctx.roles)
cnt=Counter(tuple((s>>w)&1 for w in wires) for s in st)
for k in sorted(cnt): print(k,cnt[k])

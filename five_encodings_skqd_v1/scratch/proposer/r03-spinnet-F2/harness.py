import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import fenc.compress.tasks as T
CASES = T.get('spinnet-hop').cases('full')
def ctxs(theta=0.37, keys=None):
    out = []
    for c in CASES:
        if keys and c.key not in keys:
            continue
        out.append(c.context(theta))
    return out

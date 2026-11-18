import sys
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
import numpy as np
import fenc.compress.tasks as T
TASK = T.get('spinnet-hop')
def ctxs(mode='full', theta=0.37):
    return [c.context(theta) for c in TASK.cases(mode)]

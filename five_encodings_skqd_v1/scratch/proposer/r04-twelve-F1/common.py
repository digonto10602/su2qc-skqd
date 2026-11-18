import sys, importlib.util, cmath
import numpy as np
sys.path.insert(0, '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
ROOT = '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/'

def load(path, name='prog'):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

PAR = load(ROOT + 'compress/programs/twelve-hop/F1/003-z8-rccx-frame.py', 'par')

def ctxs(theta=0.37):
    return [c.context(theta) for c in tasks.get('twelve-hop').cases('full')]

def prep(ctx):
    phi = cmath.phase(ctx.eta)
    S = np.asarray(ctx.states, dtype=np.int64)
    H = np.asarray(ctx.h)
    d = np.exp(1j * phi * (((S >> 0) & 1) + ((S >> 1) & 1)))
    h1 = d.conj()[:, None] * H * d[None, :]
    comps, cent = PAR.components(h1)
    return S, h1, comps, cent

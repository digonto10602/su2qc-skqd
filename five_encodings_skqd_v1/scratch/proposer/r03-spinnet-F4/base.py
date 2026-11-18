import pickle, numpy as np, time, sys
sys.path.insert(0,'.')
import lib
D=pickle.load(open("cases.pkl","rb"))
def case(k):
    d=D[k]; return lib.Case(int(d['n']), d['roles'], [int(s) for s in d['states']], np.asarray(d['h']))

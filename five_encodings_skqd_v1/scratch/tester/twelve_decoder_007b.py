"""Tester 007b: 2x4 independent support counts from V; 2^24-key chunking/timing; edge inputs."""
import sys, time, json, resource
import numpy as np
STUDY="/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1"
sys.path[:0]=[STUDY+"/src",STUDY+"/vendor/su2qc-encoding-0eb4b72/src"]
import fenc.ks as ks
from fenc.codecs import get_codec, Reject
c=get_codec("twelve",4); M=ks.model(4)
tw=np.asarray(M.basis.twoB)
res={}
R=[];C=[]
for k in range(M.basis.dim):
    kk,aa=c.encode(k); m=np.abs(aa)>1e-14; R.append(np.asarray(kk)[m]); C.append(np.full(m.sum(),tw[k],np.int8))
R=np.concatenate(R); C=np.concatenate(C)
for t in sorted(set(tw.tolist())):
    own=len(np.unique(R[C==t])); res[t]=(own,c.support_count(t)); print("2x4 twoB",t,"own",own,"codec",c.support_count(t), "OK" if own==c.support_count(t) else "FAIL")
del R,C
rng=np.random.default_rng(20261116)
big=rng.integers(0,1<<46,1<<24,dtype=np.int64)
t=time.time(); a=c.accepts(big,0); print("2^24 keys accepts: %.2fs accepted=%d shape=%s dtype=%s"%(time.time()-t,a.sum(),a.shape,a.dtype))
print("maxrss MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
print("empty:", c.accepts(np.array([],dtype=np.int64),0).shape, c.classify(np.array([],dtype=np.int64)).shape)
print("list input:", c.accepts([0, 1],None), "uint64 input:", c.accepts(np.array([0],dtype=np.uint64),None))
try: c.decode(0,0)
except Reject as e: print("decode(0,0) ->",e)
try: c.decode(np.int64(0))
except Reject as e: print("decode(np.int64 0) ->",e)

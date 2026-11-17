"""Hypothesis test (no source edited): clip rounding-noise string probabilities (|A|^2 < 1e-24 w) to exactly 0 in BOTH the production
sample() (monkeypatched copy living here) and in my independent sampler; if the two then agree record by record, the only cause of the
twelve mismatch is the 'exact zero vs rounding noise' RNG consumption of numpy's multinomial."""
import sys, json, random, glob, numpy as np
sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src"); sys.path.insert(0,"/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/034")
from fenc import skqd_run, ks
from fenc.codecs import get_codec
import spot
CLIP=1e-24
def sample_clip(name, Lx, psi, shots, rng):
    codec = get_codec(name, Lx); psi=np.asarray(psi,dtype=np.complex128)
    p=np.abs(psi)**2; tot=p.sum(); draws=rng.multinomial(int(shots), p/tot); nz=np.nonzero(draws)[0]
    if codec.unit: return {int(codec.encode(int(k))[0][0]): int(draws[k]) for k in nz}
    class_of, members = skqd_run._classes(Lx)
    n_c=np.bincount(class_of[nz],weights=draws[nz],minlength=len(members)).astype(np.int64); out={}
    for c in np.nonzero(n_c)[0]:
        keys,T=skqd_run._class_table(Lx,int(c)); w=p[members[c]].sum(); pr=np.abs(T@psi[members[c]])**2
        pr=np.where(pr<CLIP*w,0.0,pr)
        d=rng.multinomial(int(n_c[c]),pr/pr.sum())
        for i in np.nonzero(d)[0]: out[int(keys[i])]=int(d[i])
    return out
skqd_run.sample=sample_clip
# own sampler with clip: re-implement via spot.own_record with a patched amplitude clip
import types
src=open(spot.__file__).read().replace("q = np.array([abs(amp[s]) ** 2 for s in ks_sorted]); q = q / q.sum()",
  "q = np.array([abs(amp[s]) ** 2 for s in ks_sorted]); q = np.where(q < %g * sum(abs(psi[b])**2 for b in classes[ci]), 0.0, q); q = q / q.sum()" % CLIP)
mod=types.ModuleType("spot_clip"); mod.__file__="spot_clip.py"; exec(compile(src.split('if __name__')[0],"spot_clip","exec"),mod.__dict__)
recs=[("twelve",3,4.0,0,100,20261117),("twelve",3,2.0,0,100,20261118),("twelve",3,2.0,0,300,20261119),("twelve",4,2.0,0,100,20261118),("twelve",4,2.0,0,1000,20261117),("twelve",4,4.0,2,1000,20261117),
      ("twelve",4,2.0,0,30000,20261119),("twelve",3,4.0,0,1000,20261116)]
ok=0
for k in recs:
    a=skqd_run.run_cell(*k[:4],k[4],k[5])
    b=mod.own_record(*k)
    eq=a["indices_sha256"]==b["sha"]; ok+=eq
    print(k,"clipped production vs clipped own: sha_eq",eq,"size",a["size"],b["size"],"dER %.1e"%(a["ER"]-b["ER"]),flush=True)
print("agree",ok,"/",len(recs))

import sys, time
sys.path.insert(0, "/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src")
import numpy as np, fenc
from fenc import ks, skqd_run
Lx, g2 = 4, 4.0
for twoB, ns in ((2, (4100, 5500)), (0, (5000,))):
    sec = np.asarray(ks.model(Lx).basis.sector(twoB))
    ks._reference(Lx, g2, twoB, 0.75); skqd_run._H(Lx, g2, 0.75)
    for n in ns:
        B = np.sort(np.random.default_rng(11).choice(sec, n, replace=False))
        t = time.time(); d = skqd_run.solve(Lx, g2, twoB, B, route="dense"); td = time.time() - t
        t = time.time(); s = skqd_run.solve(Lx, g2, twoB, B, route="sparse"); ts = time.time() - t
        print(f"2B={twoB} |B|={n}: dense {td:.1f}s sparse {ts:.2f}s |dER|={abs(d['ER']-s['ER']):.1e} |drH|={abs(d['rH']-s['rH']):.1e} "
              f"|dKT|={abs(d['kato_temple'][0]-s['kato_temple'][0]):.1e} routes {d['route']}/{s['route']}", flush=True)
for twoB in (2, 0):
    sec = ks.model(Lx).basis.sector(twoB)
    t = time.time(); s = skqd_run.solve(Lx, g2, twoB, sec); ts = time.time() - t
    print(f"whole sector 2B={twoB} |B|={len(sec)}: sparse {ts:.1f}s route {s['route']} ER-E0={s['error']:.2e} rH={s['rH']:.2e} recall {s['recall']}", flush=True)

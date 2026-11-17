import json, glob, collections, math
R='results'
ENC=['twelve','spinnet','lsh']; LAT=['2x2','2x3','2x4']
def load(n): return json.load(open(n))
# ---------- SKQD
recs=[]
for f in sorted(glob.glob(f'{R}/skqd/*_g?.json')): recs+=load(f)['records']
cells=collections.defaultdict(lambda: collections.defaultdict(list))
for r in recs: cells[(r['name'],f"2x{r['Lx']}",r['g2'],r['twoB'])][r['shots']].append(r)
S=load(f'{R}/skqd/summary.json')['cells']
def gn(g): return f"g2={int(g)}"
def f1(x): return f"{x:.3e}"
out=[]
out.append("### Table A: SKQD per cell (source `results/skqd/<enc>_<lat>_g<g2>.json`, key `records[*]`, fields `error`, `size`, `dim`, `recall`; first-shots from `results/skqd/summary.json` key `cells[<cell>].first_shots_max_error_le`)\n")
out.append("Point 1 = $(g^2,m)=(4,0.75)$, point 2 = $(2,0.375)$. $B$ = baryon number ($2B$ in the files). err = $E_R-E_0$, max over 5 seeds; values below $10^{-14}$ in modulus are rounding noise around 0. last = 100000 shots/circuit.\n")
out.append("| enc | lat | g2 | B | dim | err mean @10 | err max @10 | err max @100 | err max @1000 | err max @1e5 | size @10 | size @1e5 | recall mean @10 | recall min @1e5 | first shots max err<=1e-2 | first shots max err<=1e-3 |")
out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
rows=[]
for e in ENC:
  for L in LAT:
    for g in (4.0,2.0):
      for b in (0,2):
        per=cells[(e,L,g,b)]; key=f"{e}|{L}|{gn(g)}|2B={b}"; c=S[key]
        dim=per[10][0]['dim']
        def em(s): return sum(r['error'] for r in per[s])/5
        def eM(s): return max(r['error'] for r in per[s])
        def sz(s): return sum(r['size'] for r in per[s])/5
        def rc(s): return sum(r['recall'] for r in per[s])/5
        def rmin(s): return min(r['recall'] for r in per[s])
        fs=c['first_shots_max_error_le']
        out.append(f"| {e} | {L} | {int(g)} | {b//2} | {dim} | {f1(em(10))} | {f1(eM(10))} | {f1(eM(100))} | {f1(eM(1000))} | {f1(eM(100000))} | {sz(10):.1f} | {sz(100000):.1f} | {rc(10):.3f} | {rmin(100000):.3f} | {fs['0.01']} | {fs['0.001']} |")
out.append("")
out.append("### Table B: full grid (same sources). For every cell and shot value: error mean / max over 5 seeds, size mean, recall mean / min\n")
out.append("| enc | lat | g2 | B | shots | err mean | err max | size mean (min-max) | recall mean | recall min |")
out.append("|---|---|---|---|---|---|---|---|---|---|")
import csv
w=csv.writer(open('scratch/tester/035/skqd_table.csv','w')); w.writerow(['enc','lat','g2','B','shots','err_mean','err_max','err_min','size_mean','size_min','size_max','recall_mean','recall_min','recall_max'])
for e in ENC:
  for L in LAT:
    for g in (4.0,2.0):
      for b in (0,2):
        per=cells[(e,L,g,b)]
        for s in sorted(per):
            er=[r['error'] for r in per[s]]; sz=[r['size'] for r in per[s]]; rc=[r['recall'] for r in per[s]]
            w.writerow([e,L,int(g),b//2,s,sum(er)/5,max(er),min(er),sum(sz)/5,min(sz),max(sz),sum(rc)/5,min(rc),max(rc)])
            out.append(f"| {e} | {L} | {int(g)} | {b//2} | {s} | {f1(sum(er)/5)} | {f1(max(er))} | {sum(sz)/5:.1f} ({min(sz)}-{max(sz)}) | {sum(rc)/5:.4f} | {min(rc):.4f} |")
out.append("")
# ---------- coincidences, recomputed
sp_lsh=0; sp_lsh_eq=0; err_eq=0; tri=0; tri_eq=0; tw_sp_diff=collections.Counter()
by={(r['name'],r['Lx'],r['g2'],r['twoB'],r['shots'],r['seed']):r for r in recs}
for k,r in by.items():
    if k[0]=='spinnet':
        l=by[('lsh',)+k[1:]]; sp_lsh+=1; sp_lsh_eq+= r['indices_sha256']==l['indices_sha256']; err_eq+= (r['error']==l['error'] and r['size']==l['size'] and r['recall']==l['recall'])
        t=by[('twelve',)+k[1:]]
        if k[1]==2:
            tri+=1; tri_eq+= (t['indices_sha256']==r['indices_sha256']==l['indices_sha256'])
        else:
            tw_sp_diff[(k[1], t['indices_sha256']!=r['indices_sha256'])]+=1
out.append(f"### Coincidences (recomputed from the record files)\n\n- spinnet vs lsh: {sp_lsh_eq}/{sp_lsh} records with identical `indices_sha256`; {err_eq}/{sp_lsh} with identical error, size and recall.\n- 2x2 triples (twelve, spinnet, lsh): {tri_eq}/{tri} with identical `indices_sha256`.\n- twelve vs spinnet at 2x3 / 2x4 (records whose index hash differs, per Lx): {dict(tw_sp_diff)}\n")
# twelve vs spinnet size/err differences at 2x3, 2x4
for L in ('2x3','2x4'):
    n=0; d=[]
    for g in (4.0,2.0):
      for b in (0,2):
        for s in (10,100000):
            a=cells[('twelve',L,g,b)][s]; c=cells[('spinnet',L,g,b)][s]
            d.append((g,b//2,s, sum(r['size'] for r in a)/5, sum(r['size'] for r in c)/5, max(r['error'] for r in a), max(r['error'] for r in c)))
    out.append(f"twelve vs spinnet at {L}: (g2, B, shots, size_twelve, size_spinnet, errmax_twelve, errmax_spinnet)\n")
    for x in d: out.append(f"  - {x[0]:.0f}, {x[1]}, {x[2]}: {x[3]:.1f}, {x[4]:.1f}, {x[5]:.3e}, {x[6]:.3e}")
    out.append("")
# ---------- decoder
out.append("### Table C: decoder, single-bit flips (source `results/decoder/<enc>_<lat>.json` = with sector knowledge, `results/decoder/<enc>_<lat>_nosector.json` = without; key `sectors[B=0|B=1].detected_fraction`, `.flips`, `.mode`, `.detected_by`, `.random_acceptance`; the `with_sector` block inside `_nosector` files is cross-checked against the plain file)\n")
out.append("| enc | lat | B | mode | flips | detected with sector | detected without sector | stderr without | random acceptance with | random acceptance without | detected_by without sector |")
out.append("|---|---|---|---|---|---|---|---|---|---|---|")
xchk=0; xbad=[]
for e in ENC:
  for L in LAT:
    a=load(f'{R}/decoder/{e}_{L}.json')['sectors']; n=load(f'{R}/decoder/{e}_{L}_nosector.json')['sectors']
    for B in ('B=0','B=1'):
        ws=a[B]; ns=n[B]; nw=ns['with_sector']
        xchk+=1
        if not (nw['detected']==ws['detected'] and nw['detected_fraction']==ws['detected_fraction'] and nw['detected_by']==ws['detected_by'] and nw['random_acceptance']==ws['random_acceptance']): xbad.append((e,L,B))
        se=ns.get('detected_fraction_stderr_binomial', ns.get('detected_fraction_stderr'))
        out.append(f"| {e} | {L} | {B[-1]} | {ns['mode']} | {ns['flips']} | {ws['detected_fraction']:.4f} | {ns['detected_fraction']:.4f} | {se if se is None else f'{se:.1e}'} | {ws['random_acceptance']:.3e} | {ns['random_acceptance']:.3e} | {json.dumps(ns['detected_by'])} |")
out.append(f"\nCross-check with-sector block in `_nosector` vs plain file: {xchk-len(xbad)}/{xchk} identical; mismatches: {xbad}\n")
open('scratch/tester/035/tables.md','w').write('\n'.join(out))
print('\n'.join(out[:50])); print(out[-60:])

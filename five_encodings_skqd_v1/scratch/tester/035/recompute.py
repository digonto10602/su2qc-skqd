import json, glob, os, sys, math, collections
R = sys.argv[1]  # results dir
S = json.load(open(f'{R}/skqd/summary.json'))
grid = S['grid']
recs = []
files = sorted(glob.glob(f'{R}/skqd/*_g?.json'))
prov = []
for f in files:
    d = json.load(open(f))
    p = d['provenance']
    prov.append((os.path.basename(f), d['status'], p['git_commit'], p['git_dirty_study'], p['git_dirty_package_src'], p['git_dirty_data'], len(d['records']), d['failures'], d['not_run'], p.get('provenance_errors')))
    recs += d['records']
print(len(files), 'files', len(recs), 'records')
cells = collections.defaultdict(lambda: collections.defaultdict(list))
keys = collections.Counter()
for r in recs:
    lat = f"2x{r['Lx']}"
    keys[(r['name'], r['Lx'], r['g2'], r['twoB'], r['shots'], r['seed'])] += 1
    cells[(r['name'], lat, r['g2'], r['twoB'])][r['shots']].append(r)
print('unique keys', len(keys), 'max mult', max(keys.values()))
exp = [(e, L, g, b, s, sd) for e in grid['encodings'] for L in grid['lattices'] for g in grid['points'] for b in grid['sectors_twoB'] for s in grid['shots'] for sd in grid['seeds']]
print('expected', len(exp), 'missing', sum(1 for k in exp if k not in keys), 'extra', sum(1 for k in keys if k not in set(exp)))
def stats(v): return {'mean': sum(v)/len(v), 'min': min(v), 'max': max(v)}
def fmtg(g): return f"g{int(g)}" if float(g).is_integer() else f"g{g}"
bad = 0; ncmp = 0; maxdiff = 0.0
def gname(g): return f"g2={int(g)}" if float(g).is_integer() else f"g2={g}"
mine = {}
for (e, lat, g, b), per in cells.items():
    key = f"{e}|{lat}|{gname(g)}|2B={b}"
    first = {}
    for lev in grid['error_levels']:
        first[str(lev)] = None
        for s in grid['shots']:
            if max(r['error'] for r in per[s]) <= lev:
                first[str(lev)] = s; break
    mine[key] = (per, first)
sc = S['cells']
print('cells mine', len(mine), 'summary', len(sc), 'same keys', set(mine) == set(sc))
for key, (per, first) in mine.items():
    c = sc[key]
    if c['first_shots_max_error_le'] != first:
        bad += 1; print('FIRST MISMATCH', key, c['first_shots_max_error_le'], first)
    for s in grid['shots']:
        ps = c['per_shots'][str(s)]
        for fld in ('error', 'size', 'recall'):
            st = stats([r[fld] for r in per[s]])
            for q in ('mean', 'min', 'max'):
                ncmp += 1
                d = abs(st[q] - ps[fld][q]); maxdiff = max(maxdiff, d)
                if d > 0 and not (d <= 1e-15 * max(1, abs(st[q]))):
                    bad += 1; print('MISMATCH', key, s, fld, q, st[q], ps[fld][q])
        if ps['n_seeds'] != len(per[s]): bad += 1; print('nseeds', key, s)
print('compared', ncmp, 'quantities; mismatches', bad, 'max abs diff', maxdiff)
bad_prov = [p for p in prov if not (p[1]=='DONE' and not p[3] and not p[4] and not p[5] and not p[7] and not p[8] and p[6]==90 and not p[9])]
print('provenance exceptions', bad_prov); print('commits', set(p[2] for p in prov))
print('all variational_ok', all(r['variational_ok'] for r in recs), 'rejected total', sum(sum(r['rejected'].values()) for r in recs), 'min error', min(r['error'] for r in recs))
json.dump({'n_records': len(recs), 'n_cells': len(mine), 'n_mismatch': bad, 'n_compared': ncmp, 'max_abs_diff': maxdiff}, open(sys.argv[2], 'w'), indent=1)

import sys, time, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/src')
from fenc.compress import tasks
spec=importlib.util.spec_from_file_location('cand', sys.argv[1]); cand=importlib.util.module_from_spec(spec); spec.loader.exec_module(cand)
t=tasks.get("spinnet-hop")
key=sys.argv[2]; fr=tuple(sys.argv[3].split(',')); toff=tuple(int(x) for x in sys.argv[4]); z=sys.argv[5]=='1'
c=[c for c in t.cases("full") if c.key==key][0]; ctx=c.context(0.37)
cand._DBG.clear()
p=cand._analyse(ctx,fr,toff,z)
for piv,rest,pts,terms in cand._DBG:
    print('piv',piv,'rest',rest)
    for k in sorted(pts): 
        if abs(pts[k])>1e-9: print('  ',k, round(pts[k],4))
    print(' zeros:',len([k for k in pts if abs(pts[k])<1e-9]),'of',len(pts))
    print(' terms',[(sorted(S),round(c,4)) for S,c in terms])

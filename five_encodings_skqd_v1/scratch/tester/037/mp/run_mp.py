import sys, importlib.util
sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/src'); sys.path.insert(0,'/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/037/mp')
spec=importlib.util.spec_from_file_location('m6r','/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scripts/m6_report.py')
m=importlib.util.module_from_spec(spec); sys.modules['m6r']=m; spec.loader.exec_module(m)
from skqd import skqd as pk
import fake_sm
orig=pk.support_metrics
print('real:',m.support_constants())
for name in ['good','changed_shape','int_eps','other_values']:
    pk.support_metrics=getattr(fake_sm,name)
    try: print(name,'->',m.support_constants())
    except m.ReportError as e: print(name,'-> ReportError:',e)
    except Exception as e: print(name,'-> OTHER',type(e).__name__,e)
pk.support_metrics=orig
print('restored:',m.support_constants())
# does main() stop (rc 2) and write nothing when pattern is missing?
import tempfile, os
pk.support_metrics=fake_sm.changed_shape
out='/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/037/out_mp'
rc=m.main(['--out',out]); print('main rc with missing pattern:',rc,'| md exists:',os.path.exists(out+'/five_encodings_report.md'))

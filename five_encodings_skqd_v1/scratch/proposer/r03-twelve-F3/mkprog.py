import sys
def make(path, kill, masks, ppath, variant=(0,3,0,3,3,2), fixes=[('s',19,0)], summary='x', disc=()):
    s=open('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/proposer/r03-twelve-F3/tmpl2.py').read()
    s=s.replace('__KILL__',repr(kill)).replace('__VARIANT__',repr(tuple(variant))).replace('__FIXES__',repr(list(fixes)))
    s=s.replace('__MASKS__',repr(list(masks))).replace('__PATH__',repr(list(ppath)))
    # docstring
    i=s.index('"""',3)
    doc='"""SUMMARY: '+summary+'\n'+''.join('DISCOVERY: '+d+'\n' for d in disc)
    s=doc+s[i:]
    s=s.replace('PARENT = "001"','PARENT = "002"')
    open(path,'w').write(s)
if __name__=='__main__':
    make('cand1.py',[('rccx',0,0,7,0,6),('rccx',2,0,3,0,0)],[0, 1, 4, 7, 8, 9, 16, 17, 28, 31, 100, 103, 106, 107, 112, 113, 125, 126],[0, 16, 17, 1, 9, 8, 28, 31, 7, 103, 107, 106, 126, 125, 113, 112, 100, 4, 0])

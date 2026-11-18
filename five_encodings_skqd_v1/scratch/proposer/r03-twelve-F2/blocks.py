from analyze import *
role={}
for i in range(len(st)):
    nz=np.nonzero(abs(h[i])>1e-12)[0]
    role[new[i]]= 'I' if len(nz)==0 else ('C' if len(nz)>=2 else 'L')
def _x():
  for tau in range(8):
    t=[(tau>>0)&1,(tau>>1)&1,(tau>>2)&1]
    print('tau X1Y0Y1=',t)
    for qj in (0,1):
        row=[]
        for x0 in (0,1):
          for mp in (0,1):
            for m in (0,1):
                code=x0|t[0]<<1|t[1]<<2|t[2]<<3|mp<<4|m<<5|qj<<6
                row.append(role.get(code,'.'))
        print('  qj=%d'%qj,' '.join(row), '  (x0,mp,m) order 000 001 010 011 100 101 110 111')

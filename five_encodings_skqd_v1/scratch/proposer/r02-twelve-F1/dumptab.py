import itertools
from jsearch import table
for tg in itertools.product([0,1],repeat=3):
    rows=table(tg)
    C=[sum(b<<i for i,b in enumerate(r[0]+(0,))) for r in rows]
    B=[sum(b<<i for i,b in enumerate(r[1]+(1,))) for r in rows]
    print(''.join(map(str,tg)),' '.join(map(str,C)),' '.join(map(str,B)))

import sys, pprint
src=open('prog_dev.py').read()
H=eval(open(sys.argv[1]).read().split('=',1)[1])
txt='HINTS = '+pprint.pformat(H,width=110,compact=True)+'\n'
src=src.replace('HINTS = {}\n',txt,1)
open(sys.argv[2],'w').write(src)
print('wrote',sys.argv[2])

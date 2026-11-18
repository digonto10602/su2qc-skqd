from wb import *
c = ctx(1)
x0,x1,y0,y1,qmp,qm,qj = range(7)
C = Circ(7)
C.cx(x0,x1).cx(y0,y1).cx(x0,y0)
C.mch([x1,y1], x0, '00')   # ctrl_state string little-endian? qiskit: ctrl_state str is big-endian over ctrls
C.cx(x0,y0)
C.cx(x0,qm).cx(y0,qmp)
C.mch([qj,x1], x0, '11')
C.mch([qj,y1], y0, '11')
Hp, comps, V = analyze(C, c)
print(len(comps))

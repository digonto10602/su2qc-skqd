from common import *
for ctx in ctxs():
    h=np.asarray(ctx.h); v=np.abs(h[np.abs(h)>1e-12])
    ex=np.array([0.25,np.sqrt(3)/4,1/np.sqrt(8),0.5,np.sqrt(6)/4,1/np.sqrt(2),np.sqrt(3)/8*np.sqrt(2)*0+0.1767766952966369,0.30618621784789724,0.5303300858899106])
    d=np.min(np.abs(v[:,None]-ex[None,:]),axis=1)
    print(ctx.case, 'max dev from exact moduli %.2e'%d.max(), sorted(set(np.round(v,8))))
    break
c=[c for c in TASK.cases('full') if c.key=='2x3-hop4'][0]; ctx=c.context(0.37); h=np.asarray(ctx.h)
v=np.abs(h[np.abs(h)>1e-12]); print(sorted(set(v.round(12))))
print(np.sqrt(3)/4, np.sqrt(6)/4)

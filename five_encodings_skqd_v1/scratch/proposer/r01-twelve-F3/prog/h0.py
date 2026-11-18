import numpy as np
S=np.diag([1,1j]); H=np.array([[1,1],[1,-1]])/np.sqrt(2); T=np.diag([1,np.exp(1j*np.pi/4)]); X=np.array([[0,1],[1,0]])
for name,A in [('SHTHSdg',S@H@T@H@S.conj().T),('SHTdgHSdg',S@H@T.conj()@H@S.conj().T),('SdgHTHS',S.conj().T@H@T@H@S),('SdgHTdgHS',S.conj().T@H@T.conj()@H@S)]:
    print(name, np.round(A@X@A.conj().T,4).tolist())

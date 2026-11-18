from chk import load_prog
m=load_prog('/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/compress/programs/twelve-hop/F2/004-merged-tau-strong-in-frame.py')
OUT=[('s', 3), ('s', 4), ('s', 5), ('cz', 2, 4), ('cz', 0, 1), ('cx', 6, 0), ('cx', 0, 1), ('cx', 5, 0), ('cx', 4, 0), ('cx', 6, 2), ('cx', 2, 3), ('cx', 0, 2), ('x', 1), ('x', 2), ('rccx', 1, 2, 7), ('x', 2), ('x', 3), ('rccx', 1, 3, 8), ('x', 1), ('x', 3), ('rccx', 0, 6, 5), ('s', 5), ('rccx', 1, 5, 0), ('cx', 2, 0), ('x', 0), ('x', 6), ('rccx', 6, 0, 4), ('z', 4), ('x', 0), ('x', 6), ('rccx', 6, 7, 0), ('x', 3), ('rccx', 3, 5, 4), ('x', 3), ('cx', 0, 4)]
print(m.FRAME==OUT)

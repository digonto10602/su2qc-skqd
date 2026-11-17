import importlib.util, pathlib, sys
STUDY = pathlib.Path("/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1")
spec = importlib.util.spec_from_file_location("m1_references", STUDY/"scripts"/"m1_references.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.OUT = pathlib.Path(sys.argv[1])
sys.exit(m.main())

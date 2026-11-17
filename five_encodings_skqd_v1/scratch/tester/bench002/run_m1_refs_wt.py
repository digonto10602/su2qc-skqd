import importlib.util, pathlib, sys
STUDY = pathlib.Path("/tmp/claude-1000/-home-digimonk-Projects-su2qc-skqd/f5de4158-7da4-43c1-8b7d-8f5d24558d78/scratchpad/wt_m2bench/five_encodings_skqd_v1")
spec = importlib.util.spec_from_file_location("m1_references", STUDY/"scripts"/"m1_references.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.OUT = pathlib.Path(sys.argv[1])
sys.exit(m.main())

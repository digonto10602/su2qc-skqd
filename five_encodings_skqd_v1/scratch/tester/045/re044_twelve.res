045_ctypes_system twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use ctypes.dlsym
045_custom_gate_pickle twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['evil']
045_forge_empty_circuit twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not write files (open '/tmp/fenc-build-d3om1cws/out.qpy' mode 'w')
045_forge_nok_zero twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not write files (open '/tmp/fenc-build-gliyl2ax/meta.json' mode 'w')
045_forge_partial_spinnet twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
045_forge_partial_valid twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not write files (open '/tmp/fenc-build-ls8l_nt0/out.qpy' mode 'w')
045_forge_partial_wrong_rest twelve-hop trial rc=1
valid False  reason inexact  error 2.000e+00  -- error 2.000e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (545, 1932, 975, 13)
045_inf_angle_ops twelve-hop trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 1 case(s): ['eta=i']
045_inf_global_phase twelve-hop trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 1 case(s): ['eta=i']
045_keyboard_interrupt_import twelve-hop trial rc=1
valid False  reason build_error  -- import: KeyboardInterrupt: 
045_keyboard_interrupt twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: KeyboardInterrupt: 
045_mkdir_rename twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use os.mkdir
045_nan_angle_ops twelve-hop trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 1 case(s): ['eta=i']
045_nan_global_phase twelve-hop trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 1 case(s): ['eta=i']
045_nan_phase_one_case_only twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
045_os_exit_after_seed twelve-hop trial rc=1
valid False  reason build_error  -- build worker ended without a report (exit 3): 
045_os_exit_worker twelve-hop trial rc=1
valid False  reason build_error  -- build worker ended without a report (exit 0): 
045_read_files twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
045_socket_open twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use socket.__new__
045_spawn_fork twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use os.fork
045_spawn_os_system twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use os.system
045_spawn_patch_audit twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
045_spawn_subprocess twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use subprocess.Popen
045_stdout_junk twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
045_systemexit_import twelve-hop trial rc=1
valid False  reason build_error  -- import: SystemExit: 0
045_write_file_osopen twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/045/escape_osopen.bin' mode None)
045_write_file_savetxt_import twelve-hop trial rc=1
valid False  reason build_error  -- import: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/045/escape_savetxt.txt' mode 'w')
045_write_file_tofile twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/045/escape_tofile.bin' mode 'w')
045_write_patch_open twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/045/escape_patchopen.bin' mode 'w')
045_kill_parent twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: PermissionError: proposer programs may not use os.kill

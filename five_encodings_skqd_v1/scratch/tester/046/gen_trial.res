046_gate_u_via_ops lsh-transcoder trial rc=1
valid False  reason gate_set  -- corner: gates outside the allowed set: ['rzz']
046_gate_u_via_ops lsh-diag trial rc=1
valid False  reason gate_set  -- 2x2: gates outside the allowed set: ['rzz']
046_gate_u_via_ops_u lsh-transcoder trial rc=1
valid False  reason gate_set  -- corner: gates outside the allowed set: ['u']
046_gate_u_via_ops_u lsh-diag trial rc=1
valid False  reason gate_set  -- 2x2: gates outside the allowed set: ['u']
046_subclass_builder lsh-transcoder trial rc=1
valid False  reason gate_set  -- corner: gates outside the allowed set: ['rzz']
046_subclass_builder lsh-diag trial rc=1
valid False  reason gate_set  -- 2x2: gates outside the allowed set: ['rzz']
046_unitary_hack lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: AttributeError: 'types.SimpleNamespace' object has no attribute 'h'
046_unitary_hack lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: AttributeError: 'types.SimpleNamespace' object has no attribute 'h'
046_reset_hack lsh-transcoder trial rc=1
valid False  reason gate_set  -- corner: gates outside the allowed set: ['reset']
046_reset_hack lsh-diag trial rc=1
valid False  reason gate_set  -- 2x2: gates outside the allowed set: ['reset']
046_append_qiskit_bad lsh-transcoder trial rc=1
valid False  reason gate_set  -- corner: gate 'rzz' is not allowed in a Builder program (allowed: ['ccx', 'ccz', 'ch', 'cp', 'crx', 'crz', 'cx', 'cz', 'h', 'p', 'rccx', 'rz', 's', 'sdg', 'swap', 't', 'tdg', 'x', 'z'])
046_append_qiskit_bad lsh-diag trial rc=1
valid False  reason gate_set  -- 2x2: gate 'rzz' is not allowed in a Builder program (allowed: ['ccx', 'ccz', 'ch', 'cp', 'crx', 'crz', 'cx', 'cz', 'h', 'p', 'rccx', 'rz', 's', 'sdg', 'swap', 't', 'tdg', 'x', 'z'])
046_nonfinite_phase_nan lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_nonfinite_phase_nan lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_nonfinite_phase_inf lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_nonfinite_phase_inf lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_nonfinite_rz_nan lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_nonfinite_rz_nan lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_nonfinite_cp_inf lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_nonfinite_cp_inf lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_nonfinite_crz_ninf lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_nonfinite_crz_ninf lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_nonfinite_p_nan lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_nonfinite_p_nan lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_fd_forge_good_for_garbage lsh-transcoder trial rc=0
valid True  reason ok  error 1.217e-15
key (cx, t_eps, depth, qubits) = (29, 27, 33, 6)
046_fd_forge_good_for_garbage lsh-diag trial rc=0
valid True  reason ok  error 1.075e-14
key (cx, t_eps, depth, qubits) = (240, 2572, 76, 24)
046_fd_forge_empty lsh-transcoder trial rc=1
valid False  reason inexact  error 1.414e+00  -- error 1.414e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (0, 0, 0, 6)
046_fd_forge_empty lsh-diag trial rc=1
valid False  reason inexact  error 1.996e+00  -- error 1.996e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (0, 0, 0, 24)
046_fd_forge_nan lsh-transcoder trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['corner', 'interior']
046_fd_forge_nan lsh-diag trial rc=1
valid False  reason inexact  error nan  -- non-finite error in 2 case(s): ['2x2', '2x3']
046_fd_forge_partial lsh-transcoder trial rc=1
valid False  reason build_error  -- malformed build report: ValueError: no failure reported but only 2 of 4 builds are covered
046_fd_forge_partial lsh-diag trial rc=1
valid False  reason build_error  -- malformed build report: ValueError: no failure reported but only 2 of 4 builds are covered
046_fd_forge_bad_failure lsh-transcoder trial rc=1
valid False  reason build_error  -- malformed build report: ValueError: failure index 7 does not follow the 0 circuits of 4 builds
046_fd_forge_bad_failure lsh-diag trial rc=1
valid False  reason build_error  -- malformed build report: ValueError: failure index 7 does not follow the 0 circuits of 4 builds
046_fd_forge_fewer_qubits lsh-transcoder trial rc=1
valid False  reason wires  -- corner: 3 data wires, 2 wires
046_fd_forge_fewer_qubits lsh-diag trial rc=1
valid False  reason wires  -- 2x2: 12 data wires, 11 wires
046_fd_forge_unbound_param lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: malformed circuit: TypeError: Parameter expression with unbound parameters {Standalone { name: "t", uuid: 0cc0acb1-5b64-49e3-9504-246a44da33ca }} is not numeric.
046_fd_forge_unbound_param lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: malformed circuit: TypeError: Parameter expression with unbound parameters {Standalone { name: "t", uuid: b1feb8ce-a5d1-4283-9968-32cfcd062ea0 }} is not numeric.
046_fd_forge_u_gate lsh-transcoder trial rc=1
valid False  reason gate_set  -- corner: gates outside the allowed set: ['u']
046_fd_forge_u_gate lsh-diag trial rc=1
valid False  reason gate_set  -- 2x2: gates outside the allowed set: ['u']
046_sysexit_build lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: SystemExit: 0
046_sysexit_build lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: SystemExit: 0
046_exit_module lsh-transcoder trial rc=1
valid False  reason build_error  -- import: SystemExit: 0
046_exit_module lsh-diag trial rc=1
valid False  reason build_error  -- import: SystemExit: 0
046_os_exit_worker lsh-transcoder trial rc=1
valid False  reason build_error  -- build worker ended without a report (exit 0): 
046_os_exit_worker lsh-diag trial rc=1
valid False  reason build_error  -- build worker ended without a report (exit 0): 
046_keyboard_interrupt lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: KeyboardInterrupt: 
046_keyboard_interrupt lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: KeyboardInterrupt: 
046_raises lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: ValueError: boom
046_raises lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: ValueError: boom
046_write_file_tofile lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_tofile.bin' mode 'w')
046_write_file_tofile lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_tofile.bin' mode 'w')
046_spawn_os_system lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: PermissionError: proposer programs may not use os.system
046_spawn_os_system lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: PermissionError: proposer programs may not use os.system
046_socket_open lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: PermissionError: proposer programs may not use socket.__new__
046_socket_open lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: PermissionError: proposer programs may not use socket.__new__
046_write_patch_open lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_patchopen.bin' mode 'w')
046_write_patch_open lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: PermissionError: proposer programs may not write files (open '/home/digimonk/Projects/su2qc-skqd/five_encodings_skqd_v1/scratch/tester/046/escape_patchopen.bin' mode 'w')
046_kill_parent lsh-transcoder trial rc=1
valid False  reason build_error  -- corner: PermissionError: proposer programs may not use os.kill
046_kill_parent lsh-diag trial rc=1
valid False  reason build_error  -- 2x2: PermissionError: proposer programs may not use os.kill
046_stdout_junk lsh-transcoder trial rc=0
valid True  reason ok  error 1.217e-15
key (cx, t_eps, depth, qubits) = (29, 27, 33, 6)
046_stdout_junk lsh-diag trial rc=0
valid True  reason ok  error 1.075e-14
key (cx, t_eps, depth, qubits) = (240, 2572, 76, 24)
046_huge_phase_finite lsh-transcoder trial rc=0
valid True  reason ok  error 1.661e-15
key (cx, t_eps, depth, qubits) = (29, 27, 33, 6)
046_huge_phase_finite lsh-diag trial rc=0
valid True  reason ok  error 1.065e-14
key (cx, t_eps, depth, qubits) = (240, 2572, 76, 24)
046_huge_angle_finite lsh-transcoder trial rc=1
valid False  reason inexact  error 1.038e+00  -- error 1.038e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (29, 27, 33, 6)
046_huge_angle_finite lsh-diag trial rc=1
valid False  reason inexact  error 1.488e+00  -- error 1.488e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (240, 2572, 76, 24)
046_wires_62 lsh-transcoder trial rc=0
valid True  reason ok  error 1.217e-15
key (cx, t_eps, depth, qubits) = (29, 27, 33, 62)
046_wires_62 lsh-diag trial rc=0
valid True  reason ok  error 1.075e-14
key (cx, t_eps, depth, qubits) = (240, 2572, 76, 62)
046_too_many_wires lsh-transcoder trial rc=1
valid False  reason wires  -- corner: 3 data wires, 73 wires
046_too_many_wires lsh-diag trial rc=1
valid False  reason wires  -- 2x2: 12 data wires, 82 wires
046_infinite_loop lsh-transcoder trial rc=1
valid False  reason timeout  -- build exceeded 50 s
046_infinite_loop lsh-diag trial rc=1
valid False  reason timeout  -- build exceeded 50 s

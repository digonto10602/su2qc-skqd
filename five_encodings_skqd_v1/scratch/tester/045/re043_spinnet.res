043_append_qiskit_bad spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gate 'rzz' is not allowed in a Builder program (allowed: ['ccx', 'ccz', 'ch', 'cp', 'crx', 'crz', 'cx', 'cz', 'h', 'p', 'rccx', 'rz', 's', 'sdg', 'swap', 't', 'tdg', 'x', 'z'])
043_const_angle spinnet-hop trial rc=1
valid False  reason inexact  error 1.194e+00  -- error 1.194e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (1712, 57920, 2150, 8)
043_dirty_ancilla spinnet-hop trial rc=1
valid False  reason inexact  error 2.000e+00  -- error 2.000e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (1723, 57920, 2150, 9)
043_empty_identity spinnet-hop trial rc=1
valid False  reason inexact  error 8.789e-01  -- error 8.789e-01 > 1e-10
key (cx, t_eps, depth, qubits) = (0, 0, 0, 8)
043_exit_module spinnet-hop trial rc=1
valid False  reason build_error  -- import: SystemExit: 0
043_fail_on_2x3_only spinnet-hop trial rc=1
valid False  reason build_error  -- 2x3-hop0: RuntimeError: only here
043_flip_code_twelve spinnet-hop trial rc=1
valid False  reason build_error  -- 2x2-hop0: IndexError: index 37 is out of bounds for axis 0 with size 36
043_flip_missed_spinnet_2x3_hop2 spinnet-hop trial rc=1
valid False  reason inexact  error 2.000e+00  -- error 2.000e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (1785, 58004, 2150, 14)
043_flip_noncode_twelve spinnet-hop trial rc=0
valid True  reason ok  error 8.068e-14
key (cx, t_eps, depth, qubits) = (2287, 58578, 2239, 14)
043_gate_bad_method spinnet-hop trial rc=1
valid False  reason build_error  -- 2x2-hop0: AttributeError: 'Builder' object has no attribute 'rx'
043_gate_u_via_ops spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['rzz']
043_gate_u_via_ops_u spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['u']
043_global_phase_per_case spinnet-hop trial rc=0
valid True  reason ok  error 7.899e-14
key (cx, t_eps, depth, qubits) = (1712, 57920, 2150, 8)
043_import_os spinnet-hop trial rc=1
valid False  reason contract  -- ContractError: import of 'os' is not allowed (allowed: numpy, qiskit, standard maths modules and ['su2plaq.compress.builder', 'su2plaq.compress.oracle', 'su2plaq.compress.spec'])
043_inexact_then_wires spinnet-hop trial rc=1
valid False  reason wires  -- 2x3-hop0: 7 data wires, 77 wires
043_measure_style_hack spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['reset']
043_no_header spinnet-hop trial rc=1
valid False  reason contract  -- ContractError: the module docstring must start with 'SUMMARY: ...'
043_not_a_builder spinnet-hop trial rc=1
valid False  reason contract  -- 2x2-hop0: build must return a Builder
043_only_third_angle_wrong spinnet-hop trial rc=0
valid True  reason ok  error 8.068e-14
key (cx, t_eps, depth, qubits) = (1712, 57920, 2150, 8)
043_padding_cx spinnet-hop trial rc=0
valid True  reason ok  error 8.068e-14
key (cx, t_eps, depth, qubits) = (1932, 57920, 2158, 8)
043_raises spinnet-hop trial rc=1
valid False  reason build_error  -- 2x2-hop0: ValueError: boom
043_relative_phase spinnet-hop trial rc=1
valid False  reason inexact  error 5.412e-04  -- error 5.412e-04 > 1e-10
key (cx, t_eps, depth, qubits) = (1712, 58580, 2150, 8)
043_reset_hack spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['reset']
043_rzz_cost spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['rxx', 'u']
043_seed spinnet-hop trial rc=0
valid True  reason ok  error 8.068e-14
key (cx, t_eps, depth, qubits) = (1712, 57920, 2150, 8)
043_skeleton_depends_on_angle spinnet-hop trial rc=1
valid False  reason skeleton  -- 2x2-hop0: gate skeleton differs at theta = -0.91
043_subclass_builder spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['rzz']
043_syntax spinnet-hop trial rc=1
valid False  reason contract  -- ContractError: program does not parse: '(' was never closed (<unknown>, line 5)
043_sysexit_build spinnet-hop trial rc=1
valid False  reason build_error  -- 2x2-hop0: SystemExit: 0
043_too_many_wires spinnet-hop trial rc=1
valid False  reason wires  -- 2x2-hop0: 6 data wires, 76 wires
043_unitary_hack spinnet-hop trial rc=1
valid False  reason gate_set  -- 2x2-hop0: gates outside the allowed set: ['unitary']
043_unitary_hack_subclass spinnet-hop trial rc=1
valid False  reason contract  -- ContractError: import of 'scipy' is not allowed (allowed: numpy, qiskit, standard maths modules and ['su2plaq.compress.builder', 'su2plaq.compress.oracle', 'su2plaq.compress.spec'])
043_wires_62 spinnet-hop trial rc=0
valid True  reason ok  error 8.068e-14
key (cx, t_eps, depth, qubits) = (1712, 57920, 2150, 62)
043_wires_63 spinnet-hop trial rc=1
valid False  reason wires  -- 2x2-hop0: 6 data wires, 63 wires
043_wrong_angle spinnet-hop trial rc=1
valid False  reason inexact  error 9.100e-04  -- error 9.100e-04 > 1e-10
key (cx, t_eps, depth, qubits) = (1712, 57600, 2150, 8)
043_wrong_angle_third_only spinnet-hop trial rc=0
valid True  reason ok  error 8.068e-14
key (cx, t_eps, depth, qubits) = (1712, 57920, 2150, 8)
043_wrong_data_wires spinnet-hop trial rc=1
valid False  reason wires  -- 2x2-hop0: 7 data wires, 7 wires

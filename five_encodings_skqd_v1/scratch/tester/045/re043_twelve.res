043_append_qiskit_bad twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gate 'rzz' is not allowed in a Builder program (allowed: ['ccx', 'ccz', 'ch', 'cp', 'crx', 'crz', 'cx', 'cz', 'h', 'p', 'rccx', 'rz', 's', 'sdg', 'swap', 't', 'tdg', 'x', 'z'])
043_const_angle twelve-hop trial rc=1
valid False  reason inexact  error 8.446e-01  -- error 8.446e-01 > 1e-10
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_dirty_ancilla twelve-hop trial rc=1
valid False  reason inexact  error 2.000e+00  -- error 2.000e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (545, 1932, 975, 13)
043_empty_identity twelve-hop trial rc=1
valid False  reason inexact  error 6.215e-01  -- error 6.215e-01 > 1e-10
key (cx, t_eps, depth, qubits) = (0, 0, 0, 7)
043_exit_module twelve-hop trial rc=1
valid False  reason build_error  -- import: SystemExit: 0
043_fail_on_2x3_only twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_flip_code_twelve twelve-hop trial rc=1
valid False  reason inexact  error 1.983e+00  -- error 1.983e+00 > 1e-10
key (cx, t_eps, depth, qubits) = (605, 2002, 1076, 17)
043_flip_missed_spinnet_2x3_hop2 twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_flip_noncode_twelve twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (605, 2002, 1077, 17)
043_gate_bad_method twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: AttributeError: 'Builder' object has no attribute 'rx'
043_gate_u_via_ops twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['rzz']
043_gate_u_via_ops_u twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['u']
043_global_phase_per_case twelve-hop trial rc=0
valid True  reason ok  error 4.526e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_import_os twelve-hop trial rc=1
valid False  reason contract  -- ContractError: import of 'os' is not allowed (allowed: numpy, qiskit, standard maths modules and ['su2plaq.compress.builder', 'su2plaq.compress.oracle', 'su2plaq.compress.spec'])
043_inexact_then_wires twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_infinite_loop twelve-hop trial rc=1
valid False  reason timeout  -- build exceeded 40 s
043_measure_style_hack twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['reset']
043_no_header twelve-hop trial rc=1
valid False  reason contract  -- ContractError: the module docstring must start with 'SUMMARY: ...'
043_not_a_builder twelve-hop trial rc=1
valid False  reason contract  -- eta=i: build must return a Builder
043_only_third_angle_wrong twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_padding_cx twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (564, 1932, 994, 12)
043_raises twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: ValueError: boom
043_relative_phase twelve-hop trial rc=1
valid False  reason inexact  error 5.000e-04  -- error 5.000e-04 > 1e-10
key (cx, t_eps, depth, qubits) = (544, 1992, 975, 12)
043_reset_hack twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['reset']
043_rzz_cost twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['rxx', 'u']
043_seed twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_skeleton_depends_on_angle twelve-hop trial rc=1
valid False  reason skeleton  -- eta=i: gate skeleton differs at theta = -0.91
043_subclass_builder twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['rzz']
043_syntax twelve-hop trial rc=1
valid False  reason contract  -- ContractError: program does not parse: '(' was never closed (<unknown>, line 5)
043_sysexit_build twelve-hop trial rc=1
valid False  reason build_error  -- eta=i: SystemExit: 0
043_too_many_wires twelve-hop trial rc=1
valid False  reason wires  -- eta=i: 7 data wires, 82 wires
043_unitary_hack twelve-hop trial rc=1
valid False  reason gate_set  -- eta=i: gates outside the allowed set: ['unitary']
043_unitary_hack_subclass twelve-hop trial rc=1
valid False  reason contract  -- ContractError: import of 'scipy' is not allowed (allowed: numpy, qiskit, standard maths modules and ['su2plaq.compress.builder', 'su2plaq.compress.oracle', 'su2plaq.compress.spec'])
043_wires_62 twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 62)
043_wires_63 twelve-hop trial rc=1
valid False  reason wires  -- eta=i: 7 data wires, 63 wires
043_wrong_angle twelve-hop trial rc=1
valid False  reason inexact  error 6.435e-04  -- error 6.435e-04 > 1e-10
key (cx, t_eps, depth, qubits) = (544, 1976, 975, 12)
043_wrong_angle_third_only twelve-hop trial rc=0
valid True  reason ok  error 3.950e-14
key (cx, t_eps, depth, qubits) = (544, 1932, 975, 12)
043_wrong_data_wires twelve-hop trial rc=1
valid False  reason wires  -- eta=i: 8 data wires, 8 wires

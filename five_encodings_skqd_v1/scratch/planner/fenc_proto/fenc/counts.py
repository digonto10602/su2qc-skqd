def logical(circuit):
    from su2plaq.metrics.logical import logical_metrics
    m = logical_metrics(circuit)
    return dict(cx=m["cx"], n_rot=m["n_rot"], t_fixed=m["t_fixed"], depth=m["depth"], qubits=circuit.num_qubits)

def cz_all_to_all(circuit, seed):
    from qiskit import transpile
    tq = transpile(circuit, basis_gates=["rz", "sx", "x", "cz"], optimization_level=3, seed_transpiler=seed)
    return dict(cz=int(tq.count_ops().get("cz", 0)), depth=int(tq.depth()), depth_2q=int(tq.depth(lambda inst: inst.operation.num_qubits == 2)))

from quantum_qsdc import QuantumPingPong
import json

sim = QuantumPingPong(use_qiskit=True)
sim.control_ratio = 0.1  # Lower control ratio for more message photons
res = sim.run_protocol('Hello Quantum!', eve_present=True, no_noise=False)
print(json.dumps({'sent': res['transmission']['sent_bits'], 'received': res['transmission']['received_bits'], 'errors': res['transmission']['errors'], 'qcounts': res['transmission']['qiskit_counts'], 'qkeys': res['transmission']['qiskit_meas_keys']}, indent=2))

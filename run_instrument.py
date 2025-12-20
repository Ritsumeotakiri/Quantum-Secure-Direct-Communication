from quantum_qsdc import QuantumPingPong
import json

sim = QuantumPingPong(use_qiskit=True)
sim.control_ratio = 0.1  # Lower control ratio for more message photons

# Example 1: Eve attacks 50% of transmissions
print("=== Eve attacks 50% of transmissions ===")
res = sim.run_protocol('Hello Quantum!', eve_present=True, eve_attack_probability=0.5, no_noise=False)
attacked_count = sum(res['transmission']['attacked'])
total_count = len(res['transmission']['attacked'])
print(f"Eve attacked {attacked_count}/{total_count} transmissions ({attacked_count/total_count*100:.1f}%)")
print(f"QBER: {res['security']['qber']:.3f}")

# Example 2: Eve attacks all transmissions (traditional behavior)
print("\n=== Eve attacks all transmissions ===")
res = sim.run_protocol('Hello Quantum!', eve_present=True, eve_attack_probability=1.0, no_noise=False)
attacked_count = sum(res['transmission']['attacked'])
total_count = len(res['transmission']['attacked'])
print(f"Eve attacked {attacked_count}/{total_count} transmissions ({attacked_count/total_count*100:.1f}%)")
print(f"QBER: {res['security']['qber']:.3f}")

print("\nDetailed results:")
print(json.dumps({'sent': res['transmission']['sent_bits'], 'received': res['transmission']['received_bits'], 'errors': res['transmission']['errors'], 'attacked': res['transmission']['attacked']}, indent=2))

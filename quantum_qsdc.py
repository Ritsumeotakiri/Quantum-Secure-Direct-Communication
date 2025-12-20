import numpy as np
import random
import json
from typing import Dict, List, Tuple, Optional
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import io
import base64
from datetime import datetime

try:
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    from qiskit.quantum_info import Statevector, Operator, partial_trace, entropy
    from qiskit.visualization import plot_bloch_multivector, plot_histogram
    from qiskit_aer import AerSimulator
    from qiskit_aer.primitives import SamplerV2 as Sampler
    QISKIT_AVAILABLE = True
except ImportError as e:
    QISKIT_AVAILABLE = False
    print(f"Qiskit not available: {e}. Using numpy-only simulation.")

class QuantumPingPong:
    """Quantum implementation of Ping-Pong QSDC protocol using Qiskit"""
    
    def __init__(self, use_qiskit=True):
        self.use_qiskit = use_qiskit and QISKIT_AVAILABLE
        self.backend = AerSimulator() if self.use_qiskit else None
        self.sampler = Sampler() if self.use_qiskit else None
        
        # Protocol parameters
        self.control_ratio = 0.3  # 30% control photons
        self.channel_noise = 0.1  # 5% natural noise
        self.eve_detection_threshold = 0.15  # 15% error threshold
        
        # Bell states
        self.bell_states = {
            'Φ⁺': np.array([1/np.sqrt(2), 0, 0, 1/np.sqrt(2)]),
            'Φ⁻': np.array([1/np.sqrt(2), 0, 0, -1/np.sqrt(2)]),
            'Ψ⁺': np.array([0, 1/np.sqrt(2), 1/np.sqrt(2), 0]),
            'Ψ⁻': np.array([0, 1/np.sqrt(2), -1/np.sqrt(2), 0])
        }
        
        # Single qubit gates (always needed for noise simulation)
        self.I = np.array([[1, 0], [0, 1]], dtype=complex)
        self.X = np.array([[0, 1], [1, 0]], dtype=complex)
        self.Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
        self.Z = np.array([[1, 0], [0, -1]], dtype=complex)
        self.H = np.array([[1/np.sqrt(2), 1/np.sqrt(2)], 
                          [1/np.sqrt(2), -1/np.sqrt(2)]], dtype=complex)
        
        if not self.use_qiskit:
            print("Using numpy-based quantum simulation")
            self.setup_numpy_operators()
    
    def setup_numpy_operators(self):
        """Setup numpy-based quantum operators"""
        # Two-qubit gates
        self.CNOT = np.array([
            [1, 0, 0, 0],
            [0, 1, 0, 0],
            [0, 0, 0, 1],
            [0, 0, 1, 0]
        ], dtype=complex)
    
    def create_bell_pair_qiskit(self):
        """Create entangled Bell pair using Qiskit"""
        qr = QuantumRegister(2, 'q')
        cr = ClassicalRegister(2, 'c')
        qc = QuantumCircuit(qr, cr)
        
        # Create Bell pair |Φ⁺⟩ = (|00⟩ + |11⟩)/√2
        qc.h(qr[0])
        qc.cx(qr[0], qr[1])
        
        state = Statevector.from_instruction(qc).data
        
        return qc, state
    
    def create_bell_pair_numpy(self):
        """Create entangled Bell pair using numpy"""
        # Start with |00⟩
        state = np.array([1, 0, 0, 0], dtype=complex)
        
        # Apply Hadamard to first qubit: (|0⟩+|1⟩)/√2 ⊗ |0⟩
        H_kron_I = np.kron(self.H, self.I)
        state = H_kron_I @ state
        
        # Apply CNOT to create entanglement
        state = self.CNOT @ state
        
        return state
    
    def encode_bit_qiskit(self, circuit, qubit_idx, bit_value):
        """Encode a classical bit using quantum operations"""
        if bit_value == 1:
            circuit.x(qubit_idx)  # Apply X gate for bit 1 (toggle between Φ and Ψ)
        # For bit 0, do nothing (apply identity)
        
        state = Statevector.from_instruction(circuit).data
        
        return circuit, state
    
    def encode_bit_numpy(self, state, qubit_idx, bit_value):
        """Encode classical bit using numpy"""
        if bit_value == 1:
            if qubit_idx == 0:
                op = np.kron(self.X, self.I)
            else:
                op = np.kron(self.I, self.X)
            state = op @ state
        return state
    
    def simulate_channel_noise(self, state, noise_level=0.05):
        """Simulate quantum channel noise"""
        if random.random() < noise_level:
            # Apply random Pauli error
            error = random.choice(['X', 'Y', 'Z'])
            if error == 'X':
                op = self.X
            elif error == 'Y':
                op = self.Y
            else:
                op = self.Z
            
            # Apply to random qubit (in 2-qubit system)
            if random.random() < 0.5:
                error_op = np.kron(op, self.I)
            else:
                error_op = np.kron(self.I, op)
            
            state = error_op @ state
        
        return state
    
    def eve_intercept_attack(self, state, attack_type='intercept_resend'):
        """Simulate Eve's attack on quantum channel"""
        
        if attack_type == 'intercept_resend':
            # Eve measures in computational basis and resends
            # This causes disturbance due to wavefunction collapse
            prob_measure_0 = abs(state[0])**2 + abs(state[1])**2
            
            if random.random() < prob_measure_0:
                # Collapse to |00⟩ or |01⟩
                if random.random() < 0.5:
                    state = np.array([1, 0, 0, 0], dtype=complex)
                else:
                    state = np.array([0, 1, 0, 0], dtype=complex)
            else:
                # Collapse to |10⟩ or |11⟩
                if random.random() < 0.5:
                    state = np.array([0, 0, 1, 0], dtype=complex)
                else:
                    state = np.array([0, 0, 0, 1], dtype=complex)
            
            # Eve then tries to recreate Bell state (imperfectly)
            # Apply random operation to hide her presence
            if random.random() < 0.3:
                state = self.simulate_channel_noise(state, 0.5)
                
        elif attack_type == 'coherent':
            # Eve tries to entangle with the qubit (entanglement swapping attack)
            # Add ancilla qubit and apply CNOT
            # Simplified model: causes partial decoherence
            coherence_loss = 0.4
            state = state * (1 - coherence_loss) + self.apply_dephasing(state) * coherence_loss
        
        return state
    
    def apply_dephasing(self, state):
        """Apply dephasing noise"""
        # Apply random Z gates
        if random.random() < 0.5:
            state = np.kron(self.Z, self.I) @ state
        if random.random() < 0.5:
            state = np.kron(self.I, self.Z) @ state
        return state
    
    def measure_bell_state_qiskit(self, circuit):
        """Measure in Bell basis using Qiskit"""
        qr = circuit.qregs[0]
        
        # Measure in computational basis
        circuit.measure(qr[0], 0)
        circuit.measure(qr[1], 1)
        
        job = self.sampler.run([circuit])
        result = job.result()
        counts = result.quasi_dists[0]
        
        return counts
    
    def measure_bell_state_numpy(self, state):
        """Measure in Bell basis using numpy"""
        # Calculate probabilities for each Bell state
        probabilities = {}
        for name, bell_state in self.bell_states.items():
            fidelity = abs(np.vdot(bell_state, state))**2
            probabilities[name] = fidelity
        
        # Choose measurement outcome based on probabilities
        total = sum(probabilities.values())
        if total > 0:
            normalized = {k: v/total for k, v in probabilities.items()}
            outcome = random.choices(list(normalized.keys()), 
                                   weights=list(normalized.values()))[0]
        else:
            outcome = 'Φ⁺'  # Default
        
        # Extract classical bit from Bell state
        # In Ping-Pong protocol:
        # Φ⁺ or Φ⁻ → bit 0
        # Ψ⁺ or Ψ⁻ → bit 1
        if outcome in ['Φ⁺', 'Φ⁻']:
            extracted_bit = 0
        else:
            extracted_bit = 1
        
        return outcome, extracted_bit, probabilities
    
    def calculate_quantum_metrics(self, states_history):
        """Calculate quantum information metrics"""
        metrics = {
            'entanglement': [],
            'purity': [],
            'fidelity': []
        }
        
        for state in states_history:
            # Calculate reduced density matrix
            if len(state) == 4:  # 2-qubit state
                rho = np.outer(state, state.conj())
                rho_A = partial_trace(rho, [1]).data if self.use_qiskit else self.partial_trace_numpy(rho, 1)
                
                # Calculate purity
                purity = np.trace(rho_A @ rho_A).real
                metrics['purity'].append(purity)
                
                # Calculate entanglement (concurrence)
                if purity <= 0.5:
                    entanglement = np.sqrt(2 * (1 - purity))
                else:
                    entanglement = 0.0
                metrics['entanglement'].append(entanglement)
                
                # Fidelity with ideal Bell state
                ideal_bell = self.bell_states['Φ⁺']
                fidelity = abs(np.vdot(ideal_bell, state))**2
                metrics['fidelity'].append(fidelity)
        
        return metrics
    
    def partial_trace_numpy(self, rho, qubit_to_trace_out):
        """Calculate partial trace using numpy"""
        # For 2-qubit system
        if qubit_to_trace_out == 0:
            # Trace out first qubit
            rho_reduced = np.zeros((2, 2), dtype=complex)
            for i in range(2):
                for j in range(2):
                    rho_reduced[i, j] = rho[2*i, 2*j] + rho[2*i+1, 2*j+1]
        else:
            # Trace out second qubit
            rho_reduced = np.zeros((2, 2), dtype=complex)
            for i in range(2):
                for j in range(2):
                    rho_reduced[i, j] = rho[i, j] + rho[i+2, j+2]
        
        return rho_reduced
    
    def run_protocol(self, message, eve_present=False, attack_type='intercept_resend', no_noise=False, eve_attack_bits=None, eve_attack_probability=1.0):
        """Run full Ping-Pong QSDC protocol
        
        Args:
            message: The message to transmit
            eve_present: Whether Eve is eavesdropping
            attack_type: Type of attack ('intercept_resend', 'coherent')
            no_noise: Disable all noise and Eve
            eve_attack_bits: List of transmission numbers (1-based) that Eve should attack.
                           If None, Eve attacks randomly when eve_present=True.
            eve_attack_probability: Probability (0.0-1.0) that Eve attacks each transmission when eve_present=True.
                                   Default 1.0 means Eve attacks all transmissions.
        """
        
        # Convert message to binary
        cleaned_message = message.replace(' ', '')
        if all(c in '01' for c in cleaned_message):
            # Treat as binary string (spaces allowed)
            binary_message = cleaned_message
        else:
            # Convert text to ASCII binary
            binary_message = ''.join(format(ord(c), '08b') for c in message)
        
        results = {
            'original_message': message,
            'binary_message': binary_message,
            'timestamp': datetime.now().isoformat(),
            'protocol': 'Ping-Pong QSDC',
            'parameters': {
                'control_ratio': self.control_ratio,
                'channel_noise': self.channel_noise,
                'eve_present': eve_present,
                'attack_type': attack_type,
                'eve_attack_bits': eve_attack_bits
            },
            'transmission': {
                'sent_bits': [],
                'received_bits': [],
                'modes': [],  # 'control' or 'message'
                'errors': [],
                'bell_states': [],
                'bell_probs': [],
                'attacked': [],
                'quantum_states': []
            },
            'security': {
                'control_results': [],
                'error_rate': 0,
                'eve_detected': False,
                'qber': 0  # Quantum Bit Error Rate
            },
            'metrics': {
            }
        }
        
        sent_bits_list = []
        received_bits_list = []
        error_list = []
        control_results = []
        quantum_states_history = []
        
        # Iterate transmissions; control photons should NOT consume message bits.
        msg_len = len(binary_message)
        msg_idx = 0
        transmission_idx = 0
        while msg_idx < msg_len:
            # Determine if this transmission is a control check or a message
            if random.random() < self.control_ratio:
                mode = 'control'
                is_control = True
                bit_to_send = None
            else:
                mode = 'message'
                is_control = False
                bit_to_send = int(binary_message[msg_idx])
                msg_idx += 1
            # Debug / override: optionally disable noise and Eve for testing
            noise_level = 0.0 if no_noise else self.channel_noise
            
            # Determine if Eve attacks this transmission
            if no_noise:
                local_eve_present = False
            elif eve_attack_bits is not None:
                # Targeted attack: attack specified transmission indices
                local_eve_present = transmission_idx in eve_attack_bits
            else:
                # Random attack: Eve attacks with specified probability when present
                local_eve_present = eve_present and (random.random() < eve_attack_probability)
            
            results['transmission']['attacked'].append(local_eve_present)
            
            # Step 1: Bob prepares Bell pair
            if self.use_qiskit:
                qc, initial_state = self.create_bell_pair_qiskit()
            else:
                initial_state = self.create_bell_pair_numpy()
            
            current_state = initial_state.copy()
            quantum_states_history.append(current_state.copy())
            
            # Step 2: Photon travels to Alice (channel effects)
            current_state = self.simulate_channel_noise(current_state, noise_level)
            
            # Eve's attack if present (on forward channel)
            if local_eve_present:
                current_state = self.eve_intercept_attack(current_state, attack_type)
            
            # Step 3: Alice's operation
            if mode == 'control':
                # In control mode, Alice measures and resends (no message encoded)
                alice_action = 'measure_control'
                # For simulation, we keep state unchanged (simplified)
            else:
                # In message mode, Alice encodes her bit
                alice_action = f'encode_bit_{bit_to_send}'
                if self.use_qiskit:
                    qc, current_state = self.encode_bit_qiskit(qc, 0, bit_to_send)
                else:
                    current_state = self.encode_bit_numpy(current_state, 0, bit_to_send)
            
            quantum_states_history.append(current_state.copy())
            
            # Step 4: Photon travels back to Bob (channel effects)
            current_state = self.simulate_channel_noise(current_state, noise_level)
            
            # Eve's attack if present (on return channel)
            if local_eve_present:
                current_state = self.eve_intercept_attack(current_state, attack_type)
            
            quantum_states_history.append(current_state.copy())
            
            # Step 5: Bob performs Bell measurement
            bell_probs = None
            if self.use_qiskit:
                measured_state, received_bit, bell_probs = self.measure_bell_state_numpy(current_state)
            else:
                measured_state, received_bit, bell_probs = self.measure_bell_state_numpy(current_state)
            
            # Record results
            if mode == 'message':
                # message photon: record sent and received bits
                sent_bits_list.append(bit_to_send)
                received_bits_list.append(received_bit)
                error = 1 if bit_to_send != received_bit else 0
                error_list.append(error)

                results['transmission']['sent_bits'].append(bit_to_send)
                results['transmission']['received_bits'].append(received_bit)
                results['transmission']['errors'].append(error)
                results['transmission']['bell_states'].append(measured_state)
                # record bell-state probabilities when available
                results['transmission']['bell_probs'].append(bell_probs)

            else:
                # control photon: record security check results only
                control_results.append({
                    'expected': 0,  # In control mode, expected outcome (protocol-specific)
                    'measured': received_bit,
                    'bell_state': measured_state,
                    'error': 1 if received_bit != 0 else 0
                })
                results['security']['control_results'].append({
                    'bell_state': measured_state,
                    'bit': received_bit,
                    'error': 1 if received_bit != 0 else 0
                })
                # record bell probs for control photons as well
                results['transmission']['bell_probs'].append(bell_probs)
            
            results['transmission']['modes'].append(mode)
            results['transmission']['quantum_states'].append({
                'initial': self._serialize_state(initial_state),
                'final': self._serialize_state(current_state)
            })
            
            transmission_idx += 1
        
        # Calculate metrics
        if sent_bits_list:
            error_rate = sum(error_list) / len(sent_bits_list)
            results['security']['error_rate'] = error_rate
            
            # Calculate QBER (Quantum Bit Error Rate)
            if control_results:
                control_errors = sum(c['error'] for c in control_results)
                qber = control_errors / len(control_results)
                results['security']['qber'] = qber
                
                # Check for eavesdropping
                results['security']['eve_detected'] = qber > self.eve_detection_threshold
        
        # Calculate quantum metrics
        quantum_metrics = self.calculate_quantum_metrics(quantum_states_history)
        results['metrics'].update(quantum_metrics)
        
        # Reconstruct message
        reconstructed = self.reconstruct_message(received_bits_list)
        results['reconstructed_message'] = reconstructed
        
        # Calculate success percentage (character-by-character match)
        success_percentage = self.calculate_message_success_percentage(message, reconstructed)
        results['success_percentage'] = success_percentage
        results['success'] = (success_percentage == 100.0)  # Keep binary success for backward compatibility
        
        return results

    def _serialize_state(self, state):
        """Convert a numpy state vector (possibly complex) into a JSON-serializable list.

        Each complex number is represented as a two-element list [real, imag].
        """
        try:
            # If numpy array, flatten and convert
            if hasattr(state, 'tolist'):
                lst = state.tolist()
            else:
                lst = list(state)

            serial = []
            for val in lst:
                # NumPy may return nested lists for multi-dim arrays; handle recursively
                if isinstance(val, (list, tuple)):
                    # Flatten inner lists of complex numbers
                    inner = []
                    for v in val:
                        if isinstance(v, complex) or (hasattr(v, 'imag') and getattr(v, 'imag', 0) != 0):
                            inner.append([float(getattr(v, 'real', float(v))), float(getattr(v, 'imag', 0))])
                        else:
                            inner.append(float(v))
                    serial.append(inner)
                else:
                    if isinstance(val, complex) or (hasattr(val, 'imag') and getattr(val, 'imag', 0) != 0):
                        serial.append([float(getattr(val, 'real', float(val))), float(getattr(val, 'imag', 0))])
                    else:
                        # Convert numpy scalar to Python float/int
                        try:
                            serial.append(float(val))
                        except Exception:
                            serial.append(val)

            return serial
        except Exception:
            # Fallback: convert everything to string
            return [str(x) for x in (state if not hasattr(state, 'tolist') else state.tolist())]
    
    def counts_to_bell(self, quasi_dist):
        """Convert Qiskit quasi_dist to Bell state"""
        # quasi_dist is {bitstring: probability}
        # Find the most probable outcome
        max_prob = 0
        outcome = '00'
        for bitstring, prob in quasi_dist.items():
            if prob > max_prob:
                max_prob = prob
                outcome = bitstring
        
        # Map to Bell state and bit
        if outcome in ['00', '11']:
            received_bit = 0
            bell_state = 'Φ⁺' if outcome == '00' else 'Φ⁻'
        else:  # '01', '10'
            received_bit = 1
            bell_state = 'Ψ⁺' if outcome == '01' else 'Ψ⁻'
        
        return bell_state, received_bit
    
    def reconstruct_message(self, bits):
        """Reconstruct message from received bits"""
        if not bits:
            return ""
        # Try normal and byte-reversed bit order; pick most printable
        def printable_score(s):
            if not s:
                return 0
            good = sum(1 for c in s if 32 <= ord(c) <= 126)
            return good / len(s)

        def bits_to_string(bit_list, reverse_each_byte=False):
            binary_str = ''.join(map(str, bit_list))
            chars = []
            for i in range(0, len(binary_str), 8):
                byte = binary_str[i:i+8]
                if len(byte) != 8:
                    break
                if reverse_each_byte:
                    byte = byte[::-1]
                try:
                    chars.append(chr(int(byte, 2)))
                except Exception:
                    chars.append('?')
            return ''.join(chars)

        normal = bits_to_string(bits, reverse_each_byte=False)
        reversed_per_byte = bits_to_string(bits, reverse_each_byte=True)

        if printable_score(reversed_per_byte) > printable_score(normal):
            return reversed_per_byte
        return normal
    
    def calculate_message_success_percentage(self, original_message, reconstructed_message):
        """Calculate percentage of characters that match between original and reconstructed messages"""
        if not original_message:
            return 100.0 if not reconstructed_message else 0.0
        
        if not reconstructed_message:
            return 0.0
        
        # Handle binary messages differently from text messages
        if all(c in '01 ' for c in original_message):
            # Binary message - compare bit by bit
            orig_bits = original_message.replace(' ', '')
            recon_bits = reconstructed_message.replace(' ', '')
            
            if not orig_bits:
                return 100.0
            
            min_len = min(len(orig_bits), len(recon_bits))
            if min_len == 0:
                return 0.0
            
            matching_bits = sum(1 for i in range(min_len) if orig_bits[i] == recon_bits[i])
            return (matching_bits / len(orig_bits)) * 100.0
        else:
            # Text message - compare character by character
            min_len = min(len(original_message), len(reconstructed_message))
            if min_len == 0:
                return 0.0 if len(original_message) > 0 else 100.0
            
            matching_chars = sum(1 for i in range(min_len) if original_message[i] == reconstructed_message[i])
            return (matching_chars / len(original_message)) * 100.0
    
    def generate_visualizations(self, results):
        """Generate visualization plots for the results"""
        plots = {}
        
        # Plot 1: Bit transmission
        fig1, ax1 = plt.subplots(figsize=(10, 4))
        x = range(len(results['transmission']['sent_bits']))
        ax1.stem(x, results['transmission']['sent_bits'], 
                linefmt='b-', markerfmt='bo', basefmt=" ", label='Sent')
        ax1.stem(x, results['transmission']['received_bits'], 
                linefmt='r--', markerfmt='rx', basefmt=" ", label='Received')
        
        # Mark errors
        errors = results['transmission']['errors']
        error_indices = [i for i, err in enumerate(errors) if err == 1]
        if error_indices:
            ax1.scatter(error_indices, 
                       [results['transmission']['received_bits'][i] for i in error_indices],
                       s=100, facecolors='none', edgecolors='r', linewidths=2, 
                       label='Errors')
        
        ax1.set_xlabel('Qubit Index')
        ax1.set_ylabel('Bit Value')
        ax1.set_title('Bit Transmission with Errors')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        ax1.set_ylim(-0.1, 1.1)
        
        # Save to base64
        buf1 = io.BytesIO()
        plt.tight_layout()
        plt.savefig(buf1, format='png', dpi=100)
        plt.close(fig1)
        plots['transmission'] = base64.b64encode(buf1.getvalue()).decode('utf-8')
        
        # Plot 2: Bell state distribution
        if results['transmission']['bell_states']:
            fig2, ax2 = plt.subplots(figsize=(8, 5))
            bell_counts = {}
            for state in results['transmission']['bell_states']:
                bell_counts[state] = bell_counts.get(state, 0) + 1
            
            colors = {'Φ⁺': 'blue', 'Φ⁻': 'green', 'Ψ⁺': 'red', 'Ψ⁻': 'orange'}
            bars = ax2.bar(bell_counts.keys(), 
                          bell_counts.values(),
                          color=[colors.get(b, 'gray') for b in bell_counts.keys()])
            
            ax2.set_xlabel('Bell State')
            ax2.set_ylabel('Count')
            ax2.set_title('Bell State Measurement Distribution')
            
            # Add value labels on bars
            for bar in bars:
                height = bar.get_height()
                ax2.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                        f'{int(height)}', ha='center', va='bottom')
            
            buf2 = io.BytesIO()
            plt.tight_layout()
            plt.savefig(buf2, format='png', dpi=100)
            plt.close(fig2)
            plots['bell_states'] = base64.b64encode(buf2.getvalue()).decode('utf-8')
        
        # Plot 3: Quantum metrics over time
        fig3, axes = plt.subplots(3, 1, figsize=(10, 8))
        
        metrics = ['entanglement', 'purity', 'fidelity']
        titles = ['Entanglement', 'State Purity', 'Fidelity with Bell State']
        
        for idx, (metric, title) in enumerate(zip(metrics, titles)):
            if results['metrics'].get(metric):
                data = results['metrics'][metric]
                axes[idx].plot(range(len(data)), data, 'b-', linewidth=2)
                axes[idx].fill_between(range(len(data)), 0, data, alpha=0.3)
                axes[idx].set_ylabel(title)
                axes[idx].grid(True, alpha=0.3)
                axes[idx].set_ylim(0, 1.1)
        
        axes[-1].set_xlabel('Time Step')
        plt.suptitle('Quantum State Evolution During Transmission')
        
        buf3 = io.BytesIO()
        plt.tight_layout()
        plt.savefig(buf3, format='png', dpi=100)
        plt.close(fig3)
        plots['quantum_metrics'] = base64.b64encode(buf3.getvalue()).decode('utf-8')
        
        return plots
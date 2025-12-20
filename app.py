from flask import Flask, render_template, request, jsonify, session
import json
from datetime import datetime
import secrets
import traceback
import sys
import logging
from functools import wraps
import numpy as np
import os

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
# Use environment-provided SECRET_KEY when available (safer for production)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(16))
app.config['SESSION_TYPE'] = 'filesystem'
# Respect FLASK_DEBUG env var (set to '1' or 'true' to enable)
app.config['DEBUG'] = os.environ.get('FLASK_DEBUG', 'false').lower() in ('1', 'true', 'yes')

# Try to import quantum simulator with error handling
try:
    from quantum_qsdc import QuantumPingPong
    quantum_simulator = None

    # Allow toggling Qiskit usage via environment variable USE_QISKIT
    use_qiskit_env = os.environ.get('USE_QISKIT', '1').lower() in ('1', 'true', 'yes')
    try:
        quantum_simulator = QuantumPingPong(use_qiskit=use_qiskit_env)
        logger.info(f"✓ Quantum simulator initialized successfully (use_qiskit={use_qiskit_env})")
    except ImportError as e:
        logger.warning(f"⚠ Qiskit not available, using numpy fallback: {e}")
        quantum_simulator = QuantumPingPong(use_qiskit=False)
    except Exception as e:
        logger.error(f"✗ Failed to initialize quantum simulator: {e}")
        quantum_simulator = None

except ImportError as e:
    logger.error(f"✗ Failed to import quantum_qsdc module: {e}")
    quantum_simulator = None
except Exception as e:
    logger.error(f"✗ Unexpected error importing quantum simulator: {e}")
    traceback.print_exc()
    quantum_simulator = None

def handle_errors(f):
    """Decorator for error handling"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            return f(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {f.__name__}: {str(e)}")
            logger.error(traceback.format_exc())
            return jsonify({
                'success': False,
                'error': f"Internal server error: {str(e)}",
                'traceback': traceback.format_exc().split('\n') if app.config['DEBUG'] else None
            }), 500
    return decorated_function

def validate_simulator():
    """Check if simulator is available"""
    if quantum_simulator is None:
        raise RuntimeError("Quantum simulator is not available. Please check the installation.")

@app.route('/')
def index():
    """Render main page"""
    try:
        logger.info("Rendering index page")
        return render_template('index.html')
    except Exception as e:
        logger.error(f"Error rendering index: {e}")
        return f"""
        <html>
            <body>
                <h1>Error Loading Page</h1>
                <p>Error: {str(e)}</p>
                <p>Please check the template files and server logs.</p>
            </body>
        </html>
        """, 500

@app.route('/simulate', methods=['POST'])
@handle_errors
def simulate():
    """Run QSDC simulation"""
    logger.info("Simulation endpoint called")
    
    # Check if simulator is available
    validate_simulator()
    
    # Parse request data
    if not request.is_json:
        return jsonify({
            'success': False,
            'error': 'Request must be JSON'
        }), 400
    
    data = request.get_json()
    logger.debug(f"Received data: {json.dumps(data, indent=2)}")
    
    # Validate required parameters
    if not data:
        return jsonify({
            'success': False,
            'error': 'No data provided'
        }), 400
    
    # Get parameters with validation
    try:
        message = str(data.get('message', 'Hello QSDC')).strip()
        if not message:
            message = 'Hello QSDC'
            logger.warning("Empty message, using default")
        
        eve_present = bool(data.get('eve_present', False))
        attack_type = str(data.get('attack_type', 'intercept_resend'))
        
        # Parse eve_attack_bits (list of transmission numbers, 1-based)
        eve_attack_bits = data.get('eve_attack_bits')
        if eve_attack_bits is not None:
            try:
                if isinstance(eve_attack_bits, str):
                    # Parse comma or space separated string like "0,2,5" or "0 2 5"
                    import re
                    parts = re.split(r'[,\s]+', eve_attack_bits.strip())
                    eve_attack_bits = [int(x) - 1 for x in parts if x]  # Convert to 0-based
                elif isinstance(eve_attack_bits, list):
                    eve_attack_bits = [int(x) - 1 for x in eve_attack_bits]  # Convert to 0-based
                else:
                    eve_attack_bits = None
                    logger.warning("Invalid eve_attack_bits format, ignoring")
            except (ValueError, TypeError):
                eve_attack_bits = None
                logger.warning("Invalid eve_attack_bits values, ignoring")
        else:
            eve_attack_bits = None
        
        # Parse eve_attack_probability
        try:
            eve_attack_probability = float(data.get('eve_attack_probability', 1.0))
            if not 0.0 <= eve_attack_probability <= 1.0:
                eve_attack_probability = 1.0
                logger.warning(f"Eve attack probability out of bounds, using default: {eve_attack_probability}")
        except (ValueError, TypeError):
            eve_attack_probability = 1.0
            logger.warning("Invalid eve attack probability, using default")
        
        # Validate attack type
        valid_attack_types = ['intercept_resend', 'coherent', 'none']
        if attack_type not in valid_attack_types:
            attack_type = 'intercept_resend'
            logger.warning(f"Invalid attack type, using default: {attack_type}")
        
        # Parse numeric parameters with validation
        try:
            control_ratio = float(data.get('control_ratio', 0.3))
            if not 0.1 <= control_ratio <= 0.5:
                control_ratio = 0.3
                logger.warning(f"Control ratio out of bounds, using default: {control_ratio}")
        except (ValueError, TypeError):
            control_ratio = 0.3
            logger.warning("Invalid control ratio, using default")
        
        try:
            noise_level = float(data.get('noise_level', 0.05))
            if not 0 <= noise_level <= 1.0:
                noise_level = 0.05
                logger.warning(f"Noise level out of bounds, using default: {noise_level}")
        except (ValueError, TypeError):
            noise_level = 0.05
            logger.warning("Invalid noise level, using default")
        
        logger.info(f"Parameters: message='{message}', eve_present={eve_present}, "
                   f"attack_type={attack_type}, control_ratio={control_ratio}, "
                   f"noise_level={noise_level}, eve_attack_probability={eve_attack_probability}")
        
    except Exception as e:
        logger.error(f"Parameter validation error: {e}")
        return jsonify({
            'success': False,
            'error': f'Invalid parameters: {str(e)}'
        }), 400
    
    # Update simulator parameters
    quantum_simulator.control_ratio = control_ratio
    quantum_simulator.channel_noise = noise_level
    
    # Run quantum simulation
    logger.info("Running quantum simulation...")
    try:
        results = quantum_simulator.run_protocol(
            message=message,
            eve_present=eve_present,
            attack_type=attack_type,
            eve_attack_bits=eve_attack_bits,
            eve_attack_probability=eve_attack_probability
        )
        
        logger.info(f"Simulation completed. Success: {results.get('success', False)}")
        logger.debug(f"Results keys: {list(results.keys())}")
        
    except Exception as e:
        logger.error(f"Simulation failed: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Simulation failed: {str(e)}'
        }), 500
    
    # Generate visualizations
    logger.info("Generating visualizations...")
    try:
        plots = quantum_simulator.generate_visualizations(results)
        results['visualizations'] = plots
        logger.info(f"Visualizations generated successfully. Plots keys: {list(plots.keys())}")
    except Exception as e:
        logger.warning(f"Visualization generation failed: {e}")
        results['visualizations'] = {}
        # Continue without visualizations
    
    # Store in session for results page
    try:
        # session['last_simulation'] = results  # Commented out to avoid large session data
        logger.info("Results not stored in session to avoid size limits")
    except Exception as e:
        logger.error(f"Failed to store results in session: {e}")
        return jsonify({
            'success': False,
            'error': f'Session storage failed: {str(e)}',
            'results': results  # Still return results even if session fails
        }), 500
    
    return jsonify({
        'success': True,
        'results': results,
        'message': 'Simulation completed successfully'
    })

@app.route('/results')
def results_page():
    """Render results page"""
    try:
        logger.info("Rendering results page")
        
        # Get results from session
        results = session.get('last_simulation', {})
        
        if not results:
            logger.warning("No simulation results found in session")
            return render_template('results.html', results=None)
        
        logger.debug(f"Results found with keys: {list(results.keys())}")
        
        # Ensure results has required structure for template
        if 'transmission' not in results:
            results['transmission'] = {}
        if 'security' not in results:
            results['security'] = {}
        if 'visualizations' not in results:
            results['visualizations'] = {}
        
        return render_template('results.html', results=results)
        
    except Exception as e:
        logger.error(f"Error rendering results page: {e}")
        traceback.print_exc()
        return f"""
        <html>
            <body style="font-family: Arial, sans-serif; padding: 20px;">
                <h1>Error Loading Results</h1>
                <div style="background: #f8d7da; color: #721c24; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <h3>Error Details:</h3>
                    <p>{str(e)}</p>
                    <pre>{traceback.format_exc()}</pre>
                </div>
                <a href="/" style="display: inline-block; padding: 10px 20px; background: #007bff; color: white; text-decoration: none; border-radius: 5px;">
                    ← Back to Simulator
                </a>
            </body>
        </html>
        """, 500

@app.route('/api/quantum_state', methods=['POST'])
@handle_errors
def get_quantum_state():
    """Get quantum state visualization"""
    logger.info("Quantum state visualization requested")
    
    if not request.is_json:
        return jsonify({
            'success': False,
            'error': 'Request must be JSON'
        }), 400
    
    data = request.get_json() or {}
    state_type = data.get('state_type', 'bell')
    
    logger.debug(f"State type requested: {state_type}")
    
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import io
        import base64
        
        fig, axes = plt.subplots(2, 2, figsize=(8, 6))
        
        if state_type == 'bell':
            # Try to use Qiskit if available
            try:
                from qiskit.visualization import plot_bloch_multivector
                from qiskit.quantum_info import Statevector
                import numpy as np

                try:
                    # Create Bell state
                    state = (Statevector.from_label('00') + Statevector.from_label('11')) / np.sqrt(2)

                    # Plot on Bloch spheres
                    plot_bloch_multivector(state, ax=axes[0, 0])
                    axes[0, 0].set_title('Qubit 1')

                    # Reduced density matrix visualization
                    sv = state.data if hasattr(state, 'data') else np.array(state)
                    rho = np.outer(sv, np.conj(sv))
                    im = axes[0, 1].imshow(np.abs(rho), cmap='viridis')
                    plt.colorbar(im, ax=axes[0, 1])
                    axes[0, 1].set_title('Density Matrix')

                    # Probability distribution
                    try:
                        probs = state.probabilities()
                    except Exception:
                        probs = np.abs(sv)**2
                    axes[1, 0].bar(range(len(probs)), probs)
                    axes[1, 0].set_title('Measurement Probabilities')
                    axes[1, 0].set_xlabel('Basis State')
                    axes[1, 0].set_ylabel('Probability')

                    # Entanglement visualization
                    axes[1, 1].text(0.1, 0.5, 'Bell State:\n|Φ⁺⟩ = (|00⟩ + |11⟩)/√2\n\n'
                                  'Maximally Entangled\n'
                                  'Concurrence = 1.0\n'
                                  'Entropy = 1.0',
                                  fontsize=12)
                    axes[1, 1].axis('off')

                except Exception as e:
                    # Catch any runtime errors from qiskit visualization and fallback
                    logger.warning(f"Qiskit visualization failed: {e}")
                    for i in range(2):
                        for j in range(2):
                            axes[i, j].text(0.5, 0.5, 'Visualization failed\nusing Qiskit',
                                           ha='center', va='center', fontsize=12)
                            axes[i, j].axis('off')

            except ImportError:
                # Fallback to simple plot if Qiskit not available
                logger.warning("Qiskit not available for quantum state visualization")
                for i in range(2):
                    for j in range(2):
                        axes[i, j].text(0.5, 0.5, 'Qiskit not available\nfor visualization',
                                       ha='center', va='center', fontsize=12)
                        axes[i, j].axis('off')
                axes[0, 0].set_title('Visualization requires Qiskit')
        
        plt.tight_layout()
        
        # Convert to base64
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
        plt.close(fig)
        buf.seek(0)
        
        image_data = base64.b64encode(buf.read()).decode('utf-8')
        buf.close()
        
        logger.info("Quantum state visualization generated successfully")
        
        return jsonify({
            'success': True,
            'image': image_data,
            'message': 'Quantum state visualization generated'
        })
        
    except Exception as e:
        logger.error(f"Failed to generate quantum state visualization: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f'Failed to generate visualization: {str(e)}'
        }), 500

@app.route('/api/protocol_info')
@handle_errors
def protocol_info():
    """Get protocol information"""
    logger.info("Protocol info requested")
    
    info = {
        'name': 'Ping-Pong Quantum Secure Direct Communication',
        'description': 'A protocol for secure direct transmission of quantum information without prior key exchange.',
        'steps': [
            '1. Bob prepares an entangled Bell pair',
            '2. Bob sends one photon to Alice',
            '3. Alice either:',
            '   - Measures (Control mode): Checks for eavesdropping',
            '   - Encodes bit (Message mode): Applies Z gate for 1, Identity for 0',
            '4. Alice sends photon back to Bob',
            '5. Bob performs Bell measurement to decode information',
            '6. Security verified through control mode checks'
        ],
        'advantages': [
            'Direct transmission of messages',
            'No prior shared key needed',
            'Eavesdropping detection via quantum principles',
            'Information-theoretic security'
        ],
        'parameters': {
            'control_ratio': 'Fraction of photons used for security checks (0.1-0.5)',
            'noise_level': 'Natural quantum channel noise (0-1.0)',
            'eve_attack_probability': 'Probability (0.0-1.0) that Eve attacks each transmission (default: 1.0)',
            'eve_detection_threshold': 'Error rate threshold for eavesdropper detection (default: 0.15)'
        },
        'simulator_status': {
            'available': quantum_simulator is not None,
            'using_qiskit': getattr(quantum_simulator, 'use_qiskit', False) if quantum_simulator else False
        }
    }
    
    return jsonify(info)

@app.route('/api/health')
@handle_errors
def health_check():
    """Health check endpoint"""
    status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'simulator_available': quantum_simulator is not None,
        'python_version': sys.version,
        'endpoints': [
            {'path': '/', 'method': 'GET', 'description': 'Main interface'},
            {'path': '/simulate', 'method': 'POST', 'description': 'Run simulation'},
            {'path': '/results', 'method': 'GET', 'description': 'View results'},
            {'path': '/api/quantum_state', 'method': 'POST', 'description': 'Get quantum state visualization'},
            {'path': '/api/protocol_info', 'method': 'GET', 'description': 'Get protocol information'},
            {'path': '/api/health', 'method': 'GET', 'description': 'Health check'}
        ]
    }
    
    if quantum_simulator:
        status['simulator_details'] = {
            'using_qiskit': getattr(quantum_simulator, 'use_qiskit', False),
            'control_ratio': getattr(quantum_simulator, 'control_ratio', 'unknown'),
            'channel_noise': getattr(quantum_simulator, 'channel_noise', 'unknown')
        }
    
    return jsonify(status)

@app.route('/api/debug/session')
@handle_errors
def debug_session():
    """Debug session data (only in debug mode)"""
    if not app.config['DEBUG']:
        return jsonify({'error': 'Debug endpoint disabled in production'}), 403
    
    session_data = dict(session)
    return jsonify({
        'session_keys': list(session_data.keys()),
        'session_data': session_data,
        'last_simulation_present': 'last_simulation' in session
    })

@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors"""
    logger.warning(f"404 error: {request.path}")
    return jsonify({
        'success': False,
        'error': 'Endpoint not found',
        'path': request.path
    }), 404

@app.errorhandler(405)
def method_not_allowed_error(error):
    """Handle 405 errors"""
    logger.warning(f"405 error: {request.method} {request.path}")
    return jsonify({
        'success': False,
        'error': 'Method not allowed',
        'method': request.method,
        'path': request.path
    }), 405

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"500 error: {str(error)}")
    traceback.print_exc()
    return jsonify({
        'success': False,
        'error': 'Internal server error',
        'message': str(error) if app.config['DEBUG'] else 'An internal error occurred'
    }), 500

@app.before_request
def log_request_info():
    """Log request information"""
    logger.debug(f"Request: {request.method} {request.path}")
    if request.is_json:
        logger.debug(f"Request JSON: {request.get_json(silent=True)}")

@app.after_request
def log_response_info(response):
    """Log response information"""
    logger.debug(f"Response: {response.status}")
    return response

if __name__ == '__main__':
    print("\n" + "="*60)
    print("Quantum Secure Direct Communication Simulator")
    print("="*60)
    print("\nStarting Flask server...")
    
    if quantum_simulator:
        print(f"✓ Quantum simulator initialized")
        print(f"  Using Qiskit: {quantum_simulator.use_qiskit}")
    else:
        print("✗ Quantum simulator NOT available")
        print("  Please check quantum_qsdc.py and dependencies")
    
    print("\nServer will be available at:")
    print("👉 http://localhost:5000")
    print("\nHealth check endpoint:")
    print("👉 http://localhost:5000/api/health")
    print("\nPress Ctrl+C to stop the server")
    print("="*60 + "\n")
    
    try:
        app.run(debug=True, port=5000, host='0.0.0.0')
    except Exception as e:
        print(f"\n✗ Failed to start server: {e}")
        print("Check if port 5000 is already in use:")
        print("  lsof -i :5000  # On Linux/Mac")
        print("  netstat -ano | findstr :5000  # On Windows")
        sys.exit(1)
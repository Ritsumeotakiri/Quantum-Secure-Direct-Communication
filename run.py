#!/usr/bin/env python3
"""
Run the QSDC Flask Web Application
"""
import os
import sys
import subprocess

def check_dependencies():
    """Check if required packages are installed"""
    required = ['flask', 'numpy', 'matplotlib']
    missing = []
    
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"Missing packages: {', '.join(missing)}")
        print("Installing dependencies...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    
    # Try importing Qiskit
    try:
        from qiskit import QuantumCircuit
        print("✓ Qiskit available for quantum simulations")
    except ImportError:
        print("⚠ Qiskit not found. Using numpy-based simulation only.")

def main():
    """Start the Flask application"""
    from app import app
    
    print("\n" + "="*50)
    print("Quantum Secure Direct Communication Simulator")
    print("="*50)
    print("\nStarting Flask server...")
    print("Open your browser and navigate to:")
    print("👉 http://localhost:5000")
    print("\nPress Ctrl+C to stop the server")
    print("="*50 + "\n")
    
    app.run(debug=True, port=5000)

if __name__ == "__main__":
    check_dependencies()
    main()
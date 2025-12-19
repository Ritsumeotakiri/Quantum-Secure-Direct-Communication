from setuptools import setup, find_packages

setup(
    name="qsdc-simulator",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        'flask>=3.0.0',
        'numpy>=1.24.3',
        'matplotlib>=3.7.2',
        'qiskit>=1.0.2',
        'qiskit-aer>=0.13.0',
        'flask-cors>=4.0.0',
        'python-dotenv>=1.0.0',
    ],
    python_requires='>=3.8',
)

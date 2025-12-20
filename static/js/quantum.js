// Quantum QSDC Simulator Frontend Logic
class QSDCInterface {
    constructor() {
        this.currentSimulation = null;
        this.initEventListeners();
        this.initCharts();
        this.updateSliders();
    }

    initEventListeners() {
        // Defensive: attach event listeners only if elements exist
        const runBtn = document.getElementById('runSimulation');
        if (runBtn) {
            runBtn.addEventListener('click', () => this.runSimulation());
        } else {
            console.error('Element #runSimulation not found');
        }

        const messageInput = document.getElementById('message');
        const alertOverlay = document.getElementById('charAlert');
        const alertOkBtn = document.getElementById('alertOkBtn');

        if (messageInput && alertOverlay && alertOkBtn) {

            messageInput.addEventListener('input', () => {
                if (messageInput.value.length === 49) {
                    alertOverlay.style.display = 'flex';
                    messageInput.blur(); // remove cursor
                }
            });

            alertOkBtn.addEventListener('click', () => {
                messageInput.value = '';
                alertOverlay.style.display = 'none';
                messageInput.focus();
            });
        }

        const vizBtn = document.getElementById('visualizeQuantum');
        if (vizBtn) {
            vizBtn.addEventListener('click', () => this.visualizeQuantum());
        }

        const controlRatio = document.getElementById('controlRatio');
        const controlRatioValue = document.getElementById('controlRatioValue');
        if (controlRatio && controlRatioValue) {
            controlRatio.addEventListener('input', (e) => {
                controlRatioValue.textContent = Math.round(e.target.value * 100) + '%';
            });
        }

        const noiseLevel = document.getElementById('noiseLevel');
        const noiseLevelValue = document.getElementById('noiseLevelValue');
        if (noiseLevel && noiseLevelValue) {
            noiseLevel.addEventListener('input', (e) => {
                noiseLevelValue.textContent = Math.round(e.target.value * 100) + '%';
            });
        }

        const eveAttackProbability = document.getElementById('eveAttackProbability');
        const eveAttackProbabilityValue = document.getElementById('eveAttackProbabilityValue');
        if (eveAttackProbability && eveAttackProbabilityValue) {
            eveAttackProbability.addEventListener('input', (e) => {
                eveAttackProbabilityValue.textContent = Math.round(e.target.value * 100) + '%';
            });
        }

        // Increase/Decrease buttons for sliders
        const increaseButtons = document.querySelectorAll('.btn-increase');
        increaseButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const target = btn.getAttribute('data-target');
                const input = document.getElementById(target);
                const span = document.getElementById(target + 'Value');
                let value = parseFloat(input.value);
                const step = parseFloat(input.step);
                const max = parseFloat(input.max);
                value = Math.min(value + step, max);
                input.value = value;
                span.textContent = Math.round(value * 100) + '%';
            });
        });

        const decreaseButtons = document.querySelectorAll('.btn-decrease');
        decreaseButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const target = btn.getAttribute('data-target');
                const input = document.getElementById(target);
                const span = document.getElementById(target + 'Value');
                let value = parseFloat(input.value);
                const step = parseFloat(input.step);
                const min = parseFloat(input.min);
                value = Math.max(value - step, min);
                input.value = value;
                span.textContent = Math.round(value * 100) + '%';
            });
        });

        const evePresence = document.getElementById('evePresence');
        const eveStatus = document.getElementById('eveStatus');
        const attackTypeGroup = document.getElementById('attackTypeGroup');
        const eveAttackBitsGroup = document.getElementById('eveAttackBitsGroup');
        const eveAttackBits = document.getElementById('eveAttackBits');
        const eveAttackProbabilityGroup = document.getElementById('eveAttackProbabilityGroup');
        if (evePresence) {
            evePresence.addEventListener('change', (e) => {
                const eveAttackProbability = document.getElementById('eveAttackProbability');
                if (eveStatus) eveStatus.textContent = e.target.checked ? 'Present' : 'Absent';
                if (attackTypeGroup) attackTypeGroup.style.opacity = e.target.checked ? '1' : '0.5';
                if (eveAttackBitsGroup) eveAttackBitsGroup.style.opacity = e.target.checked ? '1' : '0.5';
                if (eveAttackProbabilityGroup) eveAttackProbabilityGroup.style.opacity = e.target.checked ? '1' : '0.5';
                if (eveAttackBits) eveAttackBits.disabled = !e.target.checked;
                if (eveAttackProbability) eveAttackProbability.disabled = !e.target.checked;
            });
        }

        const showQuantumMath = document.getElementById('showQuantumMath');
        if (showQuantumMath) {
            showQuantumMath.addEventListener('click', (e) => {
                e.preventDefault();
                this.showModal('quantumModal');
            });
        }

        const showAbout = document.getElementById('showAbout');
        if (showAbout) {
            showAbout.addEventListener('click', (e) => {
                e.preventDefault();
                this.showModal('aboutModal');
            });
        }

        const showBitExplanation = document.getElementById('showBitExplanation');
        if (showBitExplanation) {
            showBitExplanation.addEventListener('click', (e) => {
                e.preventDefault();
                const modal = document.getElementById('bitExplainModal');
                if (!modal) return;
                // toggle modal visibility
                if (modal.style.display === 'block') {
                    modal.style.display = 'none';
                } else {
                    this.showModal('bitExplainModal');
                }
            });
            // also allow keyboard focus + Enter to open
            showBitExplanation.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    showBitExplanation.click();
                }
            });
        }

        // Close modals (buttons)
        const closeButtons = document.querySelectorAll('.close');
        if (closeButtons) {
            closeButtons.forEach(closeBtn => {
                closeBtn.addEventListener('click', () => {
                    document.querySelectorAll('.modal').forEach(modal => {
                        modal.style.display = 'none';
                    });
                    try { document.body.style.overflow = ''; } catch (e) { }
                });
            });
        }

        // Close modal when clicking outside
        window.addEventListener('click', (e) => {
            if (e.target && e.target.classList && e.target.classList.contains('modal')) {
                e.target.style.display = 'none';
                try { document.body.style.overflow = ''; } catch (err) { }
            }
        });

        const runAnother = document.getElementById('runAnother');
        if (runAnother) {
            runAnother.addEventListener('click', () => {
                const resultsSection = document.getElementById('resultsSection');
                if (resultsSection) resultsSection.classList.add('hidden');
                window.scrollTo(0, 0);
            });
        }

        const downloadBtn = document.getElementById('downloadResults');
        if (downloadBtn) {
            downloadBtn.addEventListener('click', () => this.downloadResults());
        }
    }

    initCharts() {
        // Transmission chart
        this.transmissionChart = new Chart(
            document.getElementById('transmissionChart'),
            {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        {
                            label: 'Sent Bits',
                            data: [],
                            borderColor: '#00c6ff',
                            backgroundColor: 'rgba(0, 198, 255, 0.1)',
                            tension: 0.4,
                            pointRadius: 5
                        },
                        {
                            label: 'Received Bits',
                            data: [],
                            borderColor: '#ff6400',
                            backgroundColor: 'rgba(255, 100, 0, 0.1)',
                            tension: 0.4,
                            pointRadius: 5
                        }
                    ]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'top',
                            labels: {
                                color: '#e0e0e0',
                                font: {
                                    size: 12
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            },
                            ticks: {
                                color: '#aaa'
                            }
                        },
                        y: {
                            min: -0.1,
                            max: 1.1,
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            },
                            ticks: {
                                color: '#aaa',
                                stepSize: 1
                            }
                        }
                    }
                }
            }
        );

        // Quantum metrics chart
        this.quantumMetricsChart = new Chart(
            document.getElementById('quantumMetricsChart'),
            {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [
                        {
                            label: 'Entanglement',
                            data: [],
                            borderColor: '#00c6ff',
                            backgroundColor: 'rgba(0, 198, 255, 0.1)',
                            tension: 0.4
                        },
                        {
                            label: 'Purity',
                            data: [],
                            borderColor: '#ff6400',
                            backgroundColor: 'rgba(255, 100, 0, 0.1)',
                            tension: 0.4
                        },
                        {
                            label: 'Fidelity',
                            data: [],
                            borderColor: '#32ff32',
                            backgroundColor: 'rgba(50, 255, 50, 0.1)',
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: {
                            position: 'top',
                            labels: {
                                color: '#e0e0e0',
                                font: {
                                    size: 12
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            },
                            ticks: {
                                color: '#aaa'
                            }
                        },
                        y: {
                            min: 0,
                            max: 1,
                            grid: {
                                color: 'rgba(255, 255, 255, 0.1)'
                            },
                            ticks: {
                                color: '#aaa',
                                stepSize: 0.2
                            }
                        }
                    }
                }
            }
        );
    }

    async runSimulation() {
        // Show loading state
        const runBtn = document.getElementById('runSimulation');
        const originalText = runBtn.innerHTML;
        runBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Simulating Quantum Protocol...';
        runBtn.disabled = true;

        // Reset protocol steps
        this.resetProtocolSteps();

        // Get simulation parameters
        const params = {
            message: document.getElementById('message').value || 'Hello Quantum!',
            eve_present: document.getElementById('evePresence').checked,
            attack_type: document.getElementById('attackType').value,
            control_ratio: parseFloat(document.getElementById('controlRatio').value),
            noise_level: parseFloat(document.getElementById('noiseLevel').value),
            eve_attack_bits: document.getElementById('eveAttackBits').value.trim() || null,
            eve_attack_probability: parseFloat(document.getElementById('eveAttackProbability').value)
        };

        try {
            // Step 1: Alice initiates send
            this.setActiveStep(1);
            await this.delay(800);

            // Step 2: Bob prepares Bell pair
            this.setActiveStep(2);
            await this.delay(800);

            // Step 3: Photon transmission to Alice
            this.setActiveStep(3);

            // Send request to backend
            const response = await fetch('/simulate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(params)
            });

            const data = await response.json();

            if (data.success) {
                // Step 4: Alice's operation
                this.setActiveStep(4);
                await this.delay(800);

                // Step 5: Return transmission to Bob
                this.setActiveStep(5);
                await this.delay(800);

                // Step 6: Bell measurement
                this.setActiveStep(6);
                await this.delay(800);

                this.currentSimulation = data.results;
                this.displayResults(data.results);
                document.getElementById('resultsSection').classList.remove('hidden');
                window.scrollTo(0, document.getElementById('resultsSection').offsetTop);

                // Show success animation
                this.showSuccessAnimation();
            } else {
                throw new Error(data.error || 'Simulation failed');
            }

        } catch (error) {
            this.showError('Simulation Error', error.message);
            console.error('Simulation error:', error);
        } finally {
            // Reset button
            runBtn.innerHTML = originalText;
            runBtn.disabled = false;
        }
    }

    async visualizeQuantum() {
        try {
            const response = await fetch('/api/quantum_state', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ state_type: 'bell' })
            });

            const data = await response.json();

            if (data.success && data.image) {
                const vizArea = document.querySelector('.quantum-visualization');
                vizArea.innerHTML = `
                    <img src="data:image/png;base64,${data.image}" 
                         alt="Quantum State Visualization" 
                         style="max-width: 100%; border-radius: 10px; border: 1px solid rgba(255, 255, 255, 0.2);">
                `;
            }
        } catch (error) {
            console.error('Visualization error:', error);
        }
    }

    displayResults(results) {
        // Update transmission chart
        const sentBits = results.transmission.sent_bits;
        const receivedBits = results.transmission.received_bits;

        this.transmissionChart.data.labels = Array.from({ length: sentBits.length }, (_, i) => i + 1);
        this.transmissionChart.data.datasets[0].data = sentBits;
        this.transmissionChart.data.datasets[1].data = receivedBits;
        this.transmissionChart.update();

        // Update quantum metrics chart
        const metrics = results.metrics;
        const steps = metrics.entanglement?.length || 0;

        this.quantumMetricsChart.data.labels = Array.from({ length: steps }, (_, i) => i + 1);
        this.quantumMetricsChart.data.datasets[0].data = metrics.entanglement || [];
        this.quantumMetricsChart.data.datasets[1].data = metrics.purity || [];
        this.quantumMetricsChart.data.datasets[2].data = metrics.fidelity || [];
        this.quantumMetricsChart.update();

        // Update security metrics
        const securityHTML = `
            <div class="security-stats">
                <div class="security-stat">
                    <span class="stat-label">Quantum Bit Error Rate</span>
                    <span class="stat-value">${(results.security.qber * 100).toFixed(2)}%</span>
                </div>
                <div class="security-stat">
                    <span class="stat-label">Eavesdropper Detection</span>
                    <span class="stat-value ${results.security.eve_detected ? 'error-text' : 'success-text'}">
                        ${results.security.eve_detected ? 'DETECTED' : 'NOT DETECTED'}
                    </span>
                </div>
                <div class="security-stat">
                    <span class="stat-label">Control Photons</span>
                    <span class="stat-value">${results.security.control_results.length}</span>
                </div>
                <div class="security-stat">
                    <span class="stat-label">Suspicious Controls</span>
                    <span class="stat-value">${results.security.control_results.filter(c => c.error).length}</span>
                </div>
            </div>
        `;
        document.getElementById('securityMetrics').innerHTML = securityHTML;

        // Update detailed results
        document.getElementById('originalMessage').textContent = results.original_message;
        document.getElementById('reconstructedMessage').textContent = results.reconstructed_message;
        document.getElementById('successRate').textContent =
            (results.success_percentage !== undefined ? results.success_percentage : (results.success ? 100 : 0)).toFixed(1) + '%';
        document.getElementById('successRate').className =
            (results.success_percentage !== undefined ? results.success_percentage : (results.success ? 100 : 0)) >= 100 ? 'stat-value success-text' :
                (results.success_percentage !== undefined ? results.success_percentage : (results.success ? 100 : 0)) >= 50 ? 'stat-value warning-text' : 'stat-value error-text';
        document.getElementById('errorRate').textContent = (results.security.error_rate * 100).toFixed(2) + '%';
        document.getElementById('qber').textContent = (results.security.qber * 100).toFixed(2) + '%';
        document.getElementById('eveDetected').textContent = results.security.eve_detected ? 'YES' : 'NO';
        document.getElementById('eveDetected').className =
            results.security.eve_detected ? 'stat-value error-text' : 'stat-value success-text';

        // Display bit sequence
        const bitContainer = document.getElementById('bitSequence');
        if (!bitContainer) {
            console.error('bitSequence element not found');
            return;
        }
        bitContainer.innerHTML = '';

        const modes = results.transmission.modes;
        const sent = results.transmission.sent_bits;
        const received = results.transmission.received_bits;

        let sentIdx = 0;
        for (let i = 0; i < modes.length; i++) {
            const bitDiv = document.createElement('div');
            bitDiv.className = 'bit';

            if (modes[i] === 'control') {
                bitDiv.textContent = 'C';
                bitDiv.style.background = 'rgba(255, 255, 255, 0.1)';
                bitDiv.style.color = '#aaa';
                bitDiv.title = 'Control photon for security check';
            } else {
                const sentBit = sent[sentIdx];
                const receivedBit = received[sentIdx];
                const isError = sentBit !== receivedBit;

                bitDiv.textContent = receivedBit;
                bitDiv.className += isError ? ' bit-error' : sentBit === 0 ? ' bit-0' : ' bit-1';
                bitDiv.title = isError ? `Error: sent ${sentBit}, received ${receivedBit}` : `Correct: sent ${sentBit}`;

                sentIdx++;
            }

            bitContainer.appendChild(bitDiv);
        }

        // Update protocol diagram with results
        this.updateProtocolDiagram(results);
        // Render detailed bit transmission sequence table (original/sent/received)
        try { renderBitSequence(results); } catch (e) { console.error('renderBitSequence error', e); }
    }

    updateProtocolDiagram(results) {
        const steps = document.querySelectorAll('.step-content');

        if (steps.length >= 2) {
            // Update step 3 with actual encoding info
            const encodingStep = steps[2];
            const sentBits = results.transmission.sent_bits;
            const controlCount = results.security.control_results.length;

            encodingStep.innerHTML = `
                <strong>Alice's Operation</strong>
                <p>${sentBits.length} message bits</p>
                <p>${controlCount} control photons</p>
                <p>Success: ${results.success ? '✓' : '✗'}</p>
            `;

            // Update step 5 with measurement results
            const measurementStep = steps[4];
            const errorRate = (results.security.error_rate * 100).toFixed(1);

            measurementStep.innerHTML = `
                <strong>Bell Measurement</strong>
                <p>Error rate: ${errorRate}%</p>
                <p>Eve: ${results.security.eve_detected ? 'Detected' : 'Not detected'}</p>
            `;
        }
    }

    showSuccessAnimation() {
        // Create particle animation
        const vizArea = document.querySelector('.quantum-visualization');
        if (!vizArea) return;

        const particles = document.createElement('div');
        particles.style.position = 'absolute';
        particles.style.width = '100%';
        particles.style.height = '100%';
        particles.style.pointerEvents = 'none';
        particles.style.zIndex = '100';

        vizArea.appendChild(particles);

        // Create particles
        for (let i = 0; i < 50; i++) {
            const particle = document.createElement('div');
            particle.style.position = 'absolute';
            particle.style.width = '4px';
            particle.style.height = '4px';
            particle.style.background = i % 2 === 0 ? '#00c6ff' : '#ff6400';
            particle.style.borderRadius = '50%';
            particle.style.left = Math.random() * 100 + '%';
            particle.style.top = Math.random() * 100 + '%';
            particle.style.animation = `particleFloat ${1 + Math.random() * 2}s ease-out forwards`;

            particles.appendChild(particle);
        }

        // Add CSS animation
        if (!document.querySelector('#particle-animation')) {
            const style = document.createElement('style');
            style.id = 'particle-animation';
            style.textContent = `
                @keyframes particleFloat {
                    0% {
                        transform: translate(0, 0) scale(1);
                        opacity: 1;
                    }
                    100% {
                        transform: translate(${Math.random() * 100 - 50}px, -100px) scale(0);
                        opacity: 0;
                    }
                }
            `;
            document.head.appendChild(style);
        }

        // Remove particles after animation
        setTimeout(() => {
            if (particles.parentNode) {
                particles.parentNode.removeChild(particles);
            }
        }, 2000);
    }

    showModal(modalId) {
        const modal = document.getElementById(modalId);
        if (!modal) return;
        modal.style.display = 'block';
        modal.style.zIndex = '2000';
        const content = modal.querySelector('.modal-content');
        if (content) {
            content.style.zIndex = '2001';
            content.setAttribute('tabindex', '-1');
            try { content.focus(); } catch (e) { }
        }
        // prevent background scrolling while modal is open
        try { document.body.style.overflow = 'hidden'; } catch (e) { }
    }

    showError(title, message) {
        // Create error notification
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-notification';
        errorDiv.innerHTML = `
            <div style="display: flex; align-items: center;">
                <i class="fas fa-exclamation-triangle" style="margin-right: 10px; color: #ff3232;"></i>
                <div>
                    <strong>${title}</strong>
                    <p style="margin: 5px 0 0 0; font-size: 0.9em;">${message}</p>
                </div>
            </div>
        `;

        errorDiv.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: rgba(255, 50, 50, 0.2);
            border: 1px solid rgba(255, 50, 50, 0.5);
            color: #ff3232;
            padding: 15px;
            border-radius: 8px;
            z-index: 1000;
            max-width: 400px;
            backdrop-filter: blur(10px);
            animation: slideIn 0.3s ease-out;
        `;

        document.body.appendChild(errorDiv);

        // Add animation
        if (!document.querySelector('#slide-in-animation')) {
            const style = document.createElement('style');
            style.id = 'slide-in-animation';
            style.textContent = `
                @keyframes slideIn {
                    from {
                        transform: translateX(100%);
                        opacity: 0;
                    }
                    to {
                        transform: translateX(0);
                        opacity: 1;
                    }
                }
            `;
            document.head.appendChild(style);
        }

        // Remove after 5 seconds
        setTimeout(() => {
            errorDiv.style.animation = 'slideOut 0.3s ease-out forwards';
            setTimeout(() => {
                if (errorDiv.parentNode) {
                    errorDiv.parentNode.removeChild(errorDiv);
                }
            }, 300);
        }, 5000);
    }

    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    setActiveStep(stepNumber) {
        // Remove active class from all steps
        document.querySelectorAll('.protocol-diagram .step').forEach(step => {
            step.classList.remove('active');
        });

        // Add active class to the specified step
        const stepElement = document.querySelector(`.protocol-diagram .step:nth-child(${stepNumber * 2 - 1})`);
        if (stepElement) {
            stepElement.classList.add('active');
        }
    }

    resetProtocolSteps() {
        document.querySelectorAll('.protocol-diagram .step').forEach(step => {
            step.classList.remove('active');
        });
    }

    downloadResults() {
        if (!this.currentSimulation) {
            this.showError('No Data', 'Please run a simulation first.');
            return;
        }

        const dataStr = JSON.stringify(this.currentSimulation, null, 2);
        const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);

        const exportFileDefaultName = `qsdc_simulation_${new Date().toISOString().replace(/[:.]/g, '-')}.json`;

        const linkElement = document.createElement('a');
        linkElement.setAttribute('href', dataUri);
        linkElement.setAttribute('download', exportFileDefaultName);
        linkElement.click();
    }

    updateSliders() {
        // Initialize slider values (defensive)
        const controlRatio = document.getElementById('controlRatio');
        const controlRatioValue = document.getElementById('controlRatioValue');
        if (controlRatio && controlRatioValue) {
            controlRatioValue.textContent = Math.round(controlRatio.value * 100) + '%';
        }

        const noiseLevel = document.getElementById('noiseLevel');
        const noiseLevelValue = document.getElementById('noiseLevelValue');
        if (noiseLevel && noiseLevelValue) {
            noiseLevelValue.textContent = Math.round(noiseLevel.value * 100) + '%';
        }

        const eveAttackProbability = document.getElementById('eveAttackProbability');
        const eveAttackProbabilityValue = document.getElementById('eveAttackProbabilityValue');
        if (eveAttackProbability && eveAttackProbabilityValue) {
            eveAttackProbabilityValue.textContent = Math.round(eveAttackProbability.value * 100) + '%';
        }

        // Initialize Eve controls based on toggle state
        const evePresence = document.getElementById('evePresence');
        const eveStatus = document.getElementById('eveStatus');
        const attackTypeGroup = document.getElementById('attackTypeGroup');
        const eveAttackBitsGroup = document.getElementById('eveAttackBitsGroup');
        const eveAttackBits = document.getElementById('eveAttackBits');
        const eveAttackProbabilityGroup = document.getElementById('eveAttackProbabilityGroup');
        if (evePresence) {
            const isEvePresent = evePresence.checked;
            if (eveStatus) eveStatus.textContent = isEvePresent ? 'Present' : 'Absent';
            if (attackTypeGroup) attackTypeGroup.style.opacity = isEvePresent ? '1' : '0.5';
            if (eveAttackBitsGroup) eveAttackBitsGroup.style.opacity = isEvePresent ? '1' : '0.5';
            if (eveAttackProbabilityGroup) eveAttackProbabilityGroup.style.opacity = isEvePresent ? '1' : '0.5';
            if (eveAttackBits) eveAttackBits.disabled = !isEvePresent;
            if (eveAttackProbability) eveAttackProbability.disabled = !isEvePresent;
        }
    }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.qsdcInterface = new QSDCInterface();

    // Add LaTeX rendering for math modal
    if (typeof MathJax !== 'undefined') {
        MathJax.Hub.Queue(["Typeset", MathJax.Hub]);
    }

    // Add keyboard shortcuts
    document.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            document.getElementById('runSimulation').click();
        }
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal').forEach(modal => {
                modal.style.display = 'none';
            });
        }
    });
});

// Render a table showing each transmission with original/sent/received and bell probabilities
function renderBitSequence(results) {
    const tbody = document.querySelector('#bit-sequence tbody');
    if (!tbody) return;
    tbody.innerHTML = '';

    const modes = (results.transmission && results.transmission.modes) || [];
    const orig = (results.transmission && results.transmission.original_bits) || [];
    const sent = (results.transmission && results.transmission.sent_bits) || [];
    const recv = (results.transmission && results.transmission.received_bits) || [];
    const probs = (results.transmission && results.transmission.bell_probs) || [];

    let sentIdx = 0;
    for (let i = 0; i < modes.length; i++) {
        const mode = modes[i] || '';
        const o = (i < orig.length && orig[i] !== null && orig[i] !== undefined) ? orig[i] : '';
        const s = (sentIdx < sent.length) ? sent[sentIdx] : '';
        const r = (sentIdx < recv.length) ? recv[sentIdx] : '';
        const bp = probs[i] ? Object.entries(probs[i]).map(([k, v]) => `${k}:${(v || 0).toFixed(2)}`).join(' ') : '';

        const tr = document.createElement('tr');
        tr.innerHTML = `<td>${i + 1}</td><td>${mode}</td><td>${o}</td><td>${s}</td><td>${r}</td><td>${bp}</td>`;
        if (o !== '' && s !== '' && r !== '' && String(s) !== String(r)) tr.style.backgroundColor = '#fdecea';
        tbody.appendChild(tr);

        if (mode === 'message') sentIdx++;
    }
}
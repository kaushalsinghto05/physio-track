// PhysioTrack Main JavaScript
// Handles video streaming, canvas overlay, and real-time updates

class PhysioTrackApp {
    constructor() {
        this.videoElement = document.getElementById('videoFeed');
        this.canvas = document.getElementById('overlayCanvas');
        this.ctx = this.canvas.getContext('2d');
        this.statusBanner = document.getElementById('statusBanner');
        this.repCounter = document.getElementById('repCounter');
        this.symmetryDisplay = document.getElementById('symmetryDisplay');
        this.warningsContainer = document.getElementById('warningsContainer');
        
        this.isStreaming = false;
        this.pollInterval = null;
        this.voiceEnabled = true;
        
        this.init();
    }
    
    init() {
        // Set up event listeners
        const startBtn = document.getElementById('startBtn');
        const stopBtn = document.getElementById('stopBtn');
        const voiceToggle = document.getElementById('voiceToggle');
        
        if (startBtn) {
            startBtn.addEventListener('click', () => this.startSession());
        }
        
        if (stopBtn) {
            stopBtn.addEventListener('click', () => this.stopSession());
        }
        
        if (voiceToggle) {
            voiceToggle.addEventListener('change', (e) => {
                this.voiceEnabled = e.target.checked;
                this.toggleVoice(this.voiceEnabled);
            });
        }
        
        // Set canvas size to match video
        if (this.videoElement) {
            this.videoElement.addEventListener('loadedmetadata', () => {
                this.canvas.width = this.videoElement.videoWidth;
                this.canvas.height = this.videoElement.videoHeight;
            });
        }
    }
    
    async startSession() {
        const exerciseSelect = document.getElementById('exerciseSelect');
        const targetReps = document.getElementById('targetReps').value;
        
        if (!exerciseSelect || !targetReps) {
            alert('Please select an exercise and target reps');
            return;
        }
        
        const exercise = exerciseSelect.value;
        
        try {
            // Start video stream
            this.videoElement.src = `/video_feed?exercise=${exercise}&target_reps=${targetReps}`;
            this.isStreaming = true;
            
            // Start polling for status updates
            this.startPolling();
            
            // Update UI
            document.getElementById('exerciseSelector').classList.add('hidden');
            document.getElementById('videoContainer').classList.remove('hidden');
            document.getElementById('controls').classList.remove('hidden');
            
            this.updateStatus('info', 'Starting session... Please stand in front of the camera');
            
        } catch (error) {
            console.error('Error starting session:', error);
            this.updateStatus('danger', 'Failed to start session. Please check your camera.');
        }
    }
    
    stopSession() {
        this.isStreaming = false;
        
        // Stop polling
        if (this.pollInterval) {
            clearInterval(this.pollInterval);
            this.pollInterval = null;
        }
        
        // Stop video stream
        if (this.videoElement) {
            this.videoElement.src = '';
        }
        
        // Redirect to report
        window.location.href = '/end_session';
    }
    
    startPolling() {
        // Poll for status updates every 500ms
        this.pollInterval = setInterval(() => {
            this.fetchStatus();
        }, 500);
    }
    
    async fetchStatus() {
        try {
            const response = await fetch('/status');
            const data = await response.json();
            
            if (data) {
                this.updateUI(data);
            }
        } catch (error) {
            console.error('Error fetching status:', error);
        }
    }
    
    updateUI(data) {
        // Update rep counter
        if (this.repCounter) {
            this.repCounter.textContent = data.rep_count || 0;
        }
        
        // Update symmetry display
        if (this.symmetryDisplay) {
            const delta = data.symmetry_delta || 0;
            this.symmetryDisplay.textContent = `${delta.toFixed(1)}°`;
        }
        
        // Update status banner
        if (data.form_warnings && data.form_warnings.length > 0) {
            const severity = this.getSeverity(data.form_warnings);
            this.updateStatus(severity, data.form_warnings[0]);
        } else if (data.state === 'up') {
            this.updateStatus('good', 'Good form - ready for next rep');
        } else if (data.state === 'down') {
            this.updateStatus('good', 'In motion...');
        }
        
        // Update warnings list
        this.updateWarnings(data.form_warnings || []);
        
        // Draw skeleton overlay if landmarks are available
        if (data.landmarks) {
            this.drawSkeleton(data.landmarks);
        }
    }
    
    updateStatus(type, message) {
        if (!this.statusBanner) return;
        
        this.statusBanner.className = 'status-banner';
        this.statusBanner.classList.add(type);
        this.statusBanner.textContent = message;
    }
    
    updateWarnings(warnings) {
        if (!this.warningsContainer) return;
        
        this.warningsContainer.innerHTML = '';
        
        if (warnings.length === 0) {
            this.warningsContainer.innerHTML = '<p class="text-secondary">No form issues detected</p>';
            return;
        }
        
        warnings.forEach(warning => {
            const div = document.createElement('div');
            div.className = 'warning-item';
            
            // Determine severity class
            if (warning.toLowerCase().includes('severe')) {
                div.classList.add('severe');
            } else if (warning.toLowerCase().includes('minor')) {
                div.classList.add('minor');
            }
            
            div.textContent = warning;
            this.warningsContainer.appendChild(div);
        });
    }
    
    getSeverity(warnings) {
        if (!warnings || warnings.length === 0) return 'good';
        
        const warningText = warnings.join(' ').toLowerCase();
        
        if (warningText.includes('severe')) {
            return 'danger';
        } else if (warningText.includes('minor')) {
            return 'warning';
        } else {
            return 'warning';
        }
    }
    
    drawSkeleton(landmarks) {
        if (!this.canvas || !this.ctx) return;
        
        // Clear canvas
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Draw connections
        const connections = [
            [11, 12], // shoulders
            [11, 13], [13, 15], // left arm
            [12, 14], [14, 16], // right arm
            [11, 23], [12, 24], // torso
            [23, 24], // hips
            [23, 25], [25, 27], // left leg
            [24, 26], [26, 28], // right leg
        ];
        
        this.ctx.strokeStyle = '#00ff00';
        this.ctx.lineWidth = 3;
        
        connections.forEach(([i, j]) => {
            if (landmarks[i] && landmarks[j]) {
                const [x1, y1] = landmarks[i];
                const [x2, y2] = landmarks[j];
                
                this.ctx.beginPath();
                this.ctx.moveTo(x1, y1);
                this.ctx.lineTo(x2, y2);
                this.ctx.stroke();
            }
        });
        
        // Draw joints
        this.ctx.fillStyle = '#ff0000';
        landmarks.forEach(([x, y]) => {
            if (x && y) {
                this.ctx.beginPath();
                this.ctx.arc(x, y, 5, 0, 2 * Math.PI);
                this.ctx.fill();
            }
        });
    }
    
    async toggleVoice(enabled) {
        try {
            await fetch('/toggle_voice', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ enabled: enabled })
            });
        } catch (error) {
            console.error('Error toggling voice:', error);
        }
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.physioTrack = new PhysioTrackApp();
});

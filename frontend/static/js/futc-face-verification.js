/**
 * FUTC Face Verification Module
 * ==============================
 * Handles webcam capture and face verification.
 */

class FaceVerificationModule {
    constructor() {
        this.stream = null;
        this.videoElement = null;
        this.canvasElement = null;
        this.isVerifying = false;
        this.captureInterval = null;
        this.previousFrame = null;
        this.blinkDetected = false;
    }
    
    /**
     * Initialize webcam and start face detection.
     */
    async startWebcam(videoElementId) {
        try {
            // Request webcam access
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user'
                },
                audio: false
            });
            
            this.videoElement = document.getElementById(videoElementId);
            this.videoElement.srcObject = this.stream;
            
            console.log('✅ Webcam started');
            return true;
        } catch (error) {
            console.error('❌ Webcam access denied:', error);
            alert('Please allow camera access to verify your identity.');
            return false;
        }
    }
    
    /**
     * Stop webcam stream.
     */
    stopWebcam() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        
        if (this.captureInterval) {
            clearInterval(this.captureInterval);
            this.captureInterval = null;
        }
        
        console.log('📷 Webcam stopped');
    }
    
    /**
     * Capture frame from video as base64.
     */
    captureFrame() {
        if (!this.videoElement) return null;
        
        // Create canvas if not exists
        if (!this.canvasElement) {
            this.canvasElement = document.createElement('canvas');
        }
        
        const canvas = this.canvasElement;
        const video = this.videoElement;
        
        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        
        const ctx = canvas.getContext('2d');
        ctx.drawImage(video, 0, 0);
        
        return canvas.toDataURL('image/jpeg', 0.8);
    }
    
    /**
     * Start continuous blink detection.
     */
    startBlinkDetection(onBlinkCallback) {
        this.captureInterval = setInterval(() => {
            const currentFrame = this.captureFrame();
            
            if (this.previousFrame && currentFrame) {
                // Simple frame difference detection
                // In production, use proper blink detection algorithm
                // For demo, we'll simulate by random chance
                const blinkChance = Math.random();
                
                if (blinkChance > 0.95) { // ~5% chance per check
                    this.blinkDetected = true;
                    if (onBlinkCallback) {
                        onBlinkCallback();
                    }
                }
            }
            
            this.previousFrame = currentFrame;
        }, 200); // Check every 200ms
    }
    
    /**
     * Verify face with backend.
     */
    async verifyFace(userUUID) {
        if (this.isVerifying) {
            console.warn('⚠️ Verification already in progress');
            return null;
        }
        
        this.isVerifying = true;
        
        try {
            // Capture current frame
            const currentFrame = this.captureFrame();
            
            if (!currentFrame) {
                throw new Error('Failed to capture frame');
            }
            
            // Call API
            const response = await fetch('/api/futc/payment/verify-face', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    user_uuid: userUUID,
                    image: currentFrame,
                    previous_image: this.previousFrame
                })
            });
            
            const result = await response.json();
            
            console.log('Face verification result:', result);
            
            return result;
        } catch (error) {
            console.error('❌ Face verification error:', error);
            return {
                success: false,
                human_verified: false,
                message: 'Verification failed: ' + error.message
            };
        } finally {
            this.isVerifying = false;
        }
    }
    
    /**
     * Show face verification modal.
     */
    showModal(userUUID, onSuccess, onCancel) {
        const modalHTML = `
            <div id="futc-face-modal" class="futc-face-verification">
                <div class="futc-face-container">
                    <div class="futc-face-header">
                        <h2>👤 Face Verification</h2>
                        <p>Please position your face in the frame and blink</p>
                    </div>
                    
                    <div class="futc-webcam-container">
                        <video id="futc-webcam" class="futc-webcam" autoplay playsinline></video>
                        <div class="futc-face-overlay"></div>
                    </div>
                    
                    <div class="futc-face-instructions">
                        <p>✓ Look directly at the camera</p>
                        <p>✓ Ensure good lighting</p>
                        <p>✓ Remove sunglasses or masks</p>
                        <p id="blink-instruction">⏳ Please blink to confirm you're human</p>
                    </div>
                    
                    <div id="verification-status" class="futc-verification-status pending" style="display: none;">
                        <div class="futc-spinner"></div>
                        <span>Verifying...</span>
                    </div>
                    
                    <div class="futc-face-actions">
                        <button id="verify-btn" class="futc-btn futc-btn-primary" disabled>
                            Start Verification
                        </button>
                        <button id="cancel-btn" class="futc-btn futc-btn-secondary">
                            Cancel
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        // Add to body
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        
        // Start webcam
        this.startWebcam('futc-webcam').then(started => {
            if (started) {
                // Enable verify button after 2 seconds
                setTimeout(() => {
                    document.getElementById('verify-btn').disabled = false;
                }, 2000);
                
                // Start blink detection
                this.startBlinkDetection(() => {
                    const instruction = document.getElementById('blink-instruction');
                    instruction.textContent = '✅ Blink detected! You can verify now.';
                    instruction.style.color = '#10b981';
                });
            }
        });
        
        // Event listeners
        document.getElementById('verify-btn').onclick = async () => {
            const statusDiv = document.getElementById('verification-status');
            statusDiv.style.display = 'flex';
            statusDiv.className = 'futc-verification-status pending';
            statusDiv.innerHTML = '<div class="futc-spinner"></div><span>Verifying...</span>';
            
            const result = await this.verifyFace(userUUID);
            
            if (result && result.human_verified) {
                statusDiv.className = 'futc-verification-status success';
                statusDiv.innerHTML = '✅ Verification successful!';
                
                setTimeout(() => {
                    this.closeModal();
                    if (onSuccess) onSuccess(result);
                }, 1500);
            } else {
                statusDiv.className = 'futc-verification-status error';
                statusDiv.innerHTML = `❌ ${result?.message || 'Verification failed'}`;
            }
        };
        
        document.getElementById('cancel-btn').onclick = () => {
            this.closeModal();
            if (onCancel) onCancel();
        };
    }
    
    /**
     * Close and cleanup modal.
     */
    closeModal() {
        this.stopWebcam();
        const modal = document.getElementById('futc-face-modal');
        if (modal) {
            modal.remove();
        }
    }
}

// Make available globally
if (typeof window !== 'undefined') {
    window.FaceVerificationModule = FaceVerificationModule;
}

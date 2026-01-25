/**
 * FUTC Card Scanner Modal
 * =======================
 * Integrates card scanner with modal UI and verification flow.
 */

class CardScannerModal {
    constructor() {
        this.scanner = null;
        this.userUUID = null;
        this.onSuccess = null;
        this.onCancel = null;
    }
    
    /**
     * Show scanner modal.
     */
    show(userUUID, onSuccess, onCancel) {
        console.log('🎥 Opening card scanner modal...');
        
        this.userUUID = userUUID;
        this.onSuccess = onSuccess;
        this.onCancel = onCancel;
        
        const modalHTML = `
            <div id="futc-scanner-modal" class="futc-scanner-modal" style="z-index: 2147483647 !important; position: fixed !important; top: 0 !important; left: 0 !important; right: 0 !important; bottom: 0 !important; display: flex !important;">
                <!-- Header -->
                <div class="futc-scanner-header">
                    <h2 class="futc-scanner-title">📸 Scan Your Card</h2>
                    <p class="futc-scanner-subtitle">Position card within frame - we'll capture both sides automatically</p>
                </div>
                
                <!-- Progress -->
                <div class="futc-scanner-progress">
                    <div id="step-front" class="futc-scanner-step active">
                        <span class="futc-scanner-step-icon">📄</span>
                        <span>Front Side</span>
                    </div>
                    <div id="step-back" class="futc-scanner-step">
                        <span class="futc-scanner-step-icon">📄</span>
                        <span>Back Side</span>
                    </div>
                    <div id="step-verify" class="futc-scanner-step">
                        <span class="futc-scanner-step-icon">✓</span>
                        <span>Verify</span>
                    </div>
                </div>
                
                <!-- Camera View -->
                <div class="futc-scanner-camera-container">
                    <!-- Video stream -->
                    <video id="scanner-video" class="futc-scanner-video" autoplay playsinline></video>
                    
                    <!-- Overlay canvas for detection visualization -->
                    <canvas id="scanner-overlay" class="futc-scanner-overlay"></canvas>
                    
                    <!-- Instructions overlay -->
                    <div id="scanner-instructions" class="futc-scanner-instructions">
                        <div style="background: rgba(59, 130, 246, 0.95); padding: 20px; border-radius: 12px; text-align: center;">
                            <h3 style="font-size: 24px; margin: 0 0 15px 0; color: white;">📱 STEP 1: Show FRONT of Card</h3>
                            <ul style="text-align: left; margin: 0; padding-left: 25px; font-size: 16px; line-height: 1.8;">
                                <li>✓ Hold card flat within the frame</li>
                                <li>✓ Show the side with card number</li>
                                <li>✓ Keep all 4 corners visible</li>
                                <li>✓ Hold still - auto-capture in 2-3 seconds</li>
                            </ul>
                        </div>
                    </div>
                    
                    <!-- Capture feedback -->
                    <div id="capture-feedback" class="futc-scanner-capture-feedback" style="display: none;"></div>
                    
                    <!-- Front card preview (after capture) -->
                    <div id="front-preview" class="futc-scanner-preview" style="display: none;">
                        <div class="futc-scanner-preview-label">✓ Front Captured</div>
                        <img id="front-preview-img" src="" alt="Front">
                    </div>
                    
                    <!-- Loading -->
                    <div id="scanner-loading" class="futc-scanner-loading" style="display: none;">
                        <div class="futc-scanner-spinner"></div>
                        <p>Initializing camera...</p>
                    </div>
                </div>
                
                <!-- Controls -->
                <div class="futc-scanner-controls">
                    <button id="scanner-manual-capture" class="futc-scanner-btn futc-scanner-btn-primary">
                        <span>📸</span>
                        <span>Capture Manually</span>
                    </button>
                    <button id="scanner-test-mode" class="futc-scanner-btn futc-scanner-btn-secondary" style="background: #f59e0b;">
                        <span>🧪</span>
                        <span>Test Mode</span>
                    </button>
                    <button id="scanner-cancel" class="futc-scanner-btn futc-scanner-btn-secondary">
                        <span>✕</span>
                        <span>Cancel</span>
                    </button>
                </div>
            </div>
        `;
        
        // Hide ALL modals temporarily to prevent z-index stacking issues
        console.log('🎯 Starting modal hiding process...');
        
        const checkoutModal = document.querySelector('.futc-modal-overlay');
        const faceModal = document.querySelector('.futc-face-modal-overlay');
        
        if (checkoutModal) {
            // Store original display value
            this.originalCheckoutDisplay = checkoutModal.style.display || window.getComputedStyle(checkoutModal).display;
            console.log('📦 Found checkout modal, original display:', this.originalCheckoutDisplay);
            // Hide aggressively with multiple methods
            checkoutModal.style.setProperty('display', 'none', 'important');
            checkoutModal.style.setProperty('visibility', 'hidden', 'important');
            checkoutModal.style.setProperty('opacity', '0', 'important');
            checkoutModal.style.setProperty('z-index', '-1', 'important');
            checkoutModal.style.setProperty('pointer-events', 'none', 'important');
            console.log('🚫 Checkout modal hidden with display:', checkoutModal.style.display);
        } else {
            console.warn('⚠️ Checkout modal not found!');
        }
        
        if (faceModal) {
            faceModal.style.setProperty('display', 'none', 'important');
            faceModal.style.setProperty('visibility', 'hidden', 'important');
            console.log('🚫 Face modal hidden');
        }
        
        // Add body class to help with CSS isolation
        document.body.classList.add('scanner-active');
        console.log('✅ Body class "scanner-active" added');
        
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        
        // Force scanner modal to be on top with maximum z-index
        const scannerModal = document.getElementById('futc-scanner-modal');
        if (scannerModal) {
            scannerModal.style.setProperty('z-index', '2147483647', 'important');
            scannerModal.style.setProperty('position', 'fixed', 'important');
            const computedZIndex = window.getComputedStyle(scannerModal).zIndex;
            console.log('✅ Scanner modal forced to top');
            console.log('   - Set z-index: 2147483647');
            console.log('   - Computed z-index:', computedZIndex);
            console.log('   - Position:', scannerModal.style.position);
        } else {
            console.error('❌ Scanner modal not found after insertion!');
        }
        
        // Initialize scanner
        this.initializeScanner();
    }
    
    /**
     * Initialize scanner and camera.
     */
    async initializeScanner() {
        const loadingEl = document.getElementById('scanner-loading');
        loadingEl.style.display = 'block';
        
        try {
            this.scanner = new CardScanner();
            
            // Set up callbacks
            this.scanner.onFrontCaptured = (imageData) => {
                this.handleFrontCaptured(imageData);
            };
            
            this.scanner.onBothSidesCaptured = (images) => {
                this.handleBothSidesCaptured(images);
            };
            
            // Start camera
            const started = await this.scanner.startCamera('scanner-video', 'scanner-overlay');
            
            if (started) {
                loadingEl.style.display = 'none';
                console.log('✅ Scanner initialized');
                console.log('✅ Loading screen hidden');
                
                // Double-check video visibility
                const video = document.getElementById('scanner-video');
                console.log('📺 Video element visible:', {
                    display: window.getComputedStyle(video).display,
                    visibility: window.getComputedStyle(video).visibility,
                    opacity: window.getComputedStyle(video).opacity,
                    zIndex: window.getComputedStyle(video).zIndex
                });
            } else {
                throw new Error('Failed to start camera');
            }
            
            // Set up manual capture button
            document.getElementById('scanner-manual-capture').onclick = () => {
                this.scanner.manualCapture();
            };
            
            // Set up test mode button
            document.getElementById('scanner-test-mode').onclick = () => {
                this.testWithGeneratedImages();
            };
            
            // Set up cancel button
            document.getElementById('scanner-cancel').onclick = () => {
                this.close();
                if (this.onCancel) this.onCancel();
            };
            
        } catch (error) {
            console.error('❌ Scanner initialization failed:', error);
            loadingEl.innerHTML = `
                <p style="color: #ef4444;">❌ Camera Error</p>
                <p style="font-size: 14px;">${error.message}</p>
            `;
            
            setTimeout(() => {
                this.close();
                if (this.onCancel) this.onCancel();
            }, 3000);
        }
    }
    
    /**
     * Test mode - use generated test images instead of camera.
     */
    async testWithGeneratedImages() {
        console.log('🧪 Running in test mode with generated images...');
        
        try {
            // Hide camera loading, show test mode message
            const loadingEl = document.getElementById('scanner-loading');
            loadingEl.innerHTML = '<p>🧪 Loading test images...</p>';
            loadingEl.style.display = 'block';
            
            // Load test images
            const frontImg = await fetch('/static/card_templates/test_card_front.jpg');
            const backImg = await fetch('/static/card_templates/test_card_back.jpg');
            
            if (!frontImg.ok || !backImg.ok) {
                throw new Error('Test images not found. Please ensure test_card_front.jpg and test_card_back.jpg exist in /static/card_templates/');
            }
            
            const frontBlob = await frontImg.blob();
            const backBlob = await backImg.blob();
            
            // Convert to base64
            const frontBase64 = await this.blobToBase64(frontBlob);
            const backBase64 = await this.blobToBase64(backBlob);
            
            loadingEl.style.display = 'none';
            
            console.log('✅ Test images loaded');
            console.log('  Front:', frontBase64.substring(0, 50) + '...');
            console.log('  Back:', backBase64.substring(0, 50) + '...');
            
            // Simulate front capture
            this.handleFrontCaptured(frontBase64);
            
            // Simulate back capture after 2 seconds
            setTimeout(() => {
                this.handleBothSidesCaptured({
                    front: frontBase64,
                    back: backBase64
                });
            }, 2000);
            
        } catch (error) {
            console.error('❌ Test mode failed:', error);
            const loadingEl = document.getElementById('scanner-loading');
            loadingEl.innerHTML = `
                <p style="color: #ef4444;">❌ Test Mode Error</p>
                <p style="font-size: 14px;">${error.message}</p>
            `;
            loadingEl.style.display = 'block';
            
            setTimeout(() => {
                loadingEl.style.display = 'none';
            }, 3000);
        }
    }
    
    /**
     * Convert blob to base64.
     */
    blobToBase64(blob) {
        return new Promise((resolve) => {
            const reader = new FileReader();
            reader.onloadend = () => resolve(reader.result);
            reader.readAsDataURL(blob);
        });
    }
    
    /**
     * Handle front side captured.
     */
    handleFrontCaptured(imageData) {
        console.log('✅ Front side captured');
        
        // Update progress
        document.getElementById('step-front').classList.remove('active');
        document.getElementById('step-front').classList.add('completed');
        document.getElementById('step-back').classList.add('active');
        
        // Show preview
        const preview = document.getElementById('front-preview');
        const previewImg = document.getElementById('front-preview-img');
        previewImg.src = imageData;
        preview.style.display = 'block';
        
        // Update instructions
        const instructions = document.getElementById('scanner-instructions');
        instructions.innerHTML = `
            <div style="background: rgba(34, 197, 94, 0.95); padding: 20px; border-radius: 12px; text-align: center;">
                <h3 style="font-size: 24px; margin: 0 0 15px 0; color: white;">🔄 STEP 2: FLIP to BACK Side</h3>
                <ul style="text-align: left; margin: 0; padding-left: 25px; font-size: 16px; line-height: 1.8;">
                    <li>✓ Turn card over to show the back</li>
                    <li>✓ Position CVV (3 digits) in frame</li>
                    <li>✓ Show signature strip area</li>
                    <li>✓ Hold still - auto-capture in 2-3 seconds</li>
                </ul>
            </div>
        `;
        
        // Show feedback
        const feedback = document.getElementById('capture-feedback');
        feedback.innerHTML = '<div style="font-size: 20px; font-weight: bold;">✅ FRONT CAPTURED!</div><div style="font-size: 16px; margin-top: 8px;">Now flip card to show the BACK side...</div>';
        feedback.style.display = 'block';
        feedback.style.background = 'rgba(34, 197, 94, 0.95)';
        feedback.style.padding = '20px';
        feedback.style.borderRadius = '12px';
        
        setTimeout(() => {
            feedback.style.display = 'none';
        }, 3000);
    }
    
    /**
     * Handle both sides captured - with detailed field extraction.
     */
    async handleBothSidesCaptured(images) {
        console.log('✅ Both sides captured');

        // Update progress
        document.getElementById('step-back').classList.remove('active');
        document.getElementById('step-back').classList.add('completed');
        document.getElementById('step-verify').classList.add('active');

        // Hide instructions
        document.getElementById('scanner-instructions').style.display = 'none';

        // Show processing feedback
        const feedback = document.getElementById('capture-feedback');
        feedback.innerHTML = `
            <div class="futc-spinner"></div>
            <span>Extracting card details...</span>
        `;
        feedback.style.display = 'block';
        feedback.style.background = 'rgba(59, 130, 246, 0.95)';

        // Verify with backend
        try {
            const result = await this.verifyBothSides(images);

            console.log('📊 Extraction results:', result);

            if (result.approved) {
                // Show success with extracted fields
                const frontFields = result.front_result || {};
                const backFields = result.back_result || {};

                feedback.innerHTML = `
                    <div style="text-align: left; max-width: 500px;">
                        <div style="text-align: center; margin-bottom: 15px;">
                            <span style="font-size: 32px;">✅</span>
                            <h3 style="margin: 10px 0; color: white;">Card Verified!</h3>
                        </div>

                        <div style="background: rgba(255,255,255,0.2); padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                            <strong style="display: block; margin-bottom: 10px;">📄 Front Side:</strong>
                            <div style="font-size: 14px; line-height: 1.8;">
                                ${frontFields.card_type ? `<div>💳 Type: ${frontFields.card_type}</div>` : ''}
                                ${frontFields.card_number ? `<div>🔢 Number: ${frontFields.card_number}</div>` : ''}
                                ${frontFields.expiry_date ? `<div>📅 Expires: ${frontFields.expiry_date}</div>` : ''}
                                ${frontFields.cardholder_name ? `<div>👤 Name: ${frontFields.cardholder_name}</div>` : ''}
                            </div>
                        </div>

                        <div style="background: rgba(255,255,255,0.2); padding: 15px; border-radius: 8px;">
                            <strong style="display: block; margin-bottom: 10px;">📄 Back Side:</strong>
                            <div style="font-size: 14px;">
                                ${backFields.cvv ? `<div>🔒 CVV: ${backFields.cvv}</div>` : ''}
                            </div>
                        </div>

                        <div style="margin-top: 15px; text-align: center; font-size: 12px; opacity: 0.9;">
                            Risk: ${result.combined_analysis?.risk_level || 'N/A'} (${result.combined_analysis?.risk_score || 0}/100)
                        </div>
                    </div>
                `;
                feedback.style.background = 'rgba(16, 185, 129, 0.95)';

                document.getElementById('step-verify').classList.remove('active');
                document.getElementById('step-verify').classList.add('completed');

                setTimeout(() => {
                    this.close();
                    if (this.onSuccess) this.onSuccess(result);
                }, 4000); // Longer delay to show fields

            } else {
                // Show error with missing fields
                const missing = result.combined_analysis?.missing_fields || [];
                const flags = result.combined_analysis?.fraud_flags || [];

                feedback.innerHTML = `
                    <div style="text-align: left; max-width: 500px;">
                        <div style="text-align: center; margin-bottom: 15px;">
                            <span style="font-size: 32px;">❌</span>
                            <h3 style="margin: 10px 0; color: white;">Verification Failed</h3>
                        </div>

                        ${missing.length > 0 ? `
                            <div style="background: rgba(255,255,255,0.2); padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                                <strong>Missing Fields:</strong>
                                <ul style="margin: 10px 0; padding-left: 20px;">
                                    ${missing.map(field => `<li>${field.replace('_', ' ')}</li>`).join('')}
                                </ul>
                            </div>
                        ` : ''}

                        ${flags.length > 0 ? `
                            <div style="background: rgba(255,255,255,0.2); padding: 15px; border-radius: 8px;">
                                <strong>Issues:</strong>
                                <ul style="margin: 10px 0; padding-left: 20px;">
                                    ${flags.map(flag => `<li>${flag}</li>`).join('')}
                                </ul>
                            </div>
                        ` : ''}

                        <div style="margin-top: 15px; text-align: center;">
                            <p style="font-size: 14px;">Please try scanning again with better lighting and positioning.</p>
                        </div>
                    </div>
                `;
                feedback.style.background = 'rgba(239, 68, 68, 0.95)';

                // Allow retry after 2 seconds
                setTimeout(() => {
                    const retryBtn = document.createElement('button');
                    retryBtn.textContent = '🔄 Scan Again';
                    retryBtn.style.cssText = 'padding: 12px 24px; background: white; color: #ef4444; border: none; border-radius: 8px; font-weight: 600; cursor: pointer; margin-top: 15px;';
                    retryBtn.onclick = () => {
                        feedback.style.display = 'none';
                        this.scanner.reset();
                        document.getElementById('step-front').classList.remove('completed');
                        document.getElementById('step-front').classList.add('active');
                        document.getElementById('step-back').classList.remove('completed', 'active');
                        document.getElementById('step-verify').classList.remove('active');
                        document.getElementById('front-preview').style.display = 'none';
                        document.getElementById('scanner-instructions').style.display = 'block';
                    };
                    feedback.appendChild(retryBtn);
                }, 2000);
            }
        } catch (error) {
            console.error('❌ Verification failed:', error);
            feedback.innerHTML = `
                <div style="text-align: center;">
                    <span style="font-size: 32px;">⚠️</span>
                    <h3 style="margin: 10px 0; color: white;">Processing Error</h3>
                    <p style="font-size: 14px; margin-top: 10px;">${error.message}</p>
                </div>
            `;
            feedback.style.background = 'rgba(239, 68, 68, 0.95)';
        }
    }
    
    /**
     * Verify both sides with backend.
     */
    async verifyBothSides(images) {
        console.log('🔍 Verifying card with backend...');
        
        // Convert base64 to blob for both sides
        const frontBlob = await this.base64ToBlob(images.front);
        const backBlob = await this.base64ToBlob(images.back);
        
        // Create form data
        const formData = new FormData();
        formData.append('card_front', frontBlob, 'card_front.jpg');
        formData.append('card_back', backBlob, 'card_back.jpg');
        formData.append('user_uuid', this.userUUID);
        formData.append('demo_mode', 'true');  // Always approve for demo
        
        // Call backend API
        const response = await fetch('/api/futc/payment/verify-card-scan', {
            method: 'POST',
            body: formData
        });

        // Parse JSON response (402 also returns valid JSON with verification result)
        const result = await response.json();
        console.log('✅ Verification result:', result);

        // Handle server errors (500, etc.) but not 402 (verification failed but valid response)
        if (!response.ok && response.status !== 402) {
            throw new Error(result.message || `HTTP ${response.status}: ${response.statusText}`);
        }

        return result;
    }
    
    /**
     * Convert base64 to blob.
     */
    async base64ToBlob(base64String) {
        const response = await fetch(base64String);
        return await response.blob();
    }
    
    /**
     * Close and cleanup.
     */
    close() {
        console.log('🚪 Closing scanner modal');
        
        if (this.scanner) {
            this.scanner.stopCamera();
            this.scanner = null;
        }
        
        const modal = document.getElementById('futc-scanner-modal');
        if (modal) {
            modal.remove();
        }
        
        // Restore checkout modal
        const checkoutModal = document.querySelector('.futc-modal-overlay');
        if (checkoutModal) {
            // Restore original display value
            const originalDisplay = this.originalCheckoutDisplay || 'flex';
            checkoutModal.style.removeProperty('display');
            checkoutModal.style.removeProperty('visibility');
            checkoutModal.style.removeProperty('opacity');
            checkoutModal.style.removeProperty('z-index');
            checkoutModal.style.display = originalDisplay;
            console.log('✅ Checkout modal restored with display:', originalDisplay);
        }
        
        // Remove body class
        document.body.classList.remove('scanner-active');
    }
}

// Make available globally
window.CardScannerModal = CardScannerModal;
console.log('✅ CardScannerModal loaded');

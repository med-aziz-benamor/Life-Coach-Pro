/**
 * FUTC Client - Frontend JavaScript SDK
 * =====================================
 * Client-side library for integrating with First-Use Trust Credits system.
 * 
 * Features:
 * - Browser fingerprinting
 * - Credit tracking and display
 * - Automatic credit consumption before premium features
 * - Adaptive checkout modal
 * - Trust level visualization
 * 
 * Usage:
 * ```javascript
 * const futc = new FUTCClient();
 * await futc.initialize();
 * 
 * // Before calling a premium feature:
 * const approved = await futc.consumeCredits('ChatbotQuerySimple');
 * if (approved) {
 *     // Execute feature
 * }
 * ```
 */

class FUTCClient {
    constructor(options = {}) {
        this.apiBase = options.apiBase || '/api/futc';
        this.userUUID = null;
        this.creditBalance = 0;
        this.trustScore = 50;
        this.trustLevel = 'MEDIUM';
        this.isInitialized = false;
        
        // UI element IDs (customizable)
        this.elements = {
            creditMeter: options.creditMeterId || 'credit-meter',
            creditBalance: options.creditBalanceId || 'credit-balance',
            creditFill: options.creditFillId || 'credit-fill',
            trustIndicator: options.trustIndicatorId || 'trust-indicator',
            checkoutModal: options.checkoutModalId || 'checkout-modal'
        };
        
        // Event callbacks
        this.callbacks = {
            onCreditChange: options.onCreditChange || null,
            onTrustChange: options.onTrustChange || null,
            onCheckout: options.onCheckout || null
        };
    }
    
    /**
     * Initialize FUTC client and create user identity.
     */
    async initialize() {
        try {
            // Check if user UUID is stored in localStorage
            const storedUUID = localStorage.getItem('futc_user_uuid');
            
            if (storedUUID) {
                // Validate stored UUID by fetching status
                const status = await this.getUserStatus(storedUUID);
                if (status.success) {
                    this.userUUID = storedUUID;
                    this.updateFromStatus(status.user);
                    console.log('✅ FUTC: Returning user loaded', this.userUUID);
                    this.isInitialized = true;
                    return true;
                }
            }
            
            // Create new identity
            const fingerprint = await this.generateFingerprint();
            const response = await fetch(`${this.apiBase}/init`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ fingerprint })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.userUUID = data.user_uuid;
                this.creditBalance = data.credit_balance;
                this.trustScore = data.trust_score;
                this.trustLevel = data.trust_level;
                
                // Store UUID in localStorage
                localStorage.setItem('futc_user_uuid', this.userUUID);
                
                console.log(`✅ FUTC: ${data.is_new_user ? 'New' : 'Returning'} user initialized`, this.userUUID);
                console.log(`   Credits: ${this.creditBalance} | Trust: ${this.trustScore} (${this.trustLevel})`);
                
                this.updateUI();
                this.isInitialized = true;
                return true;
            } else {
                console.error('❌ FUTC: Initialization failed', data);
                return false;
            }
        } catch (error) {
            console.error('❌ FUTC: Initialization error', error);
            return false;
        }
    }
    
    /**
     * Generate browser fingerprint for anonymous identity.
     */
    async generateFingerprint() {
        const fingerprint = {
            user_agent: navigator.userAgent,
            language: navigator.language,
            languages: navigator.languages,
            platform: navigator.platform,
            screen_resolution: `${screen.width}x${screen.height}`,
            screen_color_depth: screen.colorDepth,
            timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
            timezone_offset: new Date().getTimezoneOffset(),
            hardware_concurrency: navigator.hardwareConcurrency || null,
            device_memory: navigator.deviceMemory || null,
            cookie_enabled: navigator.cookieEnabled,
            do_not_track: navigator.doNotTrack,
            plugins: Array.from(navigator.plugins || []).map(p => p.name),
            timestamp: Date.now()
        };
        
        // Add canvas fingerprint
        try {
            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            ctx.textBaseline = 'top';
            ctx.font = '14px Arial';
            ctx.fillText('FUTC Fingerprint', 2, 2);
            fingerprint.canvas = canvas.toDataURL();
        } catch (e) {
            console.warn('Canvas fingerprinting failed:', e);
        }
        
        return fingerprint;
    }
    
    /**
     * Consume credits for a premium action.
     * Returns true if approved, false if insufficient credits.
     */
    async consumeCredits(actionType, metadata = {}) {
        if (!this.isInitialized) {
            console.error('❌ FUTC: Client not initialized. Call initialize() first.');
            return false;
        }
        
        try {
            const response = await fetch(`${this.apiBase}/consume`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    user_uuid: this.userUUID,
                    action_type: actionType,
                    metadata: metadata
                })
            });
            
            const data = await response.json();
            
            if (data.approved) {
                // Update local state
                this.creditBalance = data.balance;
                this.trustLevel = data.trust_level;
                if (data.trust_score) {
                    this.trustScore = data.trust_score;
                }
                
                this.updateUI();
                
                // Trigger callback
                if (this.callbacks.onCreditChange) {
                    this.callbacks.onCreditChange(this.creditBalance, data.consumed);
                }
                
                console.log(`💳 FUTC: Credits consumed | -${data.consumed} | Balance: ${this.creditBalance}`);
                return true;
            } else {
                // Insufficient credits - trigger checkout
                console.warn('⚠️ FUTC: Insufficient credits', data);
                
                if (response.status === 402) {
                    await this.showCheckout();
                }
                
                return false;
            }
        } catch (error) {
            console.error('❌ FUTC: Error consuming credits', error);
            return false;
        }
    }
    
    /**
     * Get current user status.
     */
    async getUserStatus(userUUID = null) {
        const uuid = userUUID || this.userUUID;
        
        try {
            const response = await fetch(`${this.apiBase}/status/${uuid}`);
            const data = await response.json();
            return data;
        } catch (error) {
            console.error('❌ FUTC: Error fetching status', error);
            return { success: false };
        }
    }
    
    /**
     * Show adaptive checkout modal based on trust level.
     */
    async showCheckout() {
        try {
            // 🔒 CHECK VERIFICATION STATUS FIRST (One-time verification feature)
            const verificationStatus = await this.checkVerificationStatus();
            
            if (verificationStatus && verificationStatus.is_verified) {
                console.log('✅ FUTC: User already verified - Skipping verification steps');
                console.log(`   Verified on: ${verificationStatus.verification_date}`);
                
                // User already verified - show quick checkout (low friction)
                const response = await fetch(`${this.apiBase}/checkout`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ user_uuid: this.userUUID })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    const config = data.checkout;
                    
                    // Override friction level to low for verified users
                    config.friction_level = 'low';
                    config.message = '✅ Welcome back, verified customer! Your payment method is already verified.';
                    config.verified_customer = true;
                    config.verification_date = verificationStatus.verification_date;
                    config.verified_card_last4 = verificationStatus.verified_card_last4;
                    
                    console.log(`🛒 FUTC: Quick checkout | User verified`);
                    
                    // Trigger callback
                    if (this.callbacks.onCheckout) {
                        this.callbacks.onCheckout(config);
                    }
                    
                    // Show modal without verification steps
                    this.renderCheckoutModal(config);
                }
            } else {
                // First-time user or not verified - show normal flow
                console.log('🔒 FUTC: First-time verification required');
                
                const response = await fetch(`${this.apiBase}/checkout`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ user_uuid: this.userUUID })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    const config = data.checkout;
                    
                    console.log(`🛒 FUTC: Checkout triggered | Friction: ${config.friction_level}`);
                    
                    // Trigger callback
                    if (this.callbacks.onCheckout) {
                        this.callbacks.onCheckout(config);
                    }
                    
                    // Show modal with appropriate friction level
                    this.renderCheckoutModal(config);
                }
            }
        } catch (error) {
            console.error('❌ FUTC: Error showing checkout', error);
        }
    }
    
    /**
     * Check if user has already completed payment verification.
     * Returns verification status or null if API fails.
     */
    async checkVerificationStatus() {
        try {
            const response = await fetch(`${this.apiBase}/payment/verification-status/${this.userUUID}`);
            const data = await response.json();
            
            if (data.success) {
                return {
                    is_verified: data.is_verified,
                    face_verified: data.face_verified,
                    card_verified: data.card_verified,
                    verification_date: data.verification_date,
                    verified_card_last4: data.verified_card_last4
                };
            } else {
                console.warn('⚠️ FUTC: Verification status check failed, falling back to normal flow');
                return null;
            }
        } catch (error) {
            console.error('❌ FUTC: Error checking verification status', error);
            // On error, fall back to showing verification (safe default)
            return null;
        }
    }
    
    /**
     * Process payment (simulated).
     */
    async processPayment(creditsPurchased) {
        try {
            const response = await fetch(`${this.apiBase}/payment`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    user_uuid: this.userUUID,
                    credits_purchased: creditsPurchased,
                    payment_method: 'credit_card',
                    payment_token: 'tok_simulated_' + Date.now()
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                // Update local state
                this.creditBalance = data.new_balance;
                this.trustScore = data.new_trust_score;
                this.trustLevel = data.new_trust_level;
                
                this.updateUI();
                
                console.log(`✅ FUTC: Payment successful | +${creditsPurchased} credits | Balance: ${this.creditBalance}`);
                
                // Close checkout modal
                this.closeCheckoutModal();
                
                return true;
            } else {
                console.error('❌ FUTC: Payment failed', data);
                alert('Payment failed: ' + (data.reason || data.error));
                return false;
            }
        } catch (error) {
            console.error('❌ FUTC: Payment error', error);
            alert('Payment error: ' + error.message);
            return false;
        }
    }
    
    /**
     * Update all UI elements with current credit/trust state.
     */
    updateUI() {
        this.updateCreditDisplay();
        this.updateTrustIndicator();
        this.updateCreditBar();
    }

    /**
     * Update credit balance display with animations.
     */
    updateCreditDisplay() {
        const balanceEl = document.getElementById(this.elements.creditBalance);
        if (!balanceEl) return;
        
        const currentValue = parseInt(balanceEl.textContent) || 0;
        const newValue = this.creditBalance;
        
        // Animate number change
        if (currentValue !== newValue) {
            this.animateValue(balanceEl, currentValue, newValue, 500);
        }
    }

    /**
     * Animate number from start to end.
     */
    animateValue(element, start, end, duration) {
        const startTime = performance.now();
        const difference = end - start;
        
        const step = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function (easeOutCubic)
            const easeProgress = 1 - Math.pow(1 - progress, 3);
            
            const current = Math.round(start + (difference * easeProgress));
            element.textContent = current;
            
            if (progress < 1) {
                requestAnimationFrame(step);
            }
        };
        
        requestAnimationFrame(step);
    }

    /**
     * Update credit bar fill with color coding.
     */
    updateCreditBar() {
        const fillEl = document.getElementById(this.elements.creditFill);
        if (!fillEl) return;
        
        // Calculate percentage (assuming 50 is full)
        const maxCredits = 50;
        const percentage = Math.min(100, (this.creditBalance / maxCredits) * 100);
        
        // Update width
        fillEl.style.width = percentage + '%';
        
        // Update color based on level
        fillEl.className = 'futc-credit-fill';
        if (percentage > 50) {
            fillEl.classList.add('high');
        } else if (percentage > 20) {
            fillEl.classList.add('medium');
        } else {
            fillEl.classList.add('low');
            
            // Show warning for low credits
            if (percentage <= 20 && percentage > 0) {
                this.showLowCreditNotification();
            }
        }
    }

    /**
     * Update trust indicator.
     */
    updateTrustIndicator() {
        const trustEl = document.getElementById(this.elements.trustIndicator);
        if (!trustEl) return;
        
        // Color based on trust level
        const colors = {
            'HIGH': '#22c55e',
            'MEDIUM': '#f59e0b',
            'LOW': '#ef4444'
        };
        
        trustEl.style.backgroundColor = colors[this.trustLevel] || '#9ca3af';
        trustEl.title = `Trust: ${this.trustLevel} (${this.trustScore.toFixed(1)}/100)`;
        
        // Add pulse animation for changes
        trustEl.style.animation = 'none';
        setTimeout(() => {
            trustEl.style.animation = 'pulse-trust 2s ease-in-out infinite';
        }, 10);
    }

    /**
     * Show low credit notification.
     */
    showLowCreditNotification() {
        // Don't spam notifications
        if (this.lastNotificationTime && 
            Date.now() - this.lastNotificationTime < 30000) {
            return;
        }
        
        this.lastNotificationTime = Date.now();
        
        // Create notification
        const notification = document.createElement('div');
        notification.className = 'futc-notification warning';
        notification.innerHTML = `
            <div class="futc-notification-content">
                <span class="futc-notification-icon">⚠️</span>
                <div>
                    <strong>Low Credits!</strong>
                    <p>You have ${this.creditBalance} credits remaining</p>
                </div>
                <button onclick="this.parentElement.parentElement.remove()" class="futc-notification-close">
                    ×
                </button>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentNode) {
                notification.style.animation = 'slideOut 0.3s ease';
                setTimeout(() => notification.remove(), 300);
            }
        }, 5000);
    }
    
    /**
     * Update client state from user status data.
     */
    updateFromStatus(userData) {
        this.creditBalance = userData.credit_balance;
        this.trustScore = userData.trust_score;
        this.trustLevel = userData.trust_level;
        this.updateUI();
    }
    
    /**
     * Render checkout modal based on configuration.
     * Enhanced with advanced verification for medium/high friction levels.
     */
    renderCheckoutModal(config) {
        const modalHTML = `
            <div id="${this.elements.checkoutModal}" class="futc-modal">
                <div class="futc-modal-content">
                    <span class="futc-modal-close" onclick="futc.closeCheckoutModal()">&times;</span>
                    
                    <h2>🎯 Continue Your Fitness Journey</h2>
                    <p class="futc-checkout-message">${config.message}</p>
                    
                    ${config.verified_customer ? `
                        <div class="futc-verified-badge" style="
                            background: linear-gradient(135deg, #10b981, #059669);
                            color: white;
                            padding: 15px 20px;
                            border-radius: 12px;
                            margin: 20px 0;
                            display: flex;
                            align-items: center;
                            gap: 12px;
                            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
                        ">
                            <span style="font-size: 28px;">✅</span>
                            <div style="flex: 1;">
                                <div style="font-weight: 600; font-size: 16px;">Verified Customer</div>
                                <div style="font-size: 14px; opacity: 0.9; margin-top: 4px;">
                                    Payment method verified on ${config.verification_date ? new Date(config.verification_date).toLocaleDateString() : 'previous visit'}
                                    ${config.verified_card_last4 ? ` | Card ending in ${config.verified_card_last4}` : ''}
                                </div>
                            </div>
                        </div>
                    ` : `
                        <div class="futc-trust-badge">
                            <div class="futc-trust-level ${config.friction_level}">
                                ${this.getTrustIcon(config.user_info.trust_level)} Trust Level: ${config.user_info.trust_level}
                            </div>
                        </div>
                    `}
                    
                    ${config.friction_level === 'medium' || config.friction_level === 'high' ? `
                        <div class="futc-verification-required">
                            <p>
                                🔒 Additional Verification Required
                            </p>
                            <p>
                                ${config.friction_level === 'high' 
                                    ? 'Face verification and card verification required for security.' 
                                    : 'Face verification required to proceed with your purchase.'}
                            </p>
                        </div>
                        
                        <div class="futc-verification-steps">
                            ${config.friction_level === 'medium' || config.friction_level === 'high' ? `
                                <div class="futc-step-header">
                                    <span class="futc-step-number">1</span>
                                    <h3 class="futc-step-title">Face Verification</h3>
                                </div>
                                <button id="futc-face-verify-btn" class="futc-btn futc-btn-primary">
                                    <span>👤</span>
                                    <span>Verify Your Identity</span>
                                </button>
                                <div id="futc-face-status" style="display: none;"></div>
                            ` : ''}
                            
                            ${config.friction_level === 'high' ? `
                                <div class="futc-step-header" style="margin-top: 30px;">
                                    <span class="futc-step-number">2</span>
                                    <h3 class="futc-step-title">Card Verification</h3>
                                </div>
                                <p style="font-size: 14px; color: #6b7280; margin-bottom: 12px;">
                                    Choose your preferred verification method:
                                </p>
                                <div style="display: flex; gap: 10px; width: 100%;">
                                    <button id="futc-card-scan-btn" class="futc-btn futc-btn-primary" style="flex: 1;" disabled>
                                        <span>📸</span>
                                        <span>Scan Card</span>
                                    </button>
                                    <button id="futc-card-upload-btn" class="futc-btn futc-btn-primary" style="flex: 1;" disabled>
                                        <span>📁</span>
                                        <span>Upload Image</span>
                                    </button>
                                </div>
                                <div id="futc-card-status" style="display: none;"></div>
                            ` : ''}
                        </div>
                    ` : ''}
                    
                    <div class="futc-credit-packages" id="credit-packages-section" style="${config.friction_level === 'high' ? 'opacity: 0.5; pointer-events: none;' : ''}">
                        <div class="futc-step-header">
                            <span class="futc-step-number">${config.friction_level === 'high' ? '3' : config.friction_level === 'medium' ? '2' : '1'}</span>
                            <h3 class="futc-step-title">Select Credit Package</h3>
                        </div>
                        
                        <div class="futc-packages-grid">
                            ${config.credit_packages.map(pkg => `
                                <div class="futc-package ${pkg.recommended ? 'recommended' : ''}">
                                    ${pkg.recommended ? '<span class="futc-badge">⭐ Recommended</span>' : ''}
                                    <h3>${pkg.credits} Credits</h3>
                                    <div class="futc-price">$${pkg.price_usd}</div>
                                    <button onclick="futc.processPayment(${pkg.credits})" class="futc-payment-btn">
                                        Purchase Now
                                    </button>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Remove existing modal
        const existing = document.getElementById(this.elements.checkoutModal);
        if (existing) {
            existing.remove();
        }
        
        // Add new modal
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        
        // Setup verification flows if required
        if (config.friction_level === 'medium' || config.friction_level === 'high') {
            this.setupVerificationFlows(config.friction_level);
        }
    }
    
    /**
     * Helper method for trust level icons.
     */
    getTrustIcon(trustLevel) {
        const icons = {
            'HIGH': '🟢',
            'MEDIUM': '🟡',
            'LOW': '🔴'
        };
        return icons[trustLevel] || '⚪';
    }
    
    /**
     * Setup verification flows based on friction level.
     */
    setupVerificationFlows(frictionLevel) {
        console.log('🔧 [FUTC] Setting up verification flows, friction level:', frictionLevel);
        
        const faceBtn = document.getElementById('futc-face-verify-btn');
        const faceStatus = document.getElementById('futc-face-status');
        const cardScanBtn = document.getElementById('futc-card-scan-btn');
        const cardUploadBtn = document.getElementById('futc-card-upload-btn');
        const cardStatus = document.getElementById('futc-card-status');

        console.log('🔧 [FUTC] Found elements:', {
            faceBtn: !!faceBtn,
            faceStatus: !!faceStatus,
            cardScanBtn: !!cardScanBtn,
            cardUploadBtn: !!cardUploadBtn,
            cardStatus: !!cardStatus
        });
        
        let faceVerified = false;
        let cardVerified = false;
        
        // Face verification
        if (faceBtn) {
            faceBtn.onclick = async () => {
                // Show loading state
                const originalText = faceBtn.innerHTML;
                faceBtn.disabled = true;
                faceBtn.innerHTML = `
                    <div class="futc-spinner"></div>
                    <span>Starting camera...</span>
                `;
                
                const faceModule = new FaceVerificationModule();
                
                // Re-enable button after modal opens
                setTimeout(() => {
                    faceBtn.disabled = false;
                    faceBtn.innerHTML = originalText;
                }, 1000);
                
                faceModule.showModal(
                    this.userUUID,
                    (result) => {
                        // Success
                        faceVerified = true;
                        faceBtn.disabled = true;
                        faceBtn.innerHTML = '<span>✅</span><span>Face Verified</span>';
                        faceBtn.style.background = 'linear-gradient(135deg, #10b981, #059669)';
                        
                        faceStatus.style.display = 'flex';
                        faceStatus.className = 'futc-verification-status success';
                        faceStatus.innerHTML = `
                            <span style="font-size: 24px;">✅</span>
                            <div>
                                <strong>Face Verified Successfully!</strong>
                                <div style="font-size: 14px; opacity: 0.8; margin-top: 4px;">
                                    Confidence: ${Math.round(result.confidence_score)}% | You're all set!
                                </div>
                            </div>
                        `;
                        
                        console.log('✅ [FUTC] Face verified! Friction level:', frictionLevel);

                        // Enable card verification for high friction
                        if (frictionLevel === 'high') {
                            console.log('🔓 [FUTC] Enabling card verification buttons');
                            // Enable both scan and upload buttons
                            if (cardScanBtn) {
                                cardScanBtn.disabled = false;
                                cardScanBtn.style.opacity = '1';
                            }
                            if (cardUploadBtn) {
                                cardUploadBtn.disabled = false;
                                cardUploadBtn.style.opacity = '1';
                            }
                        } else {
                            // Medium friction: enable payment immediately
                            console.log('✅ [FUTC] Medium friction - enabling payment directly');
                            this.enablePayment();
                        }
                    },
                    () => {
                        // Cancel
                        faceStatus.style.display = 'flex';
                        faceStatus.className = 'futc-verification-status error';
                        faceStatus.innerHTML = `
                            <span style="font-size: 24px;">❌</span>
                            <div>
                                <strong>Verification Cancelled</strong>
                                <div style="font-size: 14px; opacity: 0.8; margin-top: 4px;">
                                    Please try again to proceed
                                </div>
                            </div>
                        `;
                    }
                );
            };
        }
        
        // Shared card verification success/cancel handlers
        const onCardSuccess = (result) => {
            cardVerified = true;
            cardStatus.style.display = 'flex';
            cardStatus.className = 'futc-verification-status success';
            cardStatus.innerHTML = `
                <span style="font-size: 24px;">✅</span>
                <div>
                    <strong>Card Verified!</strong>
                    <div style="font-size: 14px; opacity: 0.8; margin-top: 4px;">
                        ${result.combined_analysis ?
                            `Both sides captured | Risk: ${result.combined_analysis?.risk_level || 'N/A'}` :
                            `Risk: ${result.risk_level || 'N/A'}`
                        }
                    </div>
                </div>
            `;

            // Disable both buttons and show verified state
            if (cardScanBtn) {
                cardScanBtn.disabled = true;
                cardScanBtn.innerHTML = '<span>✅</span><span>Verified</span>';
                cardScanBtn.style.background = 'linear-gradient(135deg, #10b981, #059669)';
            }
            if (cardUploadBtn) {
                cardUploadBtn.disabled = true;
                cardUploadBtn.innerHTML = '<span>✅</span><span>Verified</span>';
                cardUploadBtn.style.background = 'linear-gradient(135deg, #10b981, #059669)';
            }

            // Enable payment after both verifications
            if (faceVerified && cardVerified) {
                this.enablePayment();
            }
        };

        const onCardCancel = () => {
            cardStatus.style.display = 'flex';
            cardStatus.className = 'futc-verification-status error';
            cardStatus.innerHTML = `
                <span style="font-size: 24px;">❌</span>
                <div>
                    <strong>Verification Cancelled</strong>
                    <div style="font-size: 14px; opacity: 0.8; margin-top: 4px;">
                        Please try again to continue
                    </div>
                </div>
            `;
        };

        // Card SCAN button (camera-based)
        if (cardScanBtn) {
            cardScanBtn.addEventListener('click', () => {
                console.log('📸 [FUTC] Opening card scanner (camera)...');
                const cardScanner = new window.CardScannerModal();
                cardScanner.show(this.userUUID, onCardSuccess, onCardCancel);
            });
        }

        // Card UPLOAD button (file-based fallback)
        if (cardUploadBtn) {
            cardUploadBtn.addEventListener('click', () => {
                console.log('📁 [FUTC] Opening card upload (file)...');
                const cardUpload = new window.CardUploadModule();
                cardUpload.showModal(this.userUUID, onCardSuccess, onCardCancel);
            });
        }
    }
    
    /**
     * Enable payment section after successful verification.
     */
    enablePayment() {
        const packagesSection = document.getElementById('credit-packages-section');
        if (packagesSection) {
            // Smooth transition
            packagesSection.style.transition = 'all 0.5s ease';
            packagesSection.style.opacity = '1';
            packagesSection.style.pointerEvents = 'auto';
        }
        
        // Show animated success message
        const modal = document.querySelector('.futc-modal-content');
        if (modal) {
            const successMsg = document.createElement('div');
            successMsg.className = 'futc-success-message';
            successMsg.innerHTML = `
                <span style="font-size: 32px;">🎉</span>
                <div>
                    <strong>All Verifications Complete!</strong>
                    <div style="font-size: 14px; opacity: 0.9; margin-top: 4px;">
                        You can now securely purchase credits
                    </div>
                </div>
            `;
            
            const packagesSection = document.getElementById('credit-packages-section');
            if (packagesSection && packagesSection.parentNode) {
                packagesSection.parentNode.insertBefore(successMsg, packagesSection);
            }
            
            // Scroll to packages
            setTimeout(() => {
                packagesSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }, 300);
        }
    }
    
    /**
     * Add credits (for demo/testing).
     */
    addCredits(amount) {
        this.creditBalance += amount;
        this.updateUI();
        console.log(`➕ Added ${amount} credits. New balance: ${this.creditBalance}`);
    }

    /**
     * Show credit history.
     */
    async showCreditHistory() {
        const status = await this.getUserStatus();
        
        if (status.success && status.recent_transactions) {
            console.table(status.recent_transactions);
            return status.recent_transactions;
        }
        
        return [];
    }

    /**
     * Toggle credit meter collapsed state.
     */
    toggleCreditMeter() {
        const meter = document.getElementById(this.elements.creditMeter);
        if (meter) {
            meter.classList.toggle('collapsed');
        }
    }

    /**
     * Close checkout modal.
     */
    closeCheckoutModal() {
        const modal = document.getElementById(this.elements.checkoutModal);
        if (modal) {
            modal.remove();
        }
    }
}

// Export for module usage
if (typeof module !== 'undefined' && module.exports) {
    module.exports = FUTCClient;
}

// Make available globally
if (typeof window !== 'undefined') {
    window.FUTCClient = FUTCClient;
}

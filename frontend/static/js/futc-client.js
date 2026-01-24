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
        } catch (error) {
            console.error('❌ FUTC: Error showing checkout', error);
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
     * Update UI elements with current credit/trust state.
     */
    updateUI() {
        // Update credit balance
        const balanceEl = document.getElementById(this.elements.creditBalance);
        if (balanceEl) {
            balanceEl.textContent = this.creditBalance;
        }
        
        // Update credit fill bar
        const fillEl = document.getElementById(this.elements.creditFill);
        if (fillEl) {
            const percentage = Math.min(100, (this.creditBalance / 50) * 100);
            fillEl.style.width = percentage + '%';
            
            // Change color based on level
            if (percentage > 50) {
                fillEl.style.backgroundColor = '#10b981'; // Green
            } else if (percentage > 20) {
                fillEl.style.backgroundColor = '#f59e0b'; // Orange
            } else {
                fillEl.style.backgroundColor = '#ef4444'; // Red
            }
        }
        
        // Update trust indicator
        const trustEl = document.getElementById(this.elements.trustIndicator);
        if (trustEl) {
            const colors = {
                'HIGH': '#10b981',
                'MEDIUM': '#f59e0b',
                'LOW': '#ef4444'
            };
            trustEl.style.backgroundColor = colors[this.trustLevel];
            trustEl.title = `Trust: ${this.trustLevel} (${this.trustScore.toFixed(1)})`;
        }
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
     */
    renderCheckoutModal(config) {
        const modalHTML = `
            <div id="${this.elements.checkoutModal}" class="futc-modal">
                <div class="futc-modal-content">
                    <span class="futc-modal-close" onclick="futc.closeCheckoutModal()">&times;</span>
                    
                    <h2>Continue Your Journey</h2>
                    <p class="futc-checkout-message">${config.message}</p>
                    
                    <div class="futc-trust-badge">
                        <div class="futc-trust-level ${config.friction_level}">
                            Trust Level: ${config.user_info.trust_level}
                        </div>
                    </div>
                    
                    <div class="futc-credit-packages">
                        ${config.credit_packages.map(pkg => `
                            <div class="futc-package ${pkg.recommended ? 'recommended' : ''}">
                                <h3>${pkg.credits} Credits</h3>
                                <p class="futc-price">$${pkg.price_usd}</p>
                                ${pkg.recommended ? '<span class="futc-badge">Recommended</span>' : ''}
                                <button onclick="futc.processPayment(${pkg.credits})">
                                    Purchase
                                </button>
                            </div>
                        `).join('')}
                    </div>
                    
                    ${config.verification_required ? `
                        <div class="futc-verification">
                            <p>⚠️ ${config.verification_type} verification required</p>
                        </div>
                    ` : ''}
                    
                    ${config.captcha_required ? `
                        <div class="futc-captcha">
                            <p>🔒 CAPTCHA verification required</p>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
        
        // Remove existing modal if present
        const existing = document.getElementById(this.elements.checkoutModal);
        if (existing) {
            existing.remove();
        }
        
        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', modalHTML);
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

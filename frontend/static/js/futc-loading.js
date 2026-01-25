/**
 * FUTC Loading & Transition Manager
 * ==================================
 * Handles loading states and smooth transitions.
 */

class FUTCLoadingManager {
    constructor() {
        this.loadingEl = null;
        this.isLoading = false;
    }
    
    /**
     * Show loading screen.
     */
    show(message = 'Loading...') {
        if (this.isLoading) return;
        
        this.isLoading = true;
        
        const loadingHTML = `
            <div id="futc-loading-screen" class="futc-loading-screen">
                <div class="futc-loading-content">
                    <div class="futc-loading-spinner"></div>
                    <p class="futc-loading-message">${message}</p>
                </div>
            </div>
        `;
        
        document.body.insertAdjacentHTML('beforeend', loadingHTML);
        this.loadingEl = document.getElementById('futc-loading-screen');
    }
    
    /**
     * Hide loading screen.
     */
    hide() {
        if (!this.isLoading || !this.loadingEl) return;
        
        this.loadingEl.style.animation = 'fadeOut 0.3s ease';
        
        setTimeout(() => {
            if (this.loadingEl && this.loadingEl.parentNode) {
                this.loadingEl.remove();
            }
            this.isLoading = false;
            this.loadingEl = null;
        }, 300);
    }
    
    /**
     * Update loading message.
     */
    updateMessage(message) {
        if (!this.loadingEl) return;
        
        const messageEl = this.loadingEl.querySelector('.futc-loading-message');
        if (messageEl) {
            messageEl.textContent = message;
        }
    }
    
    /**
     * Show action feedback (success/error).
     */
    showFeedback(type, message, duration = 3000) {
        const icons = {
            'success': '✅',
            'error': '❌',
            'warning': '⚠️',
            'info': 'ℹ️'
        };
        
        const feedbackHTML = `
            <div class="futc-feedback ${type}">
                <span class="futc-feedback-icon">${icons[type] || 'ℹ️'}</span>
                <span class="futc-feedback-message">${message}</span>
            </div>
        `;
        
        const existing = document.querySelector('.futc-feedback');
        if (existing) {
            existing.remove();
        }
        
        document.body.insertAdjacentHTML('beforeend', feedbackHTML);
        const feedbackEl = document.querySelector('.futc-feedback');
        
        setTimeout(() => {
            feedbackEl.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => feedbackEl.remove(), 300);
        }, duration);
    }
    
    /**
     * Wrap async function with loading.
     */
    async withLoading(asyncFn, message = 'Processing...') {
        this.show(message);
        
        try {
            const result = await asyncFn();
            this.hide();
            return result;
        } catch (error) {
            this.hide();
            this.showFeedback('error', error.message || 'An error occurred');
            throw error;
        }
    }
}

// Create global instance
window.futcLoading = new FUTCLoadingManager();

// Add CSS for loading screen
const loadingStyles = document.createElement('style');
loadingStyles.textContent = `
    .futc-loading-screen {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.8);
        backdrop-filter: blur(8px);
        display: flex;
        align-items: center;
        justify-content: center;
        z-index: 99999;
        animation: fadeIn 0.3s ease;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; }
        to { opacity: 1; }
    }
    
    @keyframes fadeOut {
        from { opacity: 1; }
        to { opacity: 0; }
    }
    
    .futc-loading-content {
        text-align: center;
    }
    
    .futc-loading-spinner {
        width: 60px;
        height: 60px;
        border: 4px solid rgba(255, 255, 255, 0.2);
        border-top-color: #3b82f6;
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
        margin: 0 auto 20px;
    }
    
    @keyframes spin {
        to { transform: rotate(360deg); }
    }
    
    .futc-loading-message {
        color: white;
        font-size: 18px;
        font-weight: 500;
        margin: 0;
    }
    
    .futc-feedback {
        position: fixed;
        top: 80px;
        right: 20px;
        background: white;
        padding: 16px 24px;
        border-radius: 12px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
        display: flex;
        align-items: center;
        gap: 12px;
        z-index: 100000;
        animation: slideIn 0.3s ease;
        border-left: 4px solid;
    }
    
    .futc-feedback.success { border-color: #22c55e; }
    .futc-feedback.error { border-color: #ef4444; }
    .futc-feedback.warning { border-color: #f59e0b; }
    .futc-feedback.info { border-color: #3b82f6; }
    
    .futc-feedback-icon {
        font-size: 24px;
    }
    
    .futc-feedback-message {
        font-size: 14px;
        font-weight: 500;
        color: #1f2937;
    }
    
    @media (max-width: 768px) {
        .futc-feedback {
            top: 60px;
            right: 10px;
            left: 10px;
        }
    }
`;
document.head.appendChild(loadingStyles);

/**
 * FUTC Card Upload & Verification Module
 * =======================================
 * Handles card image upload and RAG-based verification.
 * 
 * FIXED VERSION with enhanced error handling and debugging
 */

class CardUploadModule {
    constructor() {
        this.selectedFile = null;
        this.isVerifying = false;
        console.log('💳 CardUploadModule initialized');
    }
    
    /**
     * Initialize card upload area with proper event handlers.
     */
    initUploadArea(uploadAreaId, fileInputId, previewId) {
        console.log('🔧 Initializing upload area...', { uploadAreaId, fileInputId, previewId });
        
        const uploadArea = document.getElementById(uploadAreaId);
        const fileInput = document.getElementById(fileInputId);
        const preview = document.getElementById(previewId);
        
        // Validate elements exist
        if (!uploadArea) {
            console.error('❌ Upload area not found:', uploadAreaId);
            return false;
        }
        if (!fileInput) {
            console.error('❌ File input not found:', fileInputId);
            return false;
        }
        if (!preview) {
            console.error('❌ Preview area not found:', previewId);
            return false;
        }
        
        console.log('✅ All upload elements found');
        
        // Click to select file - DON'T use preventDefault to allow file picker
        uploadArea.onclick = (e) => {
            console.log('👆 Upload area clicked');
            // Don't preventDefault - it blocks the file picker!
            
            console.log('📂 About to trigger file input click...');
            console.log('📂 File input element:', fileInput);
            console.log('📂 File input display style:', window.getComputedStyle(fileInput).display);
            console.log('📂 File input visibility:', window.getComputedStyle(fileInput).visibility);
            console.log('📂 File input opacity:', window.getComputedStyle(fileInput).opacity);
            
            // Use setTimeout to ensure user gesture is preserved
            setTimeout(() => {
                try {
                    fileInput.click();
                    console.log('✅ File input click() executed');
                } catch (error) {
                    console.error('❌ Error calling click():', error);
                }
            }, 0);
        };
        
        // File selected via input
        fileInput.onchange = (e) => {
            console.log('📁 File input changed', e.target.files);
            const file = e.target.files[0];
            if (file) {
                console.log('📄 File selected:', file.name, file.size, file.type);
                this.handleFileSelect(file, preview);
            } else {
                console.warn('⚠️ No file selected');
            }
        };
        
        // Drag and drop handlers
        uploadArea.ondragover = (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.add('dragover');
            console.log('🎯 Drag over');
        };
        
        uploadArea.ondragleave = (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('dragover');
            console.log('🎯 Drag leave');
        };
        
        uploadArea.ondrop = (e) => {
            e.preventDefault();
            e.stopPropagation();
            uploadArea.classList.remove('dragover');
            
            console.log('🎯 File dropped', e.dataTransfer.files);
            
            const file = e.dataTransfer.files[0];
            if (file) {
                if (file.type.startsWith('image/')) {
                    console.log('✅ Valid image file:', file.name);
                    // Update file input
                    const dataTransfer = new DataTransfer();
                    dataTransfer.items.add(file);
                    fileInput.files = dataTransfer.files;
                    this.handleFileSelect(file, preview);
                } else {
                    console.error('❌ Invalid file type:', file.type);
                    alert('Please upload an image file (PNG, JPG, etc.)');
                }
            }
        };
        
        console.log('✅ Upload area initialized successfully');
        return true;
    }
    
    /**
     * Handle file selection and show preview.
     */
    handleFileSelect(file, previewElement) {
        console.log('🖼️ Handling file select...', file.name);
        
        this.selectedFile = file;
        
        // Validate file
        if (!file.type.startsWith('image/')) {
            console.error('❌ Not an image file:', file.type);
            alert('Please select an image file');
            return;
        }
        
        if (file.size > 10 * 1024 * 1024) { // 10MB limit
            console.error('❌ File too large:', file.size);
            alert('File size must be less than 10MB');
            return;
        }
        
        console.log('✅ File validation passed');
        
        // Show preview
        const reader = new FileReader();
        
        reader.onload = (e) => {
            console.log('✅ File read successfully, data length:', e.target.result.length);
            previewElement.innerHTML = `
                <img src="${e.target.result}" alt="Card preview" style="max-width: 100%; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.1);">
                <p style="margin-top: 10px; color: #6b7280; font-size: 14px;">
                    📄 ${file.name} (${(file.size / 1024).toFixed(1)} KB)
                </p>
            `;
            
            // Enable verify button
            const verifyBtn = document.getElementById('verify-card-btn');
            if (verifyBtn) {
                verifyBtn.disabled = false;
                console.log('✅ Verify button enabled');
            }
        };
        
        reader.onerror = (error) => {
            console.error('❌ Error reading file:', error);
            alert('Error reading file. Please try again.');
        };
        
        console.log('📖 Starting to read file...');
        reader.readAsDataURL(file);
    }
    
    /**
     * Verify card with backend RAG agent.
     */
    async verifyCard(userUUID) {
        console.log('🔍 Starting card verification for user:', userUUID);
        
        if (!this.selectedFile) {
            console.error('❌ No file selected');
            alert('Please select a card image first');
            return null;
        }
        
        if (this.isVerifying) {
            console.warn('⚠️ Verification already in progress');
            return null;
        }
        
        this.isVerifying = true;
        
        try {
            // Create form data
            const formData = new FormData();
            formData.append('card_image', this.selectedFile);
            formData.append('user_uuid', userUUID);
            
            console.log('📤 Sending request to /api/futc/payment/verify-card');
            console.log('   File:', this.selectedFile.name, this.selectedFile.size, 'bytes');
            console.log('   User UUID:', userUUID);
            
            // Call API
            const response = await fetch('/api/futc/payment/verify-card', {
                method: 'POST',
                body: formData
            });
            
            console.log('📥 Response status:', response.status);
            console.log('📥 Response headers:', [...response.headers.entries()]);
            
            // Check if response is JSON
            const contentType = response.headers.get('content-type');
            if (!contentType || !contentType.includes('application/json')) {
                console.error('❌ Response is not JSON:', contentType);
                const text = await response.text();
                console.error('Response body:', text);
                throw new Error('Server returned non-JSON response');
            }
            
            const result = await response.json();
            
            console.log('✅ Card verification result:', result);
            
            return result;
        } catch (error) {
            console.error('❌ Card verification error:', error);
            console.error('Error stack:', error.stack);
            return {
                success: false,
                approved: false,
                message: 'Verification failed: ' + error.message
            };
        } finally {
            this.isVerifying = false;
            console.log('🏁 Verification complete');
        }
    }
    
    /**
     * Show card upload modal.
     */
    showModal(userUUID, onSuccess, onCancel) {
        console.log('🎨 Showing card upload modal for user:', userUUID);
        
        const modalHTML = `
            <div id="futc-card-modal" class="futc-face-verification">
                <div class="futc-face-container" style="max-width: 700px;">
                    <div class="futc-face-header">
                        <h2>💳 Card Verification</h2>
                        <p>Upload a photo of your payment card for AI verification</p>
                    </div>
                    
                    <div class="futc-card-upload">
                        <input type="file" id="card-file-input" class="futc-file-input" accept="image/*">
                        <label for="card-file-input" id="upload-area" class="futc-upload-area">
                            <div class="futc-upload-icon">📸</div>
                            <p class="futc-upload-text"><strong>Click to upload</strong> or drag and drop</p>
                            <p class="futc-upload-text" style="font-size: 12px;">
                                PNG, JPG up to 10MB
                            </p>
                        </label>
                        
                        <div id="card-preview" class="futc-card-preview"></div>
                    </div>
                    
                    <div id="card-verification-result" style="display: none;"></div>
                    
                    <div class="futc-face-instructions" style="background: #fef3c7; border-left: 4px solid #f59e0b;">
                        <p><strong>⚠️ Demo Only - Do NOT use real card data</strong></p>
                        <p style="font-size: 12px;">Use test card image from: static/test_data/test_card.jpg</p>
                        <p style="font-size: 12px;">Or any image with text for OCR testing</p>
                    </div>
                    
                    <div class="futc-face-actions">
                        <button id="verify-card-btn" class="futc-btn futc-btn-primary" disabled>
                            Verify Card
                        </button>
                        <button id="cancel-card-btn" class="futc-btn futc-btn-secondary">
                            Cancel
                        </button>
                    </div>
                </div>
            </div>
        `;
        
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        console.log('✅ Modal HTML added to DOM');
        
        // Wait for DOM to be ready
        setTimeout(() => {
            // Initialize upload area
            const initialized = this.initUploadArea('upload-area', 'card-file-input', 'card-preview');
            
            if (!initialized) {
                console.error('❌ Failed to initialize upload area');
                alert('Error initializing upload area. Please check console.');
                return;
            }
            
            // Verify button handler
            const verifyBtn = document.getElementById('verify-card-btn');
            if (verifyBtn) {
                verifyBtn.onclick = async () => {
                    console.log('🔘 Verify button clicked');
                    
                    const resultDiv = document.getElementById('card-verification-result');
                    
                    verifyBtn.disabled = true;
                    verifyBtn.innerHTML = '<div class="futc-spinner"></div><span>Verifying...</span>';
                    
                    resultDiv.style.display = 'block';
                    resultDiv.innerHTML = `
                        <div class="futc-verification-status pending">
                            <div class="futc-spinner"></div>
                            <span>AI analyzing card image...</span>
                        </div>
                    `;
                    
                    const result = await this.verifyCard(userUUID);
                    
                    if (result && result.approved) {
                        resultDiv.innerHTML = `
                            <div class="futc-verification-result approved">
                                <div class="futc-result-header">
                                    <span class="futc-result-icon">✅</span>
                                    <span class="futc-result-title">Card Verified</span>
                                </div>
                                <p>${result.message}</p>
                                <div class="futc-result-details">
                                    <div class="futc-result-item">
                                        <span>Risk Score:</span>
                                        <span class="futc-risk-badge ${result.risk_level?.toLowerCase()}">${result.risk_score}/100</span>
                                    </div>
                                    <div class="futc-result-item">
                                        <span>Risk Level:</span>
                                        <span>${result.risk_level}</span>
                                    </div>
                                </div>
                            </div>
                        `;
                        
                        setTimeout(() => {
                            this.closeModal();
                            if (onSuccess) onSuccess(result);
                        }, 2000);
                    } else {
                        resultDiv.innerHTML = `
                            <div class="futc-verification-result rejected">
                                <div class="futc-result-header">
                                    <span class="futc-result-icon">❌</span>
                                    <span class="futc-result-title">Verification Failed</span>
                                </div>
                                <p>${result?.message || 'Card could not be verified'}</p>
                                ${result?.flags && result.flags.length > 0 ? `
                                    <div class="futc-result-details">
                                        <strong>Issues:</strong>
                                        <ul style="margin: 10px 0; padding-left: 20px;">
                                            ${result.flags.map(flag => `<li>${flag}</li>`).join('')}
                                        </ul>
                                    </div>
                                ` : ''}
                            </div>
                        `;
                        
                        verifyBtn.disabled = false;
                        verifyBtn.textContent = 'Try Again';
                    }
                };
            } else {
                console.error('❌ Verify button not found');
            }
            
            // Cancel button handler
            const cancelBtn = document.getElementById('cancel-card-btn');
            if (cancelBtn) {
                cancelBtn.onclick = () => {
                    console.log('🔘 Cancel button clicked');
                    this.closeModal();
                    if (onCancel) onCancel();
                };
            } else {
                console.error('❌ Cancel button not found');
            }
        }, 100); // Small delay to ensure DOM is ready
    }
    
    /**
     * Close modal and cleanup.
     */
    closeModal() {
        console.log('🚪 Closing card modal');
        const modal = document.getElementById('futc-card-modal');
        if (modal) {
            modal.remove();
            console.log('✅ Modal removed');
        }
        this.selectedFile = null;
    }
}

// Make available globally
if (typeof window !== 'undefined') {
    window.CardUploadModule = CardUploadModule;
    console.log('✅ CardUploadModule registered globally');
}

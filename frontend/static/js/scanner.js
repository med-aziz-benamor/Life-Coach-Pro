// Food Scanner functionality

let selectedFile = null;
let selectedImageData = null;

// Handle image selection
function handleImageSelect(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    // Validate file type
    if (!file.type.startsWith('image/')) {
        alert('Please select a valid image file');
        return;
    }
    
    // Validate file size (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
        alert('File size must be less than 10MB');
        return;
    }
    
    selectedFile = file;
    
    // Preview image
    const reader = new FileReader();
    reader.onload = function(e) {
        selectedImageData = e.target.result;
        document.getElementById('imagePreview').src = e.target.result;
        document.getElementById('previewSection').classList.add('active');
        document.getElementById('resultsSection').classList.remove('active');
    };
    reader.readAsDataURL(file);
}

// Drag and drop handlers
const uploadArea = document.getElementById('uploadArea');

uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith('image/')) {
        const event = { target: { files: [file] } };
        handleImageSelect(event);
    }
});

// Analyze image
async function analyzeImage() {
    if (!selectedFile) {
        alert('Please select an image first');
        return;
    }
    
    // ✅ CHECK CREDITS BEFORE FOOD SCAN
    if (typeof futc !== 'undefined' && futc && futc.userUUID) {
        const creditApproved = await futc.consumeCredits('FoodImageRecognition', {
            feature: 'food_scanner'
        });
        
        if (!creditApproved) {
            // Insufficient credits - futc.consumeCredits already showed checkout modal
            console.log('❌ Insufficient credits for food image recognition');
            return;
        }
        
        console.log('✅ FUTC: Credits approved for food scanning');
    } else {
        console.warn('⚠️ FUTC not initialized. Proceeding without credit check.');
    }
    
    const analyzeBtn = document.getElementById('analyzeBtn');
    const loadingOverlay = document.getElementById('loadingOverlay');
    
    // Disable button and show loading
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = 'Analyzing...';
    loadingOverlay.classList.add('active');
    
    try {
        // Create FormData
        const formData = new FormData();
        formData.append('image', selectedFile);
        
        // Send to API
        const response = await fetch('/api/scan-food', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        if (data.success) {
            // Check for low confidence warnings
            if (data.low_confidence) {
                alert('⚠️ Low Confidence Detection\n\n' + data.message + '\n\nTips:\n• Use better lighting\n• Take photo directly above food\n• Remove clutter from background\n• Ensure food is clearly visible');
                displayResults(data.predictions);
            } else if (data.moderate_confidence) {
                displayResults(data.predictions, data.message);
            } else {
                displayResults(data.predictions);
            }
        } else {
            throw new Error(data.error || 'Analysis failed');
        }
        
    } catch (error) {
        console.error('Error:', error);
        alert('Failed to analyze image: ' + error.message + '\\n\\nThe AI model may still be loading. Please try again.');
    } finally {
        // Re-enable button and hide loading
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = '🔍 Analyze Food';
        loadingOverlay.classList.remove('active');
    }
}

// Display results with improved accuracy handling
function displayResults(predictions, warningMessage = null) {
    const resultsSection = document.getElementById('resultsSection');
    const resultsContent = document.getElementById('resultsContent');
    
    if (!predictions || predictions.length === 0) {
        resultsContent.innerHTML = '<p style="text-align: center; color: #666;">No food detected. Please try another image.</p>';
        resultsSection.classList.add('active');
        return;
    }
    
    const topPrediction = predictions[0];
    const alternatives = predictions.slice(1);
    
    let html = '';
    
    // Show warning message if provided
    if (warningMessage) {
        html += `
            <div class="alert alert-warning" style="background: #fff3cd; border-left: 4px solid #ffc107; padding: 15px; margin-bottom: 20px; border-radius: 8px;">
                <strong>⚠️ Note:</strong> ${warningMessage}
            </div>
        `;
    }
    
    html += `
        <div class="prediction-card top">
            <div class="prediction-header">
                <div class="food-name">${topPrediction.food}</div>
                <div class="confidence-badge ${topPrediction.confidence < 40 ? 'low-confidence' : ''}">${topPrediction.confidence}% confident</div>
            </div>
            
            <div class="nutrition-grid">
                <div class="nutrition-item">
                    <span class="nutrition-value">${topPrediction.nutrition.calories}</span>
                    <span class="nutrition-label">Calories</span>
                </div>
                <div class="nutrition-item">
                    <span class="nutrition-value">${topPrediction.nutrition.protein}g</span>
                    <span class="nutrition-label">Protein</span>
                </div>
                <div class="nutrition-item">
                    <span class="nutrition-value">${topPrediction.nutrition.carbs}g</span>
                    <span class="nutrition-label">Carbs</span>
                </div>
                <div class="nutrition-item">
                    <span class="nutrition-value">${topPrediction.nutrition.fat}g</span>
                    <span class="nutrition-label">Fat</span>
                </div>
            </div>
            ${topPrediction.nutrition.serving_size ? `<p style="text-align: center; color: #666; margin-top: 10px; font-size: 14px;">📊 ${topPrediction.nutrition.serving_size}</p>` : ''}
        </div>
    `;
    
    if (alternatives.length > 0) {
        html += `
            <div class="alternative-predictions">
                <h3>Alternative Predictions</h3>
        `;
        
        alternatives.forEach(pred => {
            html += `
                <div class="prediction-card">
                    <div class="prediction-header">
                        <div class="food-name" style="font-size: 18px;">${pred.food}</div>
                        <div class="confidence-badge" style="background: rgba(102, 126, 234, 0.2); color: #667eea;">
                            ${pred.confidence}%
                        </div>
                    </div>
                    
                    <div class="nutrition-grid">
                        <div class="nutrition-item">
                            <span class="nutrition-value" style="font-size: 20px; color: #667eea;">${pred.nutrition.calories}</span>
                            <span class="nutrition-label" style="color: #666;">Calories</span>
                        </div>
                        <div class="nutrition-item">
                            <span class="nutrition-value" style="font-size: 20px; color: #667eea;">${pred.nutrition.protein}g</span>
                            <span class="nutrition-label" style="color: #666;">Protein</span>
                        </div>
                        <div class="nutrition-item">
                            <span class="nutrition-value" style="font-size: 20px; color: #667eea;">${pred.nutrition.carbs}g</span>
                            <span class="nutrition-label" style="color: #666;">Carbs</span>
                        </div>
                        <div class="nutrition-item">
                            <span class="nutrition-value" style="font-size: 20px; color: #667eea;">${pred.nutrition.fat}g</span>
                            <span class="nutrition-label" style="color: #666;">Fat</span>
                        </div>
                    </div>
                    ${pred.nutrition.serving_size ? `<p style="text-align: center; color: #999; margin-top: 8px; font-size: 13px;">📊 ${pred.nutrition.serving_size}</p>` : ''}
                </div>
            `;
        });
        
        html += `</div>`;
    }
    
    resultsContent.innerHTML = html;
    resultsSection.classList.add('active');
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

// ============================================
// Diabetes Risk Prediction - JavaScript
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('diabetes-form');
    const submitBtn = document.getElementById('submit-btn');
    const loading = document.getElementById('loading');
    const errorMessage = document.getElementById('error-message');
    const resultsContainer = document.getElementById('results-container');

    // Form submission
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // Clear previous errors
        errorMessage.style.display = 'none';
        errorMessage.textContent = '';
        
        // Show loading state
        submitBtn.disabled = true;
        loading.style.display = 'block';
        resultsContainer.style.display = 'none';
        
        // ✅ CHECK CREDITS BEFORE DIABETES PREDICTION
        if (typeof futc !== 'undefined' && futc && futc.userUUID) {
            const creditApproved = await futc.consumeCredits('DiabetesPrediction', {
                feature: 'diabetes_risk_assessment'
            });
            
            if (!creditApproved) {
                // Insufficient credits - futc.consumeCredits already showed checkout modal
                submitBtn.disabled = false;
                loading.style.display = 'none';
                console.log('❌ Insufficient credits for diabetes prediction');
                return;
            }
            
            console.log('✅ FUTC: Credits approved for diabetes prediction');
        } else {
            console.warn('⚠️ FUTC not initialized. Proceeding without credit check.');
        }
        
        // Collect form data
        const formData = new FormData(form);
        const data = {
            pregnancies: parseInt(formData.get('pregnancies')),
            glucose: parseFloat(formData.get('glucose')),
            blood_pressure: parseFloat(formData.get('blood_pressure')),
            skin_thickness: parseFloat(formData.get('skin_thickness')),
            insulin: parseFloat(formData.get('insulin')),
            bmi: parseFloat(formData.get('bmi')),
            diabetes_pedigree_function: parseFloat(formData.get('diabetes_pedigree_function')),
            age: parseInt(formData.get('age'))
        };
        
        try {
            // Make API request
            const response = await fetch('/api/diabetes/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            
            if (result.success) {
                // Display results
                displayResults(result);
                
                // Scroll to results
                resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
            } else {
                // Show error
                showError(result.message || 'Prediction failed. Please try again.');
            }
        } catch (error) {
            console.error('Error:', error);
            showError('Network error. Please check your connection and try again.');
        } finally {
            // Hide loading state
            submitBtn.disabled = false;
            loading.style.display = 'none';
        }
    });
    
    // Display results function
    function displayResults(result) {
        // Show results container
        resultsContainer.style.display = 'block';
        
        // Update result header based on risk level
        const resultHeader = document.getElementById('result-header');
        const riskLevel = result.risk_level.toLowerCase();
        
        resultHeader.className = 'result-header ' + riskLevel.replace(' ', '-') + '-risk';
        
        document.getElementById('risk-level-title').textContent = result.risk_level + ' Risk';
        document.getElementById('probability-display').textContent = 
            (result.probability * 100).toFixed(1) + '%';
        
        // Update confidence badge
        const confidenceBadge = document.getElementById('confidence-badge');
        confidenceBadge.textContent = result.confidence + ' Confidence';
        confidenceBadge.className = 'confidence-badge confidence-' + result.confidence.toLowerCase();
        
        // Update cluster information
        document.getElementById('cluster-number').textContent = result.cluster;
        document.getElementById('cluster-name').textContent = result.cluster_name;
        document.getElementById('cluster-description').textContent = result.cluster_description;
        
        // Update interpretation
        document.getElementById('interpretation-text').innerHTML = formatText(result.interpretation);
        
        // Update recommendations
        const recommendationsList = document.getElementById('recommendations-list');
        recommendationsList.innerHTML = '';
        
        result.recommendations.forEach(rec => {
            const li = document.createElement('li');
            li.innerHTML = formatText(rec);
            recommendationsList.appendChild(li);
        });
        
        // Update feature contributions
        displayFeatureContributions(result.feature_contributions);
    }
    
    // Display feature contributions
    function displayFeatureContributions(contributions) {
        const container = document.getElementById('feature-contributions');
        container.innerHTML = '';
        
        // Convert to array and sort by importance
        const features = Object.entries(contributions)
            .sort((a, b) => b[1] - a[1]);
        
        features.forEach(([name, value]) => {
            const div = document.createElement('div');
            div.className = 'feature-item';
            
            const nameParts = name.split('_');
            const displayName = nameParts.map(part => 
                part.charAt(0).toUpperCase() + part.slice(1)
            ).join(' ');
            
            div.innerHTML = `
                <div class="feature-name">${displayName}</div>
                <div class="feature-value">${(value * 100).toFixed(1)}%</div>
            `;
            
            container.appendChild(div);
        });
    }
    
    // Format text with markdown-like formatting
    function formatText(text) {
        // Bold text
        text = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        
        // Line breaks
        text = text.replace(/\n/g, '<br>');
        
        return text;
    }
    
    // Show error message
    function showError(message) {
        errorMessage.textContent = message;
        errorMessage.style.display = 'block';
    }
    
    // Add input validation hints
    const inputs = form.querySelectorAll('input[type="number"]');
    inputs.forEach(input => {
        input.addEventListener('input', function() {
            const value = parseFloat(this.value);
            const min = parseFloat(this.min);
            const max = parseFloat(this.max);
            
            if (value < min || value > max) {
                this.style.borderColor = '#dc3545';
            } else {
                this.style.borderColor = '#28a745';
            }
        });
    });
    
    // Add tooltips for better UX (optional enhancement)
    addTooltips();
});

// Add interactive tooltips
function addTooltips() {
    const formGroups = document.querySelectorAll('.form-group');
    
    formGroups.forEach(group => {
        const input = group.querySelector('input');
        const small = group.querySelector('small');
        
        if (input && small) {
            input.addEventListener('focus', () => {
                small.style.color = '#667eea';
                small.style.fontWeight = '500';
            });
            
            input.addEventListener('blur', () => {
                small.style.color = '#888';
                small.style.fontWeight = '400';
            });
        }
    });
}

// Utility: Format probability as percentage
function formatProbability(prob) {
    return (prob * 100).toFixed(1) + '%';
}

// Utility: Get risk color
function getRiskColor(riskLevel) {
    const colors = {
        'low': '#28a745',
        'moderate': '#ffc107',
        'high': '#dc3545'
    };
    return colors[riskLevel.toLowerCase()] || '#6c757d';
}

// Export for potential use in other modules
if (typeof module !== 'undefined' && module.exports) {
    module.exports = {
        formatProbability,
        getRiskColor
    };
}

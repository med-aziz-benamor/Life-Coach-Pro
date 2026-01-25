// ============================================
// Life Coach Pro - Calculator JavaScript
// ============================================

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('nutritionForm');
    const loadingState = document.getElementById('loadingState');
    const resultsContainer = document.getElementById('resultsContainer');
    
    // Form submission
    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // ✅ CHECK CREDITS BEFORE CALCULATION
        if (typeof futc !== 'undefined' && futc && futc.userUUID) {
            const creditApproved = await futc.consumeCredits('NutritionCalculation', {
                feature: 'nutrition_calculator'
            });
            
            if (!creditApproved) {
                // Insufficient credits - futc.consumeCredits already showed checkout modal
                console.log('❌ Insufficient credits for nutrition calculation');
                return;
            }
            
            console.log('✅ FUTC: Credits approved for nutrition calculation');
        } else {
            console.warn('⚠️ FUTC not initialized. Proceeding without credit check.');
        }
        
        // Show loading state
        form.style.display = 'none';
        loadingState.style.display = 'block';
        resultsContainer.style.display = 'none';
        
        try {
            // Get form data
            const formData = new FormData(form);
            
            // Send request
            const response = await fetch('/predict', {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                // Display results
                displayResults(data);
                
                // Try to save results if user is logged in
                await saveNutritionData(data, formData);
                
                // Show results container
                loadingState.style.display = 'none';
                resultsContainer.style.display = 'block';
                
                // Scroll to results
                resultsContainer.scrollIntoView({ behavior: 'smooth' });
            } else {
                throw new Error(data.error || 'Prediction failed');
            }
            
        } catch (error) {
            console.error('Error:', error);
            loadingState.style.display = 'none';
            form.style.display = 'block';
            alert('Error generating predictions. Please try again.');
        }
    });
});

function displayResults(data) {
    const { predictions, cluster, coherence, chart } = data;
    
    // Display nutrition values
    document.getElementById('calories').textContent = 
        Math.round(predictions['Daily Calorie Target']).toLocaleString();
    document.getElementById('protein').textContent = 
        Math.round(predictions['Protein']);
    document.getElementById('carbs').textContent = 
        Math.round(predictions['Carbohydrates']);
    document.getElementById('fat').textContent = 
        Math.round(predictions['Fat']);
    
    // Display cluster information
    if (cluster) {
        const clusterInfo = document.getElementById('clusterInfo');
        
        // Cluster metadata based on ID
        const clusterMetadata = {
            0: { name: 'Weight Loss Focused', icon: '🎯', color: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)', description: 'Optimized for healthy weight loss with balanced macros' },
            1: { name: 'Muscle Building', icon: '💪', color: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)', description: 'High protein plan for muscle growth and strength' },
            2: { name: 'Balanced Wellness', icon: '⚖️', color: 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)', description: 'Well-rounded nutrition for overall health maintenance' },
            3: { name: 'Active Performance', icon: '🏃', color: 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)', description: 'High energy plan for active lifestyles and athletes' }
        };
        
        const clusterId = cluster.cluster_id || 0;
        const metadata = clusterMetadata[clusterId] || clusterMetadata[0];
        
        clusterInfo.innerHTML = `
            <div style="font-size: 3rem; margin-bottom: 10px;">${metadata.icon}</div>
            <h3>${metadata.name}</h3>
            <p>${cluster.description || metadata.description}</p>
            <small style="opacity: 0.7;">Cluster ${clusterId} • ${cluster.size || 0} similar profiles</small>
        `;
        clusterInfo.style.background = metadata.color;
    }
    
    // Display coherence check
    if (coherence) {
        const coherenceInfo = document.getElementById('coherenceInfo');
        const isCoherent = coherence.is_coherent;
        const confidence = coherence.confidence;
        
        coherenceInfo.innerHTML = `
            <div style="display: flex; align-items: center; gap: 15px;">
                <div style="font-size: 2.5rem;">
                    ${isCoherent ? '✅' : '⚠️'}
                </div>
                <div>
                    <h3 style="margin-bottom: 5px;">
                        ${isCoherent ? 'Plan Validated' : 'Plan Needs Review'}
                    </h3>
                    <p style="margin: 0; color: #636E72;">
                        Coherence confidence: ${confidence}%
                    </p>
                    <p style="margin-top: 10px; font-size: 0.95rem;">
                        ${isCoherent 
                            ? 'This nutrition plan is scientifically sound and safe for your profile.' 
                            : 'This plan may need adjustments. Consider consulting a nutritionist.'}
                    </p>
                </div>
            </div>
        `;
        coherenceInfo.style.borderLeft = `5px solid ${isCoherent ? '#00B894' : '#FDCB6E'}`;
    }
    
    // Display macro chart
    if (chart) {
        const chartData = JSON.parse(chart);
        Plotly.newPlot('macroChart', chartData.data, chartData.layout, {
            responsive: true,
            displayModeBar: false
        });
    }
}

function resetForm() {
    document.getElementById('nutritionForm').reset();
    document.getElementById('nutritionForm').style.display = 'block';
    document.getElementById('resultsContainer').style.display = 'none';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Save nutrition data if user is logged in
async function saveNutritionData(data, formData) {
    // Check if user is logged in
    const user = await checkAuthStatus();
    
    if (!user) {
        // Show login banner
        showAuthBanner();
        return;
    }
    
    // Prepare data for saving
    const nutritionData = {
        date: new Date().toISOString().split('T')[0],
        calories: Math.round(data.predictions['Daily Calorie Target']),
        protein: Math.round(data.predictions['Protein']),
        carbs: Math.round(data.predictions['Carbohydrates']),
        fat: Math.round(data.predictions['Fat']),
        meal_type: 'daily_plan',
        meal_description: `${formData.get('fitness_goal')} plan for ${formData.get('activity_level')} activity`,
        cluster_id: data.cluster ? data.cluster.id : null
    };
    
    // Save to database
    const saved = await saveWithAuth('/api/data/nutrition', nutritionData);
    
    if (saved && saved.success) {
        // Show success message
        showSaveSuccess();
    }
}

// Show auth banner for guest users
function showAuthBanner() {
    const resultsContainer = document.getElementById('resultsContainer');
    
    // Check if banner already exists
    if (document.getElementById('authBanner')) return;
    
    const banner = document.createElement('div');
    banner.id = 'authBanner';
    banner.className = 'auth-banner';
    banner.innerHTML = `
        <div class="auth-banner-content">
            <div class="auth-banner-icon">💡</div>
            <div class="auth-banner-text">
                <h3>Save Your Progress!</h3>
                <p>Login to save your nutrition data and track your progress over time</p>
            </div>
        </div>
        <a href="/login" class="auth-banner-button">Login to Save</a>
    `;
    
    // Insert at the top of results
    resultsContainer.insertBefore(banner, resultsContainer.firstChild);
}

// Show success message for logged-in users
function showSaveSuccess() {
    const resultsContainer = document.getElementById('resultsContainer');
    
    // Check if message already exists
    if (document.getElementById('saveSuccess')) return;
    
    const message = document.createElement('div');
    message.id = 'saveSuccess';
    message.className = 'save-success show';
    message.innerHTML = `
        <div class="save-success-icon">✅</div>
        <div>
            <strong>Saved to your history!</strong>
            <a href="/dashboard" style="margin-left: 10px; color: var(--primary-color); text-decoration: underline;">View Dashboard</a>
        </div>
    `;
    
    // Insert at the top of results
    resultsContainer.insertBefore(message, resultsContainer.firstChild);
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        message.style.opacity = '0';
        setTimeout(() => message.remove(), 300);
    }, 5000);
}

// Add smooth animations
window.addEventListener('load', function() {
    const cards = document.querySelectorAll('.feature-card, .result-card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            card.style.transition = 'all 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
});

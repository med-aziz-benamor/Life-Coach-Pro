// Workout Duration Prediction JavaScript

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('workoutDurationForm');
    const loadingState = document.getElementById('loadingState');
    const resultsContainer = document.getElementById('resultsContainer');

    form.addEventListener('submit', async function(e) {
        e.preventDefault();
        
        // ✅ CHECK CREDITS BEFORE WORKOUT PREDICTION
        if (typeof futc !== 'undefined' && futc && futc.userUUID) {
            const creditApproved = await futc.consumeCredits('WorkoutDurationPrediction', {
                feature: 'workout_duration_predictor'
            });
            
            if (!creditApproved) {
                // Insufficient credits - futc.consumeCredits already showed checkout modal
                console.log('❌ Insufficient credits for workout duration prediction');
                return;
            }
            
            console.log('✅ FUTC: Credits approved for workout duration prediction');
        } else {
            console.warn('⚠️ FUTC not initialized. Proceeding without credit check.');
        }
        
        // Show loading state
        form.style.display = 'none';
        loadingState.style.display = 'block';
        resultsContainer.style.display = 'none';

        // Collect form data
        const formData = {
            'Sex': document.getElementById('Sex').value,
            'Age': parseInt(document.getElementById('Age').value),
            'Height': parseFloat(document.getElementById('Height').value),
            'Weight': parseFloat(document.getElementById('Weight').value),
            'Hypertension': document.getElementById('Hypertension').checked,
            'Diabetes': document.getElementById('Diabetes').checked,
            'BMI': parseFloat(document.getElementById('BMI').value),
            'Level': document.getElementById('Level').value,
            'Fitness Goal': document.getElementById('Fitness Goal').value,
            'Fitness Type': document.getElementById('Fitness Type').value,
            'Exercises': parseInt(document.getElementById('Exercises').value),
            'Equipment': document.getElementById('Equipment').value,
            'Recommendation': document.getElementById('Recommendation').value,
            'burn_calories': parseFloat(document.getElementById('burn_calories').value)
        };

        try {
            // Make API request
            const response = await fetch('/api/workout-duration/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(formData)
            });

            // Check if response is ok
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({ message: 'Server error' }));
                throw new Error(errorData.message || `Server error: ${response.status}`);
            }

            const data = await response.json();
            console.log('Prediction response:', data); // Debug log

            if (data.success) {
                displayResults(data);
            } else {
                showError(data.message || 'Prediction failed. Please try again.');
            }
        } catch (error) {
            console.error('Full error:', error);
            showError(error.message || 'Network error. Please check your connection and try again.');
        }
    });

    function displayResults(data) {
        // Hide loading, show results
        loadingState.style.display = 'none';
        resultsContainer.style.display = 'block';

        // Format duration - use duration_minutes which is already in minutes
        const duration = data.duration_minutes || data.predicted_duration;
        const hours = Math.floor(duration / 60);
        const minutes = Math.round(duration % 60);
        
        let durationText = '';
        if (hours > 0) {
            durationText = `${hours}h ${minutes}m`;
        } else {
            durationText = `${minutes} minutes`;
        }

        // Update main duration display
        document.getElementById('predictedDuration').textContent = durationText;
        document.getElementById('interpretation').textContent = data.interpretation || '';
        document.getElementById('confidenceLevel').textContent = data.confidence || 'Medium';

        // Update confidence styling
        const confidenceElement = document.getElementById('confidenceLevel');
        const confidenceLevel = data.confidence || 'Medium';
        
        if (confidenceLevel === 'High') {
            confidenceElement.style.color = '#4ade80';
        } else if (confidenceLevel === 'Medium') {
            confidenceElement.style.color = '#fbbf24';
        } else {
            confidenceElement.style.color = '#f87171';
        }

        // Update model info if available
        if (data.model_metadata) {
            const metadata = data.model_metadata;
            document.getElementById('modelType').textContent = metadata.model_type || 'RandomForest Regressor';
            document.getElementById('modelAccuracy').textContent = 
                metadata.performance_metrics?.r2_score 
                ? (metadata.performance_metrics.r2_score * 100).toFixed(2) + '%'
                : 'N/A';
            document.getElementById('modelRMSE').textContent = 
                metadata.performance_metrics?.rmse 
                ? metadata.performance_metrics.rmse.toFixed(4)
                : 'N/A';
            document.getElementById('modelMAE').textContent = 
                metadata.performance_metrics?.mae 
                ? metadata.performance_metrics.mae.toFixed(4)
                : 'N/A';
        }

        // Display recommendations
        displayRecommendations(data.recommendations || []);

        // Scroll to results
        resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function displayRecommendations(recommendations) {
        const recommendationsList = document.getElementById('recommendationsList');
        recommendationsList.innerHTML = '';

        if (recommendations.length === 0) {
            recommendationsList.innerHTML = '<p>No specific recommendations at this time.</p>';
            return;
        }

        recommendations.forEach(rec => {
            const recCard = document.createElement('div');
            recCard.className = 'recommendation-card';
            
            // Use icon from recommendation object (emoji format like '⚡', '💪')
            // Convert to Font Awesome if needed, or just use the emoji directly
            const iconEmoji = rec.icon || '💡';
            const category = rec.category || 'General';
            const message = rec.message || '';
            const advice = rec.advice || '';

            recCard.innerHTML = `
                <div style="font-size: 2rem; margin-bottom: 0.5rem;">${iconEmoji}</div>
                <strong style="color: var(--primary-color); display: block; margin-bottom: 0.5rem;">${category}: ${message}</strong>
                <p style="margin: 0;">${advice}</p>
            `;
            recommendationsList.appendChild(recCard);
        });
    }

    function showError(message) {
        loadingState.style.display = 'none';
        form.style.display = 'block';
        
        // Create error alert
        const errorDiv = document.createElement('div');
        errorDiv.className = 'error-alert';
        errorDiv.style.cssText = 'background: #fee; border: 1px solid #fcc; color: #c33; padding: 1rem; border-radius: 8px; margin: 1rem 0;';
        errorDiv.innerHTML = `
            <i class="fas fa-exclamation-circle"></i>
            <strong>Error:</strong> ${message}
        `;
        
        // Insert error before form
        form.parentNode.insertBefore(errorDiv, form);
        
        // Remove error after 5 seconds
        setTimeout(() => {
            errorDiv.remove();
        }, 5000);

        // Scroll to error
        errorDiv.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    // Add a "Try Again" button to results
    const tryAgainBtn = document.createElement('button');
    tryAgainBtn.className = 'btn btn-secondary';
    tryAgainBtn.innerHTML = '<i class="fas fa-redo"></i> Try Again';
    tryAgainBtn.style.cssText = 'margin-top: 2rem; display: none;';
    tryAgainBtn.onclick = function() {
        resultsContainer.style.display = 'none';
        form.style.display = 'block';
        form.scrollIntoView({ behavior: 'smooth', block: 'start' });
    };
    resultsContainer.appendChild(tryAgainBtn);

    // Show "Try Again" button when results are displayed
    const originalDisplayResults = displayResults;
    displayResults = function(data) {
        originalDisplayResults(data);
        tryAgainBtn.style.display = 'inline-block';
    };
});

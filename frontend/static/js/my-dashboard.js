/**
 * My Dashboard - Personal fitness dashboard with real user data
 */

// Main dashboard initialization
document.addEventListener('DOMContentLoaded', async () => {
    // Check authentication
    const user = await checkAuthStatus();
    
    if (!user) {
        // Redirect to login if not authenticated
        localStorage.setItem('redirect_after_login', window.location.pathname);
        window.location.href = '/login';
        return;
    }

    // Update welcome message
    document.getElementById('userName').textContent = user.username || user.email.split('@')[0];

    // Load dashboard data
    await loadDashboardData();
});

/**
 * Load all dashboard data from API
 */
async function loadDashboardData() {
    const loading = document.getElementById('loading');
    const content = document.getElementById('dashboardContent');
    const emptyState = document.getElementById('emptyState');

    try {
        const token = localStorage.getItem('token');
        const response = await fetch('/api/data/dashboard', {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to load dashboard data');
        }

        const data = await response.json();
        
        // Hide loading, show content
        loading.style.display = 'none';

        // Check if user has any data
        const hasData = data.weekly_stats.nutrition_entries > 0 || 
                       data.weekly_stats.workouts > 0 || 
                       data.latest_health_check !== null;

        if (!hasData) {
            emptyState.style.display = 'block';
            return;
        }

        content.style.display = 'block';

        // Populate dashboard sections
        populateStats(data);
        populateTodayNutrition(data.today_nutrition);
        populateTodayWorkouts(data.today_workouts);
        populateHealthCheck(data.latest_health_check);
        
        // Create charts
        createWeeklyNutritionChart(data);
        createWeeklyWorkoutChart(data);

    } catch (error) {
        console.error('Error loading dashboard:', error);
        loading.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-exclamation-triangle"></i>
                <h3>Error Loading Dashboard</h3>
                <p>${error.message}</p>
                <a href="/" class="btn-primary">Go Home</a>
            </div>
        `;
    }
}

/**
 * Populate quick stats cards
 */
function populateStats(data) {
    const stats = data.weekly_stats;
    
    // Total entries
    document.getElementById('totalNutrition').textContent = stats.nutrition_entries;
    document.getElementById('totalWorkouts').textContent = stats.workouts;
    document.getElementById('streakCount').textContent = stats.streak;

    // Calculate averages
    const avgCalories = stats.nutrition_entries > 0 
        ? Math.round(stats.total_calories / stats.nutrition_entries) 
        : 0;
    document.getElementById('weeklyCalories').textContent = avgCalories;

    const totalMinutes = Math.round(stats.total_workout_minutes);
    document.getElementById('totalMinutes').textContent = totalMinutes;
}

/**
 * Populate today's nutrition section
 */
function populateTodayNutrition(nutrition) {
    const container = document.getElementById('todayNutrition');
    const emptyState = document.getElementById('noNutritionToday');

    if (!nutrition || nutrition.calories === 0) {
        container.style.display = 'none';
        emptyState.style.display = 'block';
        return;
    }

    container.style.display = 'block';
    emptyState.style.display = 'none';

    // Update values
    document.getElementById('todayCalories').textContent = Math.round(nutrition.calories);
    document.getElementById('todayProtein').textContent = Math.round(nutrition.protein);
    document.getElementById('todayCarbs').textContent = Math.round(nutrition.carbs);
    document.getElementById('todayFat').textContent = Math.round(nutrition.fat);

    // Update progress bars (example: based on 2000 cal, 150g protein, 250g carbs, 65g fat)
    const targets = {
        calories: 2500,
        protein: 150,
        carbs: 300,
        fat: 80
    };

    const caloriesPercent = Math.min((nutrition.calories / targets.calories) * 100, 100);
    const proteinPercent = Math.min((nutrition.protein / targets.protein) * 100, 100);
    const carbsPercent = Math.min((nutrition.carbs / targets.carbs) * 100, 100);
    const fatPercent = Math.min((nutrition.fat / targets.fat) * 100, 100);

    document.getElementById('caloriesProgress').style.width = `${caloriesPercent}%`;
    document.getElementById('proteinProgress').style.width = `${proteinPercent}%`;
    document.getElementById('carbsProgress').style.width = `${carbsPercent}%`;
    document.getElementById('fatProgress').style.width = `${fatPercent}%`;
}

/**
 * Populate today's workouts section
 */
function populateTodayWorkouts(workouts) {
    const list = document.getElementById('workoutList');
    const container = document.getElementById('todayWorkouts');
    const emptyState = document.getElementById('noWorkoutsToday');

    if (!workouts || workouts.length === 0) {
        container.style.display = 'none';
        emptyState.style.display = 'block';
        return;
    }

    container.style.display = 'block';
    emptyState.style.display = 'none';

    list.innerHTML = workouts.map(workout => `
        <li class="workout-item">
            <div>
                <strong>${workout.workout_type}</strong>
                <br>
                <small>${workout.intensity} • ${workout.duration} min • ${workout.calories_burned} cal</small>
            </div>
            <div style="font-size: 24px;">
                ${getWorkoutIcon(workout.workout_type)}
            </div>
        </li>
    `).join('');
}

/**
 * Get icon for workout type
 */
function getWorkoutIcon(type) {
    const icons = {
        'Cardio': '🏃',
        'Strength': '💪',
        'HIIT': '⚡',
        'Yoga': '🧘',
        'Sports': '⚽',
        'Flexibility': '🤸',
        'Cross-Training': '🏋️'
    };
    return icons[type] || '💪';
}

/**
 * Populate health check section
 */
function populateHealthCheck(healthCheck) {
    const section = document.getElementById('healthCheckSection');
    const content = document.getElementById('healthCheckContent');

    if (!healthCheck) {
        section.style.display = 'none';
        return;
    }

    section.style.display = 'block';

    const riskClass = healthCheck.risk_level.toLowerCase().replace(' ', '-');
    const riskIcon = {
        'low': '✅',
        'moderate': '⚠️',
        'high': '🚨'
    }[riskClass.split('-')[0]] || '📊';

    const date = new Date(healthCheck.check_date);
    const formattedDate = date.toLocaleDateString('en-US', { 
        month: 'short', 
        day: 'numeric', 
        year: 'numeric' 
    });

    content.innerHTML = `
        <div class="health-alert ${riskClass.split('-')[0]}">
            <div style="font-size: 32px;">${riskIcon}</div>
            <div style="flex: 1;">
                <strong>${healthCheck.check_type.charAt(0).toUpperCase() + healthCheck.check_type.slice(1)} Risk: ${healthCheck.risk_level}</strong>
                <br>
                <small>Health Score: ${healthCheck.health_score}/100 • Checked on ${formattedDate}</small>
            </div>
        </div>
        ${healthCheck.recommendations && healthCheck.recommendations.length > 0 ? `
            <div style="margin-top: 15px;">
                <strong>Recommendations:</strong>
                <ul style="margin-top: 10px; padding-left: 20px;">
                    ${healthCheck.recommendations.slice(0, 3).map(rec => `<li>${rec}</li>`).join('')}
                </ul>
            </div>
        ` : ''}
    `;
}

/**
 * Create weekly nutrition chart
 */
async function createWeeklyNutritionChart(data) {
    try {
        // Fetch last 7 days of nutrition data
        const token = localStorage.getItem('token');
        const response = await fetch('/api/data/nutrition?days=7', {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) return;

        const nutritionData = await response.json();
        
        if (!nutritionData.data || nutritionData.data.length === 0) {
            document.getElementById('weeklyNutritionChart').innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-chart-line"></i>
                    <p>No nutrition data for the past 7 days</p>
                </div>
            `;
            return;
        }

        // Group by date
        const dailyData = {};
        nutritionData.data.forEach(entry => {
            const date = entry.date || new Date().toISOString().split('T')[0];
            if (!dailyData[date]) {
                dailyData[date] = { calories: 0, protein: 0, carbs: 0, fat: 0 };
            }
            dailyData[date].calories += entry.calories;
            dailyData[date].protein += entry.protein;
            dailyData[date].carbs += entry.carbs;
            dailyData[date].fat += entry.fat;
        });

        const dates = Object.keys(dailyData).sort();
        const calories = dates.map(date => Math.round(dailyData[date].calories));
        const protein = dates.map(date => Math.round(dailyData[date].protein));
        const carbs = dates.map(date => Math.round(dailyData[date].carbs));
        const fat = dates.map(date => Math.round(dailyData[date].fat));

        const trace1 = {
            x: dates.map(d => new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })),
            y: calories,
            type: 'scatter',
            mode: 'lines+markers',
            name: 'Calories',
            line: { color: '#667eea', width: 3 }
        };

        const trace2 = {
            x: dates.map(d => new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })),
            y: protein,
            type: 'scatter',
            mode: 'lines+markers',
            name: 'Protein (g)',
            line: { color: '#4CAF50', width: 2 },
            yaxis: 'y2'
        };

        const layout = {
            title: '📊 Nutrition Trends (Last 7 Days)',
            xaxis: { title: 'Date' },
            yaxis: { title: 'Calories', side: 'left' },
            yaxis2: {
                title: 'Macros (g)',
                overlaying: 'y',
                side: 'right'
            },
            showlegend: true,
            height: 400
        };

        Plotly.newPlot('weeklyNutritionChart', [trace1, trace2], layout, { responsive: true });

    } catch (error) {
        console.error('Error creating nutrition chart:', error);
    }
}

/**
 * Create weekly workout chart
 */
async function createWeeklyWorkoutChart(data) {
    try {
        // Fetch last 7 days of workout data
        const token = localStorage.getItem('token');
        const response = await fetch('/api/data/workout?days=7', {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!response.ok) return;

        const workoutData = await response.json();
        
        if (!workoutData.data || workoutData.data.length === 0) {
            document.getElementById('weeklyWorkoutChart').innerHTML = `
                <div class="empty-state">
                    <i class="fas fa-dumbbell"></i>
                    <p>No workout data for the past 7 days</p>
                </div>
            `;
            return;
        }

        // Group by date
        const dailyData = {};
        workoutData.data.forEach(workout => {
            const date = workout.date || new Date().toISOString().split('T')[0];
            if (!dailyData[date]) {
                dailyData[date] = { duration: 0, calories: 0, count: 0 };
            }
            dailyData[date].duration += workout.duration;
            dailyData[date].calories += workout.calories_burned;
            dailyData[date].count += 1;
        });

        const dates = Object.keys(dailyData).sort();
        const durations = dates.map(date => Math.round(dailyData[date].duration));
        const calories = dates.map(date => Math.round(dailyData[date].calories));

        const trace1 = {
            x: dates.map(d => new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })),
            y: durations,
            type: 'bar',
            name: 'Duration (min)',
            marker: { color: '#764ba2' }
        };

        const trace2 = {
            x: dates.map(d => new Date(d).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })),
            y: calories,
            type: 'scatter',
            mode: 'lines+markers',
            name: 'Calories Burned',
            line: { color: '#f093fb', width: 3 },
            yaxis: 'y2'
        };

        const layout = {
            title: '💪 Workout Activity (Last 7 Days)',
            xaxis: { title: 'Date' },
            yaxis: { title: 'Duration (minutes)', side: 'left' },
            yaxis2: {
                title: 'Calories Burned',
                overlaying: 'y',
                side: 'right'
            },
            showlegend: true,
            height: 400
        };

        Plotly.newPlot('weeklyWorkoutChart', [trace1, trace2], layout, { responsive: true });

    } catch (error) {
        console.error('Error creating workout chart:', error);
    }
}

// Make charts responsive on window resize
window.addEventListener('resize', function() {
    try {
        Plotly.Plots.resize('weeklyNutritionChart');
        Plotly.Plots.resize('weeklyWorkoutChart');
    } catch (e) {
        // Charts may not be initialized yet
    }
});

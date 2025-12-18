/**
 * Profile Management JavaScript
 * Handles profile viewing, editing, and password changes
 */

let originalProfileData = {};
let statsData = {};

// Initialize profile page
document.addEventListener('DOMContentLoaded', async () => {
    // Check authentication
    const user = await checkAuthStatus();
    
    if (!user) {
        // Redirect to login if not authenticated
        localStorage.setItem('redirect_after_login', window.location.pathname);
        window.location.href = '/login';
        return;
    }

    // Load profile data
    await loadProfileData();
    
    // Load statistics
    await loadStatistics();
    
    // Setup event listeners
    setupEventListeners();
});

/**
 * Load profile data from API
 */
async function loadProfileData() {
    const loading = document.getElementById('loading');
    const content = document.getElementById('profileContent');

    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch('/api/auth/profile', {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to load profile');
        }

        const data = await response.json();
        originalProfileData = { ...data.profile };
        
        // Hide loading, show content
        loading.style.display = 'none';
        content.style.display = 'block';

        // Populate header
        populateHeader(data);
        
        // Populate forms
        populatePersonalInfoForm(data.profile);
        populateFitnessGoalsForm(data.profile);

    } catch (error) {
        console.error('Error loading profile:', error);
        showMessage('Failed to load profile data', 'error');
        loading.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-exclamation-triangle"></i>
                <h3>Error Loading Profile</h3>
                <p>${error.message}</p>
                <a href="/" class="btn-primary">Go Home</a>
            </div>
        `;
    }
}

/**
 * Populate profile header
 */
function populateHeader(data) {
    const user = data.user;
    const profile = data.profile;
    
    document.getElementById('profileName').textContent = user.username;
    document.getElementById('profileEmail').textContent = user.email;
    
    // Member since
    const joinDate = new Date(user.created_at);
    const memberSince = joinDate.toLocaleDateString('en-US', { 
        month: 'short', 
        year: 'numeric' 
    });
    document.getElementById('memberSince').textContent = memberSince;
    
    // Streak (will be updated from dashboard API)
    document.getElementById('streakBadge').textContent = '0';
}

/**
 * Populate personal info form
 */
function populatePersonalInfoForm(profile) {
    document.getElementById('age').value = profile.age || '';
    document.getElementById('gender').value = profile.gender || 'Male';
    document.getElementById('height').value = profile.height || '';
    document.getElementById('weight').value = profile.weight || '';
    
    // Calculate and display BMI
    updateBMIDisplay();
}

/**
 * Populate fitness goals form
 */
function populateFitnessGoalsForm(profile) {
    document.getElementById('activityLevel').value = profile.activity_level || 'Moderately Active';
    document.getElementById('goal').value = profile.goal || 'Maintenance';
    document.getElementById('dietType').value = profile.diet_type || '';
    document.getElementById('targetWeight').value = profile.target_weight || '';
}

/**
 * Load user statistics
 */
async function loadStatistics() {
    try {
        const token = localStorage.getItem('auth_token');
        
        // Fetch dashboard data for stats
        const dashboardResponse = await fetch('/api/data/dashboard', {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (dashboardResponse.ok) {
            const data = await dashboardResponse.json();
            
            // Update stats cards
            document.getElementById('totalNutrition').textContent = data.weekly_stats.nutrition_entries;
            document.getElementById('totalWorkouts').textContent = data.weekly_stats.workouts;
            document.getElementById('streakBadge').textContent = data.weekly_stats.streak;
        }
        
        // Fetch food scans count
        const scansResponse = await fetch('/api/data/food-scan?days=365', {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (scansResponse.ok) {
            const scansData = await scansResponse.json();
            document.getElementById('totalScans').textContent = scansData.count || 0;
        }
        
        // Fetch chat messages count
        const chatsResponse = await fetch('/api/data/chat?limit=1000', {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        
        if (chatsResponse.ok) {
            const chatsData = await chatsResponse.json();
            document.getElementById('totalChats').textContent = chatsData.count || 0;
        }
        
    } catch (error) {
        console.error('Error loading statistics:', error);
    }
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Tab switching
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    // Personal info form
    document.getElementById('personalInfoForm').addEventListener('submit', handlePersonalInfoSubmit);
    document.getElementById('cancelPersonal').addEventListener('click', () => {
        populatePersonalInfoForm(originalProfileData);
    });
    
    // Update BMI on height/weight change
    document.getElementById('height').addEventListener('input', updateBMIDisplay);
    document.getElementById('weight').addEventListener('input', updateBMIDisplay);

    // Fitness goals form
    document.getElementById('fitnessGoalsForm').addEventListener('submit', handleFitnessGoalsSubmit);
    document.getElementById('cancelFitness').addEventListener('click', () => {
        populateFitnessGoalsForm(originalProfileData);
    });

    // Password form
    document.getElementById('changePasswordForm').addEventListener('submit', handlePasswordChange);
    document.getElementById('cancelPassword').addEventListener('click', () => {
        document.getElementById('changePasswordForm').reset();
        document.getElementById('passwordStrength').style.display = 'none';
    });
    
    // Password strength indicator
    document.getElementById('newPassword').addEventListener('input', updatePasswordStrength);
    
    // Danger zone buttons
    document.getElementById('deleteDataBtn').addEventListener('click', handleDeleteData);
    document.getElementById('deleteAccountBtn').addEventListener('click', handleDeleteAccount);
}

/**
 * Switch between tabs
 */
function switchTab(tabName) {
    // Update tab buttons
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        if (btn.dataset.tab === tabName) {
            btn.classList.add('active');
        }
    });
    
    // Update tab panes
    document.querySelectorAll('.tab-pane').forEach(pane => {
        pane.classList.remove('active');
    });
    document.getElementById(`${tabName}Tab`).classList.add('active');
}

/**
 * Update BMI display
 */
function updateBMIDisplay() {
    const height = parseFloat(document.getElementById('height').value);
    const weight = parseFloat(document.getElementById('weight').value);
    
    if (height && weight && height > 0) {
        const heightInMeters = height / 100;
        const bmi = (weight / (heightInMeters * heightInMeters)).toFixed(1);
        
        document.getElementById('bmiValue').textContent = bmi;
        
        // Determine category
        let category = '';
        let categoryClass = '';
        if (bmi < 18.5) {
            category = 'Underweight';
            categoryClass = 'underweight';
        } else if (bmi < 25) {
            category = 'Normal';
            categoryClass = 'normal';
        } else if (bmi < 30) {
            category = 'Overweight';
            categoryClass = 'overweight';
        } else {
            category = 'Obese';
            categoryClass = 'obese';
        }
        
        const categoryEl = document.getElementById('bmiCategory');
        categoryEl.textContent = category;
        categoryEl.className = `bmi-category ${categoryClass}`;
    } else {
        document.getElementById('bmiValue').textContent = '---';
        document.getElementById('bmiCategory').textContent = '---';
        document.getElementById('bmiCategory').className = 'bmi-category';
    }
}

/**
 * Handle personal info form submission
 */
async function handlePersonalInfoSubmit(e) {
    e.preventDefault();
    
    const formData = {
        age: parseInt(document.getElementById('age').value),
        gender: document.getElementById('gender').value,
        height: parseFloat(document.getElementById('height').value),
        weight: parseFloat(document.getElementById('weight').value)
    };
    
    try {
        const token = localStorage.getItem('token');
        const response = await fetch('/api/auth/profile', {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to update profile');
        }
        
        // Update original data
        originalProfileData = { ...originalProfileData, ...formData };
        
        showMessage('✅ Personal information updated successfully!', 'success');
        
    } catch (error) {
        console.error('Error updating profile:', error);
        showMessage(`❌ ${error.message}`, 'error');
    }
}

/**
 * Handle fitness goals form submission
 */
async function handleFitnessGoalsSubmit(e) {
    e.preventDefault();
    
    const formData = {
        activity_level: document.getElementById('activityLevel').value,
        goal: document.getElementById('goal').value,
        diet_type: document.getElementById('dietType').value || null,
        target_weight: document.getElementById('targetWeight').value 
            ? parseFloat(document.getElementById('targetWeight').value) 
            : null
    };
    
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch('/api/auth/profile', {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(formData)
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to update fitness goals');
        }
        
        // Update original data
        originalProfileData = { ...originalProfileData, ...formData };
        
        showMessage('✅ Fitness goals updated successfully!', 'success');
        
    } catch (error) {
        console.error('Error updating fitness goals:', error);
        showMessage(`❌ ${error.message}`, 'error');
    }
}

/**
 * Update password strength indicator
 */
function updatePasswordStrength() {
    const password = document.getElementById('newPassword').value;
    const strengthContainer = document.getElementById('passwordStrength');
    const strengthFill = document.getElementById('strengthFill');
    const strengthText = document.getElementById('strengthText');
    
    if (password.length === 0) {
        strengthContainer.style.display = 'none';
        return;
    }
    
    strengthContainer.style.display = 'block';
    
    let strength = 0;
    let text = 'Weak';
    let color = '#e74c3c';
    
    // Length check
    if (password.length >= 8) strength += 25;
    if (password.length >= 12) strength += 15;
    
    // Character variety checks
    if (/[a-z]/.test(password)) strength += 15;
    if (/[A-Z]/.test(password)) strength += 15;
    if (/[0-9]/.test(password)) strength += 15;
    if (/[^a-zA-Z0-9]/.test(password)) strength += 15;
    
    // Determine strength level
    if (strength >= 80) {
        text = 'Strong';
        color = '#27ae60';
    } else if (strength >= 50) {
        text = 'Medium';
        color = '#f39c12';
    }
    
    strengthFill.style.width = `${strength}%`;
    strengthFill.style.backgroundColor = color;
    strengthText.textContent = text;
    strengthText.style.color = color;
}

/**
 * Handle password change
 */
async function handlePasswordChange(e) {
    e.preventDefault();
    
    const currentPassword = document.getElementById('currentPassword').value;
    const newPassword = document.getElementById('newPassword').value;
    const confirmPassword = document.getElementById('confirmPassword').value;
    
    // Validate passwords match
    if (newPassword !== confirmPassword) {
        showMessage('❌ New passwords do not match', 'error');
        return;
    }
    
    // Validate password strength
    if (newPassword.length < 8) {
        showMessage('❌ Password must be at least 8 characters', 'error');
        return;
    }
    
    if (!/[A-Z]/.test(newPassword) || !/[a-z]/.test(newPassword) || !/[0-9]/.test(newPassword)) {
        showMessage('❌ Password must contain uppercase, lowercase, and number', 'error');
        return;
    }
    
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch('/api/auth/change-password', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to change password');
        }
        
        // Clear form
        document.getElementById('changePasswordForm').reset();
        document.getElementById('passwordStrength').style.display = 'none';
        
        showMessage('✅ Password changed successfully!', 'success');
        
    } catch (error) {
        console.error('Error changing password:', error);
        showMessage(`❌ ${error.message}`, 'error');
    }
}

/**
 * Handle delete all data
 */
async function handleDeleteData() {
    const confirmed = confirm(
        '⚠️ WARNING: This will permanently delete all your nutrition, workout, health check, food scan, and chat data.\n\n' +
        'Your account will remain active but all history will be lost.\n\n' +
        'Are you absolutely sure you want to continue?'
    );
    
    if (!confirmed) return;
    
    const doubleConfirm = confirm(
        'This action CANNOT be undone!\n\n' +
        'Click OK to permanently delete all your data.'
    );
    
    if (!doubleConfirm) return;
    
    // TODO: Implement delete all data endpoint
    showMessage('⚠️ Data deletion feature coming soon', 'warning');
}

/**
 * Handle delete account
 */
async function handleDeleteAccount() {
    const confirmed = confirm(
        '🚨 DANGER: This will permanently delete your account and ALL associated data!\n\n' +
        'This includes:\n' +
        '- Your profile and account\n' +
        '- All nutrition entries\n' +
        '- All workout logs\n' +
        '- All health checks\n' +
        '- All food scans\n' +
        '- All chat history\n\n' +
        'Are you absolutely sure?'
    );
    
    if (!confirmed) return;
    
    const doubleConfirm = prompt(
        'To confirm account deletion, type "DELETE" in all caps:'
    );
    
    if (doubleConfirm !== 'DELETE') {
        showMessage('Account deletion cancelled', 'info');
        return;
    }
    
    // TODO: Implement delete account endpoint
    showMessage('⚠️ Account deletion feature coming soon', 'warning');
}

/**
 * Show message to user
 */
function showMessage(message, type = 'info') {
    const container = document.getElementById('messageContainer');
    
    const messageEl = document.createElement('div');
    messageEl.className = `message message-${type}`;
    messageEl.innerHTML = `
        <span>${message}</span>
        <button class="message-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    container.appendChild(messageEl);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        messageEl.remove();
    }, 5000);
}

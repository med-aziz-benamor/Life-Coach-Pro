/**
 * Life Coach Pro - Local Storage & Data Persistence
 * Saves and restores user data across sessions
 */

// Storage keys
const STORAGE_KEYS = {
    USER_PROFILE: 'lifecoach_user_profile',
    LAST_CALCULATION: 'lifecoach_last_calculation',
    PREFERENCES: 'lifecoach_preferences',
    HISTORY: 'lifecoach_history'
};

// User Profile Management
const UserProfile = {
    // Save user profile
    save(profileData) {
        try {
            const profile = {
                ...profileData,
                lastUpdated: new Date().toISOString()
            };
            localStorage.setItem(STORAGE_KEYS.USER_PROFILE, JSON.stringify(profile));
            console.log('✅ Profile saved successfully');
            return true;
        } catch (error) {
            console.error('❌ Failed to save profile:', error);
            return false;
        }
    },

    // Load user profile
    load() {
        try {
            const profileData = localStorage.getItem(STORAGE_KEYS.USER_PROFILE);
            if (profileData) {
                return JSON.parse(profileData);
            }
            return null;
        } catch (error) {
            console.error('❌ Failed to load profile:', error);
            return null;
        }
    },

    // Update specific fields
    update(fields) {
        const currentProfile = this.load() || {};
        const updatedProfile = { ...currentProfile, ...fields };
        return this.save(updatedProfile);
    },

    // Clear profile
    clear() {
        localStorage.removeItem(STORAGE_KEYS.USER_PROFILE);
        console.log('🗑️ Profile cleared');
    },

    // Check if profile exists
    exists() {
        return localStorage.getItem(STORAGE_KEYS.USER_PROFILE) !== null;
    }
};

// Form Auto-fill functionality
const FormPersistence = {
    // Auto-fill form from saved profile
    autoFillForm(formElement) {
        const profile = UserProfile.load();
        if (!profile) return;

        const formFields = formElement.querySelectorAll('input, select, textarea');
        let filledCount = 0;

        formFields.forEach(field => {
            const fieldName = field.name || field.id;
            if (fieldName && profile[fieldName]) {
                field.value = profile[fieldName];
                filledCount++;
                
                // Add visual indication
                field.style.background = '#e8f5e9';
                setTimeout(() => {
                    field.style.background = '';
                }, 1500);
            }
        });

        if (filledCount > 0) {
            showNotification(`✅ Filled ${filledCount} fields from your profile`, 'success');
        }
    },

    // Save form data on change
    setupAutoSave(formElement) {
        const formFields = formElement.querySelectorAll('input, select, textarea');
        
        formFields.forEach(field => {
            field.addEventListener('change', () => {
                const fieldName = field.name || field.id;
                if (fieldName) {
                    UserProfile.update({ [fieldName]: field.value });
                }
            });
        });
    },

    // Extract form data
    extractFormData(formElement) {
        const formData = {};
        const fields = formElement.querySelectorAll('input, select, textarea');
        
        fields.forEach(field => {
            const fieldName = field.name || field.id;
            if (fieldName && field.value) {
                formData[fieldName] = field.value;
            }
        });
        
        return formData;
    }
};

// Calculation History
const CalculationHistory = {
    // Save calculation result
    save(calculationType, data) {
        try {
            const history = this.load();
            const entry = {
                id: Date.now(),
                type: calculationType,
                data: data,
                timestamp: new Date().toISOString()
            };
            
            history.unshift(entry);
            
            // Keep only last 50 entries
            const trimmedHistory = history.slice(0, 50);
            localStorage.setItem(STORAGE_KEYS.HISTORY, JSON.stringify(trimmedHistory));
            
            return true;
        } catch (error) {
            console.error('❌ Failed to save calculation:', error);
            return false;
        }
    },

    // Load all history
    load() {
        try {
            const historyData = localStorage.getItem(STORAGE_KEYS.HISTORY);
            return historyData ? JSON.parse(historyData) : [];
        } catch (error) {
            console.error('❌ Failed to load history:', error);
            return [];
        }
    },

    // Get recent calculations
    getRecent(count = 5) {
        const history = this.load();
        return history.slice(0, count);
    },

    // Get calculations by type
    getByType(type) {
        const history = this.load();
        return history.filter(entry => entry.type === type);
    },

    // Clear history
    clear() {
        localStorage.removeItem(STORAGE_KEYS.HISTORY);
        console.log('🗑️ History cleared');
    }
};

// User Preferences
const Preferences = {
    // Save preferences
    save(preferences) {
        try {
            localStorage.setItem(STORAGE_KEYS.PREFERENCES, JSON.stringify(preferences));
            return true;
        } catch (error) {
            console.error('❌ Failed to save preferences:', error);
            return false;
        }
    },

    // Load preferences
    load() {
        try {
            const prefsData = localStorage.getItem(STORAGE_KEYS.PREFERENCES);
            return prefsData ? JSON.parse(prefsData) : {
                theme: 'light',
                units: 'metric',
                notifications: true
            };
        } catch (error) {
            console.error('❌ Failed to load preferences:', error);
            return {};
        }
    },

    // Update specific preference
    update(key, value) {
        const prefs = this.load();
        prefs[key] = value;
        return this.save(prefs);
    },

    // Get specific preference
    get(key, defaultValue = null) {
        const prefs = this.load();
        return prefs[key] !== undefined ? prefs[key] : defaultValue;
    }
};

// Notification System
function showNotification(message, type = 'info', duration = 3000) {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <span class="notification-icon">${getNotificationIcon(type)}</span>
            <span class="notification-message">${message}</span>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    // Trigger animation
    setTimeout(() => notification.classList.add('show'), 10);
    
    // Auto remove
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => notification.remove(), 300);
    }, duration);
}

function getNotificationIcon(type) {
    const icons = {
        success: '✅',
        error: '❌',
        warning: '⚠️',
        info: 'ℹ️'
    };
    return icons[type] || icons.info;
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', () => {
    console.log('🚀 Life Coach Pro - Data Persistence Initialized');
    
    // Auto-fill forms if profile exists
    const forms = document.querySelectorAll('form[data-autofill="true"]');
    forms.forEach(form => {
        FormPersistence.autoFillForm(form);
        FormPersistence.setupAutoSave(form);
    });
    
    // Show welcome message for returning users
    if (UserProfile.exists()) {
        const profile = UserProfile.load();
        const lastUpdated = new Date(profile.lastUpdated);
        const daysSince = Math.floor((Date.now() - lastUpdated) / (1000 * 60 * 60 * 24));
        
        if (daysSince === 0) {
            console.log('👋 Welcome back! Your data has been restored.');
        } else if (daysSince === 1) {
            console.log('👋 Welcome back! Last seen yesterday.');
        } else {
            console.log(`👋 Welcome back! Last seen ${daysSince} days ago.`);
        }
    }
});

// Mobile menu toggle functionality
document.addEventListener('DOMContentLoaded', () => {
    const mobileToggle = document.querySelector('.mobile-menu-toggle');
    const navMenu = document.querySelector('.nav-menu');
    
    if (mobileToggle && navMenu) {
        mobileToggle.addEventListener('click', () => {
            navMenu.classList.toggle('mobile-active');
            const icon = mobileToggle.querySelector('i');
            if (navMenu.classList.contains('mobile-active')) {
                icon.classList.remove('fa-bars');
                icon.classList.add('fa-times');
            } else {
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });
        
        // Close menu when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.navbar')) {
                navMenu.classList.remove('mobile-active');
                const icon = mobileToggle.querySelector('i');
                icon.classList.remove('fa-times');
                icon.classList.add('fa-bars');
            }
        });
    }
});

// Export for use in other scripts
window.LifeCoach = {
    UserProfile,
    FormPersistence,
    CalculationHistory,
    Preferences,
    showNotification
};

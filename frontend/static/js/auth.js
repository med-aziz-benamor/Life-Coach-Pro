/**
 * Authentication utility functions
 * Used across all pages to manage user authentication state
 */

// Check if user is authenticated
async function checkAuthStatus() {
    try {
        const response = await fetch('/api/auth/check', {
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            return data.authenticated ? data.user : null;
        }
        return null;
    } catch (error) {
        console.error('Auth check failed:', error);
        return null;
    }
}

// Update navigation based on auth status
async function updateNavigation() {
    const user = await checkAuthStatus();
    const navMenu = document.querySelector('.nav-menu');
    
    if (!navMenu) return;
    
    // Remove existing auth links (if any)
    const existingAuthLinks = navMenu.querySelectorAll('.auth-link, .user-menu');
    existingAuthLinks.forEach(link => link.remove());
    
    if (user) {
        // User is logged in - create user menu
        const userMenuItem = document.createElement('li');
        userMenuItem.className = 'auth-link user-menu';
        userMenuItem.innerHTML = `
            <span class="user-greeting">👋 ${user.username}</span>
            <div class="dropdown">
                <a href="/profile">Profile</a>
                <a href="/my-dashboard">Dashboard</a>
                <a href="#" onclick="logout(); return false;">Logout</a>
            </div>
        `;
        navMenu.appendChild(userMenuItem);
    } else {
        // User is not logged in - create login/register links
        const loginMenuItem = document.createElement('li');
        loginMenuItem.className = 'auth-link';
        loginMenuItem.innerHTML = '<a href="/login" class="nav-link">Login</a>';
        
        const registerMenuItem = document.createElement('li');
        registerMenuItem.className = 'auth-link';
        registerMenuItem.innerHTML = '<a href="/register" class="nav-link btn-register">Register</a>';
        
        navMenu.appendChild(loginMenuItem);
        navMenu.appendChild(registerMenuItem);
    }
}

// Logout function
async function logout() {
    try {
        await fetch('/api/auth/logout', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${localStorage.getItem('auth_token')}`
            }
        });
    } catch (error) {
        console.error('Logout request failed:', error);
    }
    
    // Clear local storage
    localStorage.removeItem('auth_token');
    
    // Redirect to home
    window.location.href = '/';
}

// Get current user
async function getCurrentUser() {
    return await checkAuthStatus();
}

// Require authentication (redirect to login if not authenticated)
async function requireAuth() {
    const user = await checkAuthStatus();
    if (!user) {
        // Save current page to redirect back after login
        localStorage.setItem('redirect_after_login', window.location.pathname);
        window.location.href = '/login';
        return null;
    }
    return user;
}

// Save data with authentication
async function saveWithAuth(endpoint, data) {
    const token = localStorage.getItem('auth_token');
    
    if (!token) {
        console.log('No authentication token, skipping save');
        return null;
    }
    
    try {
        const response = await fetch(endpoint, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(data)
        });
        
        if (response.ok) {
            return await response.json();
        } else {
            console.error('Save failed:', response.status);
            return null;
        }
    } catch (error) {
        console.error('Save error:', error);
        return null;
    }
}

// Initialize auth on page load
document.addEventListener('DOMContentLoaded', () => {
    updateNavigation();
    
    // Check for redirect after login
    const redirectPath = localStorage.getItem('redirect_after_login');
    if (redirectPath && redirectPath !== '/login' && redirectPath !== '/register') {
        localStorage.removeItem('redirect_after_login');
        // Only redirect if we're on login/register page
        if (window.location.pathname === '/login' || window.location.pathname === '/register') {
            window.location.href = redirectPath;
        }
    }
});

// Agent Monitor Dashboard JavaScript

let autoRefreshEnabled = true;
let refreshInterval = null;
let eventCounts = {
    identity: 0,
    credit: 0,
    trust: 0,
    risk: 0
};
let currentFilter = 'all';

// Initialize
document.addEventListener('DOMContentLoaded', function() {
    console.log('🎮 Agent Monitor initialized');
    loadSystemMetrics();
    loadRecentEvents();
    startAutoRefresh();
    
    // Setup filter buttons
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentFilter = this.dataset.agent;
            filterEvents();
        });
    });
});

// Auto-refresh
function startAutoRefresh() {
    if (refreshInterval) clearInterval(refreshInterval);
    
    refreshInterval = setInterval(() => {
        if (autoRefreshEnabled) {
            loadRecentEvents();
            loadSystemMetrics();
        }
    }, 3000); // Refresh every 3 seconds
}

function toggleAutoRefresh() {
    autoRefreshEnabled = !autoRefreshEnabled;
    const btn = document.getElementById('autoRefreshBtn');
    btn.textContent = autoRefreshEnabled ? '▶️' : '⏸️';
    btn.title = autoRefreshEnabled ? 'Pause Auto-refresh' : 'Resume Auto-refresh';
}

// Load system metrics
async function loadSystemMetrics() {
    try {
        const response = await fetch('/api/futc/metrics');
        if (response.ok) {
            const data = await response.json();
            updateMetrics(data);
        }
    } catch (error) {
        console.error('Error loading metrics:', error);
    }
}

function updateMetrics(data) {
    document.getElementById('total-users').textContent = data.total_users || 0;
    document.getElementById('total-transactions').textContent = data.total_transactions || 0;
    document.getElementById('blocked-users').textContent = data.blocked_users || 0;
    document.getElementById('bot-detections').textContent = data.bot_detections || 0;
}

// Load recent events
async function loadRecentEvents() {
    try {
        const response = await fetch('/api/futc/events?limit=50');
        if (response.ok) {
            const data = await response.json();
            displayEvents(data.events || []);
            updateAgentStats(data.events || []);
        }
    } catch (error) {
        console.error('Error loading events:', error);
    }
}

function updateAgentStats(events) {
    const counts = {
        identity: 0,
        credit: 0,
        trust: 0,
        risk: 0
    };
    
    events.forEach(event => {
        const agent = detectAgent(event.type);
        if (counts[agent] !== undefined) {
            counts[agent]++;
        }
    });
    
    // Update counts and trigger pulse animation
    Object.keys(counts).forEach(agent => {
        const oldCount = eventCounts[agent];
        const newCount = counts[agent];
        
        if (newCount > oldCount) {
            triggerAgentPulse(agent);
        }
        
        eventCounts[agent] = newCount;
        document.getElementById(`${agent}-events`).textContent = `${newCount} events`;
    });
}

function triggerAgentPulse(agent) {
    const pulse = document.getElementById(`${agent}-pulse`);
    if (pulse) {
        pulse.classList.remove('active');
        setTimeout(() => pulse.classList.add('active'), 10);
        setTimeout(() => pulse.classList.remove('active'), 600);
    }
}

function detectAgent(eventType) {
    if (eventType.includes('Identity') || eventType.includes('User') || eventType.includes('Visitor')) {
        return 'identity';
    } else if (eventType.includes('Credit') || eventType.includes('Transaction')) {
        return 'credit';
    } else if (eventType.includes('Trust')) {
        return 'trust';
    } else if (eventType.includes('Risk') || eventType.includes('Abuse') || eventType.includes('Blocked')) {
        return 'risk';
    }
    return 'identity';
}

function displayEvents(events) {
    const timeline = document.getElementById('timeline');
    const emptyState = timeline.querySelector('.empty-state');
    
    if (events.length === 0) {
        if (!emptyState) {
            timeline.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">📡</div>
                    <p>Waiting for agent events...</p>
                    <small>Events will appear here in real-time</small>
                </div>
            `;
        }
        return;
    }
    
    if (emptyState) {
        emptyState.remove();
    }
    
    // Clear and rebuild
    timeline.innerHTML = '';
    
    events.reverse().forEach((event, index) => {
        const agent = detectAgent(event.type);
        
        const eventItem = document.createElement('div');
        eventItem.className = `event-item ${agent}`;
        eventItem.dataset.agent = agent;
        eventItem.style.animationDelay = `${index * 0.05}s`;
        
        const icon = getAgentIcon(agent);
        const details = formatEventDetails(event);
        
        eventItem.innerHTML = `
            <div class="event-header">
                <div class="event-title">
                    <span>${icon}</span>
                    <span>${event.type}</span>
                    <span class="event-badge">${agent.toUpperCase()}</span>
                </div>
                <div class="event-time">${formatTime(event.timestamp)}</div>
            </div>
            <div class="event-content">
                ${event.description || 'Processing event...'}
            </div>
            ${details ? `<div class="event-details">${details}</div>` : ''}
        `;
        
        timeline.appendChild(eventItem);
    });
    
    filterEvents();
}

function getAgentIcon(agent) {
    const icons = {
        identity: '🔐',
        credit: '💳',
        trust: '⭐',
        risk: '🛡️'
    };
    return icons[agent] || '📊';
}

function formatEventDetails(event) {
    if (!event.data) return '';
    
    const data = event.data;
    let details = '';
    
    if (data.user_uuid) {
        details += `<div class="event-detail-item"><strong>User:</strong> ${data.user_uuid.substring(0, 8)}...</div>`;
    }
    
    if (data.credits_consumed !== undefined) {
        details += `<div class="event-detail-item"><strong>Credits:</strong> -${data.credits_consumed}</div>`;
    }
    
    if (data.new_balance !== undefined) {
        details += `<div class="event-detail-item"><strong>Balance:</strong> ${data.new_balance}</div>`;
    }
    
    if (data.score_change) {
        details += `<div class="event-detail-item"><strong>Trust Score:</strong> ${data.score_change}</div>`;
    }
    
    if (data.suspicion_score !== undefined) {
        details += `<div class="event-detail-item"><strong>Suspicion:</strong> ${data.suspicion_score} points</div>`;
    }
    
    if (data.flags && data.flags.length > 0) {
        details += `<div class="event-detail-item"><strong>Flags:</strong> ${data.flags.join(', ')}</div>`;
    }
    
    if (data.abuse_type) {
        details += `<div class="event-detail-item"><strong>Abuse Type:</strong> ${data.abuse_type}</div>`;
    }
    
    return details;
}

function formatTime(timestamp) {
    if (!timestamp) return 'Now';
    
    const date = new Date(timestamp);
    const now = new Date();
    const diff = Math.floor((now - date) / 1000); // seconds
    
    if (diff < 60) return 'Just now';
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    
    return date.toLocaleTimeString();
}

function filterEvents() {
    const events = document.querySelectorAll('.event-item');
    
    events.forEach(event => {
        if (currentFilter === 'all' || event.dataset.agent === currentFilter) {
            event.style.display = 'block';
        } else {
            event.style.display = 'none';
        }
    });
}

// Clear logs
function clearLogs() {
    if (confirm('Clear all events from the timeline?')) {
        document.getElementById('timeline').innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">📡</div>
                <p>Timeline cleared</p>
                <small>New events will appear here</small>
            </div>
        `;
        
        Object.keys(eventCounts).forEach(agent => {
            eventCounts[agent] = 0;
            document.getElementById(`${agent}-events`).textContent = '0 events';
        });
    }
}

// Download logs
function downloadLogs() {
    const logContent = document.getElementById('log-content').textContent;
    const blob = new Blob([logContent], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `futc-logs-${new Date().toISOString()}.txt`;
    a.click();
    URL.revokeObjectURL(url);
}

// Simulate real-time updates (for demo)
function simulateEvent(agent, type, data) {
    const event = {
        type: type,
        timestamp: new Date().toISOString(),
        description: `Simulated ${agent} agent event`,
        data: data
    };
    
    triggerAgentPulse(agent);
    
    const timeline = document.getElementById('timeline');
    const emptyState = timeline.querySelector('.empty-state');
    if (emptyState) emptyState.remove();
    
    const eventItem = document.createElement('div');
    eventItem.className = `event-item ${agent}`;
    eventItem.dataset.agent = agent;
    
    const icon = getAgentIcon(agent);
    const details = formatEventDetails(event);
    
    eventItem.innerHTML = `
        <div class="event-header">
            <div class="event-title">
                <span>${icon}</span>
                <span>${type}</span>
                <span class="event-badge">${agent.toUpperCase()}</span>
            </div>
            <div class="event-time">Just now</div>
        </div>
        <div class="event-content">
            ${event.description}
        </div>
        ${details ? `<div class="event-details">${details}</div>` : ''}
    `;
    
    timeline.insertBefore(eventItem, timeline.firstChild);
    
    eventCounts[agent]++;
    document.getElementById(`${agent}-events`).textContent = `${eventCounts[agent]} events`;
}

// Chat functionality for Life Coach Pro

let chatHistory = [];
let isAuthenticated = false;

// Check authentication status
function checkAuth() {
    const token = localStorage.getItem('auth_token');
    isAuthenticated = !!token;
    
    // Show/hide auth banner
    const authBanner = document.getElementById('authBanner');
    const historyToggle = document.getElementById('historyToggle');
    
    if (!isAuthenticated && authBanner) {
        authBanner.style.display = 'block';
    }
    
    if (isAuthenticated && historyToggle) {
        historyToggle.style.display = 'flex';
        loadChatHistory();
    }
}

// Load chat history from API
async function loadChatHistory() {
    if (!isAuthenticated) return;
    
    try {
        const token = localStorage.getItem('auth_token');
        const response = await fetch('/api/data/chat', {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            if (data.data && data.data.length > 0) {
                displayChatHistory(data.data);
            }
        }
    } catch (error) {
        console.error('Error loading chat history:', error);
    }
}

// Display chat history in sidebar
function displayChatHistory(chats) {
    const historyContent = document.getElementById('historyContent');
    
    if (!chats || chats.length === 0) {
        historyContent.innerHTML = `
            <div class="no-history">
                <i class="fas fa-inbox"></i>
                <p>No chat history yet. Start a conversation!</p>
            </div>
        `;
        return;
    }
    
    historyContent.innerHTML = chats.map(chat => {
        const date = new Date(chat.created_at || chat.timestamp);
        const formattedDate = date.toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
        
        return `
            <div class="history-item">
                <div class="history-timestamp">${formattedDate}</div>
                <div class="history-question">Q: ${chat.user_message}</div>
                <div class="history-answer">A: ${chat.bot_response}</div>
            </div>
        `;
    }).join('');
}

// Save chat message to database
async function saveChatMessage(question, response) {
    if (!isAuthenticated) return;
    
    try {
        const token = localStorage.getItem('auth_token');
        const saveResponse = await fetch('/api/data/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify({
                user_message: question,
                bot_response: response
            })
        });
        
        if (saveResponse.ok) {
            showMessage('Chat saved to history', 'success');
            loadChatHistory(); // Refresh history
        }
    } catch (error) {
        console.error('Error saving chat:', error);
    }
}

async function sendMessage(event) {
    event.preventDefault();
    
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message) return;
    
    // Add user message to chat
    addMessage(message, 'user');
    input.value = '';
    
    // Disable send button
    const sendBtn = document.getElementById('sendBtn');
    sendBtn.disabled = true;
    sendBtn.textContent = 'Thinking...';
    
    // Show typing indicator
    showTypingIndicator();
    
    try {
        // ✅ PROACTIVE CREDIT CHECK - Check credits BEFORE sending request
        if (typeof futc !== 'undefined' && futc && futc.userUUID) {
            // Determine complexity based on message length
            const actionType = message.length > 100 ? 'ChatbotQueryComplex' : 'ChatbotQuerySimple';
            
            // Check if user has enough credits
            const creditApproved = await futc.consumeCredits(actionType, {
                query_length: message.length,
                message: message.substring(0, 50)
            });
            
            if (!creditApproved) {
                // Insufficient credits - consumeCredits already showed checkout modal
                hideTypingIndicator();
                sendBtn.disabled = false;
                sendBtn.textContent = 'Send';
                return;
            }
            
            console.log('✅ FUTC: Credits approved, proceeding with chat request');
        } else {
            console.warn('⚠️ FUTC not initialized. Proceeding without credit check.');
        }
        
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                message: message,
                user_uuid: futc && futc.userUUID ? futc.userUUID : null,  // Add FUTC user UUID
                use_rag: true,
                max_tokens: 200,
                temperature: 0.7
            })
        });
        
        const data = await response.json();
        
        // Handle insufficient credits (402 Payment Required)
        if (response.status === 402) {
            hideTypingIndicator();
            console.warn('Insufficient credits:', data);
            
            // Show error message to user
            addMessage(`⚠️ Insufficient credits! You need ${data.required || 1} credit(s) to use the chatbot. Current balance: ${data.balance || 0}`, 'bot');
            
            // Show checkout modal if FUTC is available
            if (futc && typeof futc.showCheckout === 'function') {
                await futc.showCheckout();
            }
            
            return;
        }
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        // Remove typing indicator
        hideTypingIndicator();
        
        // Add bot response
        addMessage(data.response, 'bot');
        
        // Store in local history
        chatHistory.push({
            user: message,
            bot: data.response,
            timestamp: new Date().toISOString()
        });
        
        // Save to database if authenticated
        if (isAuthenticated) {
            await saveChatMessage(message, data.response);
        }
        
    } catch (error) {
        console.error('Error:', error);
        hideTypingIndicator();
        addMessage('Sorry, I encountered an error. The AI model might still be loading. Please try again in a moment.', 'bot');
    } finally {
        sendBtn.disabled = false;
        sendBtn.textContent = 'Send';
    }
}

function addMessage(text, sender) {
    const messagesContainer = document.getElementById('chatMessages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${sender}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = sender === 'user' ? '👤' : '🤖';
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    // For bot messages, render HTML. For user messages, keep as text
    if (sender === 'bot') {
        content.innerHTML = text;
    } else {
        content.textContent = text;
    }
    
    if (sender === 'user') {
        messageDiv.appendChild(content);
        messageDiv.appendChild(avatar);
    } else {
        messageDiv.appendChild(avatar);
        messageDiv.appendChild(content);
    }
    
    messagesContainer.appendChild(messageDiv);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showTypingIndicator() {
    const messagesContainer = document.getElementById('chatMessages');
    
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot';
    typingDiv.id = 'typingIndicator';
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = '🤖';
    
    const indicator = document.createElement('div');
    indicator.className = 'typing-indicator active';
    indicator.innerHTML = `
        <div class="typing-dots">
            <span></span>
            <span></span>
            <span></span>
        </div>
    `;
    
    typingDiv.appendChild(avatar);
    typingDiv.appendChild(indicator);
    messagesContainer.appendChild(typingDiv);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function hideTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

function sendQuickQuestion(question) {
    const input = document.getElementById('messageInput');
    input.value = question;
    // Call sendMessage directly with a synthetic event
    const form = document.getElementById('chatForm');
    const syntheticEvent = new Event('submit', { cancelable: true, bubbles: true });
    sendMessage(syntheticEvent);
}

// Show message toast
function showMessage(message, type = 'info') {
    const container = document.getElementById('messageContainer');
    if (!container) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message-toast ${type}`;
    messageDiv.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        <span>${message}</span>
    `;
    
    container.appendChild(messageDiv);
    
    setTimeout(() => {
        messageDiv.classList.add('show');
    }, 10);
    
    setTimeout(() => {
        messageDiv.classList.remove('show');
        setTimeout(() => messageDiv.remove(), 300);
    }, 3000);
}

// Setup form submission handler
document.addEventListener('DOMContentLoaded', function() {
    // Check authentication
    checkAuth();
    
    const chatForm = document.getElementById('chatForm');
    if (chatForm) {
        chatForm.addEventListener('submit', sendMessage);
    }
    
    // Allow Enter key to send message
    const input = document.getElementById('messageInput');
    if (input) {
        input.addEventListener('keypress', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                const syntheticEvent = new Event('submit', { cancelable: true, bubbles: true });
                sendMessage(syntheticEvent);
            }
        });
    }
    
    // History toggle
    const historyToggle = document.getElementById('historyToggle');
    const historySidebar = document.getElementById('historySidebar');
    const closeHistory = document.getElementById('closeHistory');
    
    if (historyToggle) {
        historyToggle.addEventListener('click', () => {
            historySidebar.classList.add('open');
        });
    }
    
    if (closeHistory) {
        closeHistory.addEventListener('click', () => {
            historySidebar.classList.remove('open');
        });
    }
    
    // Close sidebar when clicking outside
    document.addEventListener('click', (e) => {
        if (historySidebar && historySidebar.classList.contains('open')) {
            if (!historySidebar.contains(e.target) && e.target !== historyToggle) {
                historySidebar.classList.remove('open');
            }
        }
    });
});

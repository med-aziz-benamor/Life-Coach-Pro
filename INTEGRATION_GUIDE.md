# FUTC Integration Guide - 24-Hour Hackathon
## Step-by-Step Instructions for Adding FUTC to Your Fitness Platform

---

## ⚡ Quick Start (30 Minutes to Working Demo)

Follow these steps to get FUTC running on your existing platform:

### Step 1: Install Dependencies (5 min)

```bash
# No additional Python packages needed beyond your existing requirements
# FUTC uses SQLAlchemy, Flask, and standard library only
```

### Step 2: Add Files to Your Project (10 min)

```bash
# Create new directories
mkdir -p agents/
mkdir -p ledger/
mkdir -p utils/

# Copy FUTC files
# Database models
cp futc_models.py models/futc_models.py

# Agent system
cp base_agent.py agents/base_agent.py
cp futc_agents.py agents/futc_agents.py
cp futc_orchestrator.py agents/futc_orchestrator.py

# Routes
cp futc_routes.py routes/futc_routes.py

# Frontend
cp futc-client.js static/js/futc-client.js
```

### Step 3: Initialize Database (5 min)

Add to your `app.py` or main Flask file:

```python
from models.futc_models import init_futc_db

# After creating your Flask app:
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///your_database.db'

# Initialize FUTC database tables
init_futc_db(app)
```

Run database migration:

```bash
# This will create FUTC tables
python -c "from app import app, db; db.create_all()"
```

### Step 4: Register FUTC Routes (2 min)

In your `app.py`:

```python
from routes.futc_routes import register_futc_routes

# After creating Flask app:
register_futc_routes(app)
```

### Step 5: Add Credit Meter to Your Templates (5 min)

In your base template (e.g., `templates/base.html`), add:

```html
<!-- FUTC Credit Meter (always visible) -->
<div id="credit-meter" class="futc-credit-meter" style="position: fixed; top: 20px; right: 20px; z-index: 1000;">
    <div style="display: flex; align-items: center; gap: 10px; background: white; padding: 10px 15px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
        <div style="font-size: 24px;">💳</div>
        <div>
            <div style="font-size: 12px; color: #666;">Credits</div>
            <div style="font-size: 20px; font-weight: bold;" id="credit-balance">--</div>
        </div>
        <div style="width: 100px; height: 8px; background: #e5e7eb; border-radius: 4px; overflow: hidden;">
            <div id="credit-fill" style="width: 100%; height: 100%; background: #10b981; transition: width 0.3s;"></div>
        </div>
    </div>
</div>

<!-- FUTC Trust Indicator -->
<div id="trust-indicator" style="position: fixed; top: 80px; right: 20px; width: 12px; height: 12px; border-radius: 50%; background: #f59e0b; z-index: 1000;" title="Trust Level"></div>

<!-- Load FUTC Client -->
<script src="{{ url_for('static', filename='js/futc-client.js') }}"></script>
<script>
    // Initialize FUTC when page loads
    let futc;
    
    document.addEventListener('DOMContentLoaded', async () => {
        futc = new FUTCClient();
        await futc.initialize();
    });
</script>
```

### Step 6: Gate Your Premium Features (3 min)

**Option A: Frontend Gating (Recommended for MVP)**

Wrap your premium feature calls:

```javascript
// Before calling chatbot
async function askChatbot(query) {
    // Consume credits first
    const approved = await futc.consumeCredits('ChatbotQuerySimple', {
        query_length: query.length
    });
    
    if (!approved) {
        console.log('Credits depleted - checkout shown');
        return; // Checkout modal will appear automatically
    }
    
    // Credits approved - proceed with original function
    const response = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            query: query,
            user_uuid: futc.userUUID  // Pass user UUID
        })
    });
    
    // ... handle response
}
```

**Option B: Backend Gating (More Secure)**

Modify your existing routes:

```python
# In routes/chat_routes.py
from agents.futc_orchestrator import get_orchestrator

@chat_bp.route('/chat', methods=['POST'])
def chat():
    user_uuid = request.json.get('user_uuid')
    query = request.json.get('query')
    
    # FUTC: Check and consume credits
    futc = get_orchestrator()
    credit_check = futc.check_and_consume_credits(
        user_uuid=user_uuid,
        action_type='ChatbotQuerySimple',
        metadata={'query_length': len(query)}
    )
    
    if not credit_check['approved']:
        return jsonify({
            'error': 'insufficient_credits',
            'balance': credit_check['balance'],
            'trust_level': credit_check['trust_level']
        }), 402  # Payment Required
    
    # Original chatbot logic continues...
    response = chatbot_service.get_response(query)
    return jsonify({'response': response})
```

---

## 🎯 Feature Integration Examples

### Integrating with Chatbot

```python
# In routes/chat_routes.py

from agents.futc_orchestrator import get_orchestrator

@chat_bp.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_uuid = data.get('user_uuid')
    query = data.get('query')
    
    # Determine complexity
    complexity = 'ChatbotQueryComplex' if len(query) > 100 else 'ChatbotQuerySimple'
    
    # Check credits
    futc = get_orchestrator()
    credit_result = futc.check_and_consume_credits(
        user_uuid=user_uuid,
        action_type=complexity,
        metadata={'query_length': len(query)}
    )
    
    if not credit_result['approved']:
        return jsonify(credit_result), 402
    
    # Proceed with chatbot
    response = your_chatbot_function(query)
    
    return jsonify({
        'response': response,
        'credits_remaining': credit_result['balance']
    })
```

### Integrating with Nutrition Calculator

```python
# In routes/nutrition_routes.py

@nutrition_bp.route('/calculate', methods=['POST'])
def calculate_nutrition():
    data = request.json
    user_uuid = data.get('user_uuid')
    
    # Check credits
    futc = get_orchestrator()
    credit_result = futc.check_and_consume_credits(
        user_uuid=user_uuid,
        action_type='NutritionPlan'
    )
    
    if not credit_result['approved']:
        return jsonify(credit_result), 402
    
    # Proceed with nutrition calculation
    result = calculate_nutrition_plan(data)
    
    return jsonify(result)
```

### Integrating with Workout Planner

```python
# In routes/workout_routes.py

@workout_bp.route('/generate-plan', methods=['POST'])
def generate_workout_plan():
    data = request.json
    user_uuid = data.get('user_uuid')
    
    # Check credits
    futc = get_orchestrator()
    credit_result = futc.check_and_consume_credits(
        user_uuid=user_uuid,
        action_type='WorkoutPlan'
    )
    
    if not credit_result['approved']:
        return jsonify(credit_result), 402
    
    # Proceed with workout plan generation
    plan = generate_plan(data)
    
    return jsonify(plan)
```

---

## 🎨 Frontend Examples

### Complete HTML Template with FUTC

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>AI Fitness Coach - FUTC Demo</title>
    <style>
        /* FUTC Styles */
        .futc-credit-meter {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
        }
        
        .futc-modal {
            display: block;
            position: fixed;
            z-index: 9999;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        
        .futc-modal-content {
            background-color: white;
            margin: 10% auto;
            padding: 30px;
            border-radius: 12px;
            width: 80%;
            max-width: 600px;
        }
        
        .futc-package {
            display: inline-block;
            margin: 10px;
            padding: 20px;
            border: 2px solid #e5e7eb;
            border-radius: 8px;
            text-align: center;
        }
        
        .futc-package.recommended {
            border-color: #10b981;
            background-color: #f0fdf4;
        }
        
        .futc-package button {
            margin-top: 10px;
            padding: 10px 20px;
            background: #10b981;
            color: white;
            border: none;
            border-radius: 6px;
            cursor: pointer;
        }
    </style>
</head>
<body>
    <!-- FUTC Credit Meter -->
    <div id="credit-meter" class="futc-credit-meter">
        <div style="display: flex; align-items: center; gap: 10px; background: white; padding: 10px 15px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
            <div style="font-size: 24px;">💳</div>
            <div>
                <div style="font-size: 12px; color: #666;">Credits</div>
                <div style="font-size: 20px; font-weight: bold;" id="credit-balance">50</div>
            </div>
            <div style="width: 100px; height: 8px; background: #e5e7eb; border-radius: 4px; overflow: hidden;">
                <div id="credit-fill" style="width: 100%; height: 100%; background: #10b981; transition: width 0.3s;"></div>
            </div>
        </div>
    </div>
    
    <!-- Trust Indicator -->
    <div id="trust-indicator" style="position: fixed; top: 80px; right: 20px; width: 12px; height: 12px; border-radius: 50%; background: #f59e0b; z-index: 1000;"></div>
    
    <!-- Your Existing Content -->
    <div class="container">
        <h1>AI Fitness Coach</h1>
        
        <div class="chatbot-section">
            <input type="text" id="chat-input" placeholder="Ask me anything about fitness...">
            <button onclick="askChatbot()">Send</button>
        </div>
        
        <div id="chat-response"></div>
    </div>
    
    <!-- Load FUTC Client -->
    <script src="/static/js/futc-client.js"></script>
    
    <script>
        // Initialize FUTC
        let futc;
        
        document.addEventListener('DOMContentLoaded', async () => {
            futc = new FUTCClient({
                onCreditChange: (balance, consumed) => {
                    console.log(`Credits updated: ${balance} (consumed: ${consumed})`);
                },
                onCheckout: (config) => {
                    console.log('Checkout triggered with friction:', config.friction_level);
                }
            });
            
            await futc.initialize();
        });
        
        // Chatbot function with FUTC integration
        async function askChatbot() {
            const input = document.getElementById('chat-input').value;
            
            if (!input.trim()) return;
            
            // Consume credits BEFORE calling API
            const approved = await futc.consumeCredits('ChatbotQuerySimple', {
                query_length: input.length
            });
            
            if (!approved) {
                console.log('Credits depleted - checkout modal shown');
                return;
            }
            
            // Proceed with chatbot call
            const response = await fetch('/chat', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    query: input,
                    user_uuid: futc.userUUID
                })
            });
            
            const data = await response.json();
            
            if (response.status === 402) {
                // Handle insufficient credits on backend
                await futc.showCheckout();
            } else {
                // Display response
                document.getElementById('chat-response').innerHTML = data.response;
            }
        }
    </script>
</body>
</html>
```

---

## 🧪 Testing Your Integration

### Test 1: New User Flow

```bash
# Open browser console
# Navigate to your site
# Check console for FUTC initialization:
✅ FUTC: New user initialized abc-123-def
   Credits: 50 | Trust: 50.0 (MEDIUM)
```

### Test 2: Credit Consumption

```javascript
// In browser console
await futc.consumeCredits('ChatbotQuerySimple');
// Should see:
💳 FUTC: Credits consumed | -1 | Balance: 49
```

### Test 3: Checkout Trigger

```javascript
// Manually set balance to 0 (for testing)
futc.creditBalance = 0;
await futc.consumeCredits('ChatbotQuerySimple');
// Should show checkout modal
```

### Test 4: Verify Backend

```bash
# Test init endpoint
curl -X POST http://localhost:5000/api/futc/init \
  -H "Content-Type: application/json" \
  -d '{"fingerprint": {"user_agent": "test"}}'

# Test consume endpoint
curl -X POST http://localhost:5000/api/futc/consume \
  -H "Content-Type: application/json" \
  -d '{
    "user_uuid": "YOUR_UUID_HERE",
    "action_type": "ChatbotQuerySimple",
    "metadata": {}
  }'

# Test status endpoint
curl http://localhost:5000/api/futc/status/YOUR_UUID_HERE
```

---

## 📊 Monitoring & Debugging

### Check FUTC Status

Add a debug panel to your page:

```html
<div id="futc-debug" style="position: fixed; bottom: 10px; left: 10px; background: white; padding: 10px; border: 1px solid #ccc; font-family: monospace; font-size: 12px;">
    <div>User: <span id="debug-uuid">--</span></div>
    <div>Credits: <span id="debug-credits">--</span></div>
    <div>Trust: <span id="debug-trust">--</span></div>
    <div>Level: <span id="debug-level">--</span></div>
    <button onclick="showFUTCStatus()">Refresh</button>
</div>

<script>
async function showFUTCStatus() {
    const status = await futc.getUserStatus();
    document.getElementById('debug-uuid').textContent = futc.userUUID;
    document.getElementById('debug-credits').textContent = futc.creditBalance;
    document.getElementById('debug-trust').textContent = futc.trustScore.toFixed(1);
    document.getElementById('debug-level').textContent = futc.trustLevel;
}

// Auto-refresh every 5 seconds
setInterval(showFUTCStatus, 5000);
</script>
```

### View Ledger

```bash
# Python shell
python
>>> from app import app, db
>>> from models.futc_models import LedgerBlock
>>> with app.app_context():
...     result = LedgerBlock.verify_chain()
...     print(result)
```

### Analytics Dashboard

Access: `http://localhost:5000/api/futc/analytics`

Returns:
```json
{
  "success": true,
  "analytics": {
    "total_users": 42,
    "total_transactions": 234,
    "trust_distribution": {
      "high": 12,
      "medium": 25,
      "low": 5
    },
    "abuse_metrics": {
      "flagged_users": 3,
      "blocked_users": 1
    }
  }
}
```

---

## 🚀 Deployment Checklist

- [ ] Database tables created (`db.create_all()`)
- [ ] FUTC routes registered in app.py
- [ ] Credit meter added to base template
- [ ] futc-client.js loaded on all pages
- [ ] Premium features wrapped with `consumeCredits()`
- [ ] Backend routes check credits before execution
- [ ] Test all scenarios (new user, returning user, checkout)
- [ ] Verify ledger integrity
- [ ] Check analytics endpoint

---

## 🎯 Demo Scenarios for Pitch

### Scenario 1: Sarah (Legitimate User)

```javascript
// Simulate Sarah's journey
// Day 1: New user
await futc.initialize(); // Gets 50 credits

// Asks 5 chatbot questions (-5 credits)
for (let i = 0; i < 5; i++) {
    await futc.consumeCredits('ChatbotQuerySimple');
}

// Generates nutrition plan (-5 credits)
await futc.consumeCredits('NutritionPlan');

// Gets workout plan (-10 credits)
await futc.consumeCredits('WorkoutPlan');

// Current: 30 credits, trust increasing

// Week later: Credits depleted, high trust
// Checkout shows LOW friction (one-click)
await futc.showCheckout();
```

### Scenario 2: Alex (Abusive User)

```javascript
// Simulate rapid abuse
for (let i = 0; i < 30; i++) {
    await futc.consumeCredits('ChatbotQuerySimple');
    // Risk agent detects pattern
    // Trust drops dramatically
}

// When credits deplete:
await futc.showCheckout();
// Shows HIGH friction (phone + CAPTCHA + review)
```

---

## ⚠️ Known Limitations (MVP)

1. **Synchronous Processing**: Agents process events synchronously. Production should use async message queues.
2. **Single-Server Ledger**: Not distributed. Use AWS QLDB or private blockchain for production.
3. **Simulated Payments**: Payment processing is mocked. Integrate Stripe/PayPal for production.
4. **In-Memory Event Bus**: Events not persisted. Use Redis Pub/Sub for production.
5. **Simple Fingerprinting**: Can be spoofed. Use device attestation APIs for production.

---

## 🎓 Next Steps After Hackathon

1. **Add ML Models**: Replace rule-based trust scoring with trained models
2. **Implement Real Payments**: Integrate Stripe or PayPal
3. **Distributed Ledger**: Deploy to blockchain or QLDB
4. **Advanced Abuse Detection**: Add anomaly detection ML
5. **Mobile App**: Build React Native companion with biometric auth
6. **Analytics Dashboard**: Full admin panel with charts

---

## 📞 Support

If you encounter issues during integration:

1. Check browser console for FUTC logs
2. Test API endpoints with curl
3. Verify database tables exist
4. Check Flask logs for errors
5. Use debug panel to monitor state

**Ready to demo!** 🎉

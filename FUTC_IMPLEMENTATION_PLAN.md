# FUTC Implementation Plan - 24-Hour Hackathon Roadmap

## 🎯 Integration Strategy

We're building FUTC as a **middleware layer** on top of your existing Flask fitness platform. This approach:
- ✅ Preserves existing features (chatbot, nutrition, workouts)
- ✅ Adds credit-gating without breaking current functionality
- ✅ Enables quick rollback if needed
- ✅ Minimal changes to existing codebase

---

## 📁 New File Structure

```
project_root/
│
├── agents/                          # NEW: Agentic AI Layer
│   ├── __init__.py
│   ├── base_agent.py               # Abstract base class
│   ├── identity_agent.py           # Anonymous fingerprinting
│   ├── credit_agent.py             # Credit allocation/consumption
│   ├── trust_agent.py              # Behavior scoring
│   ├── risk_agent.py               # Abuse detection
│   └── agent_orchestrator.py      # M2M communication hub
│
├── ledger/                         # NEW: Hash-chained audit log
│   ├── __init__.py
│   ├── blockchain_ledger.py        # Hash-chain implementation
│   └── event_types.py              # Event schemas
│
├── models/                         # EXTENDED: New DB models
│   ├── futc_models.py              # AnonymousUser, CreditTransaction, TrustScore, LedgerBlock
│   └── ... (existing models)
│
├── routes/                         # EXTENDED: New endpoints
│   ├── futc_routes.py              # Credit/trust/checkout APIs
│   └── ... (existing routes)
│
├── static/
│   ├── css/
│   │   └── futc.css                # NEW: Credit meter, checkout styles
│   └── js/
│       ├── futc-client.js          # NEW: Credit tracking, adaptive checkout
│       └── fingerprint.js          # NEW: Browser fingerprinting
│
├── templates/
│   ├── futc/                       # NEW: FUTC UI components
│   │   ├── credit_meter.html       # Credit display widget
│   │   ├── checkout_modal.html     # Adaptive payment flow
│   │   └── trust_indicator.html    # Trust level visual
│   └── ... (existing templates)
│
├── utils/                          # NEW: Helper functions
│   ├── fingerprint.py              # Server-side fingerprint validation
│   ├── credit_config.py            # Credit costs per action
│   └── trust_calculator.py         # Trust score formulas
│
└── app.py                          # MODIFIED: Register FUTC blueprints
```

---

## ⏱️ Hour-by-Hour Development Schedule

### **Hour 0-2: Foundation & Database**
- [ ] Create database models (AnonymousUser, CreditTransaction, TrustScore, LedgerBlock)
- [ ] Set up hash-chained ledger infrastructure
- [ ] Write database migration scripts
- [ ] Test ledger hash integrity

**Deliverable:** Working database schema with ledger

---

### **Hour 2-4: Agent Architecture**
- [ ] Implement base agent class with M2M event system
- [ ] Build Identity Agent (fingerprinting + anonymous user creation)
- [ ] Build Credit Agent (allocation, consumption, replenishment)
- [ ] Create agent orchestrator for event routing

**Deliverable:** 2 working agents with event communication

---

### **Hour 4-6: Trust & Risk Agents**
- [ ] Implement Trust Agent (behavior scoring algorithm)
- [ ] Implement Risk Agent (abuse detection rules)
- [ ] Connect agents to ledger for event logging
- [ ] Write unit tests for agent decision logic

**Deliverable:** Complete 4-agent system with logging

---

### **Hour 6-9: Backend API Integration**
- [ ] Create FUTC routes blueprint (`/api/futc/*`)
- [ ] Middleware: Intercept premium feature calls
- [ ] Implement credit consumption before feature execution
- [ ] Add adaptive checkout endpoint
- [ ] Mock payment processing endpoint

**Deliverable:** Working backend credit-gating system

---

### **Hour 9-12: Frontend UI Components**
- [ ] Build credit meter widget (always visible)
- [ ] Create browser fingerprinting script
- [ ] Implement adaptive checkout modal (3 friction levels)
- [ ] Add trust indicator visualization
- [ ] Wire up AJAX calls to backend

**Deliverable:** Functional UI with credit display

---

### **Hour 12-15: Integration & Demo Flow**
- [ ] Connect existing features to credit system
  - Chatbot queries consume credits
  - Nutrition plans consume credits
  - Workout plans consume credits
- [ ] Test Sarah scenario (legitimate user)
- [ ] Test Alex scenario (abusive user)
- [ ] Debug edge cases

**Deliverable:** End-to-end demo working

---

### **Hour 15-18: Polish & Testing**
- [ ] Add loading indicators and error handling
- [ ] Improve UI/UX (animations, feedback)
- [ ] Write system integration tests
- [ ] Create admin dashboard for viewing ledger
- [ ] Optimize performance

**Deliverable:** Production-quality demo

---

### **Hour 18-21: Documentation & Deployment**
- [ ] Update README with FUTC features
- [ ] Create API documentation
- [ ] Deploy to Hugging Face Spaces / Railway
- [ ] Test deployed version
- [ ] Fix deployment issues

**Deliverable:** Live demo URL

---

### **Hour 21-24: Pitch Preparation**
- [ ] Record demo video (Sarah + Alex scenarios)
- [ ] Create slide deck from documentation
- [ ] Prepare talking points
- [ ] Practice pitch (5 minutes)
- [ ] Final testing

**Deliverable:** Pitch-ready presentation

---

## 🗄️ Database Models (SQLAlchemy)

### 1. AnonymousUser
```python
class AnonymousUser(db.Model):
    __tablename__ = 'anonymous_users'
    
    id = db.Column(db.Integer, primary_key=True)
    user_uuid = db.Column(db.String(36), unique=True, nullable=False)
    fingerprint_hash = db.Column(db.String(64), index=True)
    
    # Credit management
    credit_balance = db.Column(db.Integer, default=50)
    total_credits_granted = db.Column(db.Integer, default=50)
    total_credits_consumed = db.Column(db.Integer, default=0)
    
    # Trust metrics
    trust_score = db.Column(db.Float, default=50.0)
    trust_level = db.Column(db.String(10), default='MEDIUM')  # HIGH/MEDIUM/LOW
    
    # Identity metadata
    identity_confidence = db.Column(db.Float, default=80.0)
    abuse_flags = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('CreditTransaction', backref='user', lazy='dynamic')
    trust_history = db.relationship('TrustScore', backref='user', lazy='dynamic')
```

### 2. CreditTransaction
```python
class CreditTransaction(db.Model):
    __tablename__ = 'credit_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_uuid = db.Column(db.String(36), db.ForeignKey('anonymous_users.user_uuid'))
    
    # Transaction details
    action_type = db.Column(db.String(50))  # 'ChatbotQuery', 'NutritionPlan', etc.
    credits_consumed = db.Column(db.Integer)
    balance_before = db.Column(db.Integer)
    balance_after = db.Column(db.Integer)
    
    # Context
    action_metadata = db.Column(db.JSON)  # Store action-specific data
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Ledger integration
    ledger_block_id = db.Column(db.Integer, db.ForeignKey('ledger_blocks.id'))
```

### 3. TrustScore
```python
class TrustScore(db.Model):
    __tablename__ = 'trust_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    user_uuid = db.Column(db.String(36), db.ForeignKey('anonymous_users.user_uuid'))
    
    # Score tracking
    score_before = db.Column(db.Float)
    score_after = db.Column(db.Float)
    change_reason = db.Column(db.String(100))
    
    # Contributing factors
    interaction_quality = db.Column(db.Float, default=0.0)
    usage_consistency = db.Column(db.Float, default=0.0)
    feature_diversity = db.Column(db.Float, default=0.0)
    abuse_penalty = db.Column(db.Float, default=0.0)
    
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
```

### 4. LedgerBlock
```python
class LedgerBlock(db.Model):
    __tablename__ = 'ledger_blocks'
    
    id = db.Column(db.Integer, primary_key=True)
    block_index = db.Column(db.Integer, unique=True)
    
    # Block data
    events = db.Column(db.JSON)  # List of events in this block
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Hash chain
    previous_hash = db.Column(db.String(64))
    current_hash = db.Column(db.String(64), unique=True)
    
    # Relationships
    transactions = db.relationship('CreditTransaction', backref='ledger_block', lazy='dynamic')
```

---

## 🤖 Agent Pseudocode

### Identity Agent
```python
class IdentityAgent(BaseAgent):
    def process(self, event):
        if event.type == 'NewVisitor':
            fingerprint = event.data['fingerprint']
            fingerprint_hash = self.hash_fingerprint(fingerprint)
            
            # Check if returning user
            existing_user = AnonymousUser.query.filter_by(
                fingerprint_hash=fingerprint_hash
            ).first()
            
            if existing_user:
                if existing_user.abuse_flags > 0:
                    return self.emit('IdentityCreated', {
                        'user_uuid': existing_user.user_uuid,
                        'identity_confidence': 30,
                        'initial_credits': 10  # Reduced for flagged users
                    })
                else:
                    return self.emit('ReturningUser', {
                        'user_uuid': existing_user.user_uuid,
                        'identity_confidence': 90
                    })
            else:
                new_user = AnonymousUser(
                    user_uuid=str(uuid.uuid4()),
                    fingerprint_hash=fingerprint_hash,
                    identity_confidence=80.0
                )
                db.session.add(new_user)
                db.session.commit()
                
                return self.emit('IdentityCreated', {
                    'user_uuid': new_user.user_uuid,
                    'identity_confidence': 80,
                    'initial_credits': 50
                })
```

### Credit Agent
```python
class CreditAgent(BaseAgent):
    CREDIT_COSTS = {
        'ChatbotQuerySimple': 1,
        'ChatbotQueryComplex': 3,
        'NutritionPlan': 5,
        'WorkoutPlan': 10,
        'ExerciseRecommendation': 3
    }
    
    def process(self, event):
        if event.type == 'FeatureRequest':
            user = AnonymousUser.query.filter_by(
                user_uuid=event.data['user_uuid']
            ).first()
            
            action_type = event.data['action_type']
            cost = self.CREDIT_COSTS.get(action_type, 1)
            
            if user.credit_balance >= cost:
                # Consume credits
                transaction = CreditTransaction(
                    user_uuid=user.user_uuid,
                    action_type=action_type,
                    credits_consumed=cost,
                    balance_before=user.credit_balance,
                    balance_after=user.credit_balance - cost
                )
                user.credit_balance -= cost
                user.total_credits_consumed += cost
                
                db.session.add(transaction)
                db.session.commit()
                
                # Check if low balance
                if user.credit_balance <= 5:
                    self.emit('LowCreditWarning', {
                        'user_uuid': user.user_uuid,
                        'balance': user.credit_balance
                    })
                
                return self.emit('CreditConsumed', {
                    'user_uuid': user.user_uuid,
                    'cost': cost,
                    'new_balance': user.credit_balance,
                    'approved': True
                })
            else:
                return self.emit('InsufficientCredits', {
                    'user_uuid': user.user_uuid,
                    'required': cost,
                    'available': user.credit_balance
                })
```

---

## 🎨 Frontend Components

### Credit Meter (Always Visible)
```html
<!-- templates/futc/credit_meter.html -->
<div id="credit-meter" class="futc-credit-meter">
    <div class="credit-icon">💳</div>
    <div class="credit-info">
        <span class="credit-label">Credits</span>
        <span class="credit-value" id="credit-balance">50</span>
    </div>
    <div class="credit-bar">
        <div class="credit-fill" id="credit-fill" style="width: 100%"></div>
    </div>
</div>
```

### Adaptive Checkout Modal
```javascript
// static/js/futc-client.js
class FUTCClient {
    constructor() {
        this.userUUID = this.getUserUUID();
        this.creditBalance = 50;
        this.trustLevel = 'MEDIUM';
    }
    
    async consumeCredits(actionType, metadata) {
        const response = await fetch('/api/futc/consume', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                user_uuid: this.userUUID,
                action_type: actionType,
                metadata: metadata
            })
        });
        
        const result = await response.json();
        
        if (result.approved) {
            this.updateCreditDisplay(result.new_balance);
        } else {
            this.showAdaptiveCheckout(result.trust_level);
        }
        
        return result.approved;
    }
    
    showAdaptiveCheckout(trustLevel) {
        const modal = document.getElementById('checkout-modal');
        
        if (trustLevel === 'HIGH') {
            this.showHighTrustCheckout();
        } else if (trustLevel === 'MEDIUM') {
            this.showMediumTrustCheckout();
        } else {
            this.showLowTrustCheckout();
        }
        
        modal.style.display = 'block';
    }
}
```

---

## 🔗 Integration Points with Existing Platform

### 1. Chatbot Integration
```python
# routes/chat_routes.py (MODIFIED)
@chat_bp.route('/chat', methods=['POST'])
def chat():
    user_uuid = request.json.get('user_uuid')
    query = request.json.get('query')
    
    # FUTC: Check credits before processing
    futc = FUTCOrchestrator()
    credit_check = futc.check_and_consume_credits(
        user_uuid=user_uuid,
        action_type='ChatbotQuery',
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

### 2. Nutrition Calculator Integration
```python
# routes/nutrition_routes.py (MODIFIED)
@nutrition_bp.route('/calculate', methods=['POST'])
def calculate_nutrition():
    user_uuid = request.json.get('user_uuid')
    
    # FUTC: Consume credits
    futc = FUTCOrchestrator()
    credit_check = futc.check_and_consume_credits(
        user_uuid=user_uuid,
        action_type='NutritionPlan'
    )
    
    if not credit_check['approved']:
        return jsonify({'error': 'insufficient_credits'}), 402
    
    # Original nutrition calculation...
    result = nutrition_service.calculate(request.json)
    return jsonify(result)
```

---

## 🧪 Testing Scenarios

### Test 1: New User Journey (Sarah)
```python
def test_sarah_scenario():
    # Step 1: First visit
    response = client.post('/api/futc/init', json={
        'fingerprint': 'sarah_fp_hash_123'
    })
    assert response.json['initial_credits'] == 50
    user_uuid = response.json['user_uuid']
    
    # Step 2: Ask chatbot
    response = client.post('/chat', json={
        'user_uuid': user_uuid,
        'query': 'What is a good breakfast?'
    })
    assert response.status_code == 200
    
    # Step 3: Generate nutrition plan
    response = client.post('/nutrition/calculate', json={
        'user_uuid': user_uuid,
        'age': 22, 'weight': 65, ...
    })
    assert response.status_code == 200
    
    # Step 4: Check balance
    user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
    assert user.credit_balance == 42  # 50 - 3 - 5
    assert user.trust_score > 50  # Increased due to legitimate use
```

### Test 2: Abusive User (Alex)
```python
def test_alex_abuse_scenario():
    response = client.post('/api/futc/init', json={
        'fingerprint': 'alex_fp_hash_456'
    })
    user_uuid = response.json['user_uuid']
    
    # Rapid fire 50 requests
    for i in range(50):
        response = client.post('/chat', json={
            'user_uuid': user_uuid,
            'query': f'spam {i}'
        })
        time.sleep(0.1)
    
    # Check that abuse was detected
    user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
    assert user.trust_score < 40
    assert user.abuse_flags > 0
```

---

## 📊 Demo Data Seeding

```python
# utils/seed_futc_demo.py
def seed_demo_data():
    # Create Sarah (good user)
    sarah = AnonymousUser(
        user_uuid='demo-sarah-uuid',
        fingerprint_hash=hash_fingerprint('sarah_demo'),
        credit_balance=15,
        trust_score=83,
        trust_level='HIGH'
    )
    
    # Create Alex (abusive user)
    alex = AnonymousUser(
        user_uuid='demo-alex-uuid',
        fingerprint_hash=hash_fingerprint('alex_demo'),
        credit_balance=0,
        trust_score=5,
        trust_level='LOW',
        abuse_flags=3
    )
    
    db.session.add_all([sarah, alex])
    db.session.commit()
```

---

## 🚀 Quick Start Commands

```bash
# 1. Create database models
python manage.py create_futc_tables

# 2. Seed demo data
python utils/seed_futc_demo.py

# 3. Run development server
flask run --debug

# 4. Test agents
pytest tests/test_futc_agents.py -v

# 5. Check ledger integrity
python ledger/verify_chain.py

# 6. Deploy to Hugging Face
git push hf main
```

---

## ✅ Success Criteria

By end of 24 hours, you should have:

- [ ] 4 working AI agents with M2M communication
- [ ] Hash-chained ledger with integrity verification
- [ ] Anonymous user system with fingerprinting
- [ ] Credit-gated premium features
- [ ] Adaptive checkout UI (3 friction levels)
- [ ] Sarah scenario: smooth high-trust experience
- [ ] Alex scenario: blocked with high friction
- [ ] Live demo deployed
- [ ] Pitch deck ready
- [ ] 5-minute demo video

---

## 🎯 Priority Order (if time-constrained)

**Must Have (Core Demo):**
1. Credit Agent + basic consumption
2. Trust Agent + friction levels
3. Credit meter UI
4. One adaptive checkout flow

**Should Have (Full MVP):**
5. Identity Agent + fingerprinting
6. Risk Agent + abuse detection
7. Hash-chained ledger
8. Admin dashboard

**Nice to Have (Polish):**
9. Advanced trust algorithms
10. Detailed analytics
11. Mobile responsive design

---

**Ready to start coding? Let's begin with Hour 0-2: Database Models!**

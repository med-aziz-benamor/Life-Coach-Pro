# FUTC Integration - Debugging Guide

## Quick Diagnostics

**Run this first:**
```bash
python debug_futc.py
```

This will check:
- ✅ All FUTC modules can be imported
- ✅ Flask app starts without errors
- ✅ Database tables exist
- ✅ FUTC routes are registered
- ✅ Orchestrator works
- ✅ Frontend files exist

---

## Common Errors & Fixes

### 1. ModuleNotFoundError: No module named 'flask'

**Problem:** Dependencies not installed

**Fix:**
```bash
pip install -r backend/requirements.txt
```

---

### 2. ImportError: cannot import name 'get_orchestrator'

**Problem:** Circular import or wrong path

**Fix:** Check `backend/api/app.py` line 30:
```python
from backend.futc.orchestrator import get_orchestrator
```

Should be absolute import, not relative.

---

### 3. 404 Not Found on /api/futc/* routes

**Problem:** Blueprint not registered

**Check:** `backend/api/app.py` around line 116:
```python
app.register_blueprint(futc_bp)
print("✅ FUTC routes registered at /api/futc/*")
```

**Verify routes:**
```python
python -c "from backend.api.app import app; print([r.rule for r in app.url_map.iter_rules() if 'futc' in r.rule])"
```

---

### 4. Table 'futc_anonymous_users' doesn't exist

**Problem:** Database tables not created

**Fix:**
```bash
python create_futc_tables.py
```

**Verify:**
```bash
sqlite3 instance/ai_fitness_coach.db ".tables" | grep futc
```

Should show:
- futc_anonymous_users
- futc_credit_transactions
- futc_trust_scores
- futc_ledger_blocks

---

### 5. FUTC not initialized in browser console

**Problem:** JavaScript not loading or errors

**Check browser console (F12) for:**
```
✅ FUTC initialized successfully
```

**If missing, check:**
1. `futc-client.js` is loaded in index.html
2. No JavaScript errors in console
3. FUTC initialization script is present

**Verify in browser console:**
```javascript
console.log(futc);  // Should show FUTCClient object
console.log(futc.userUUID);  // Should show UUID string
```

---

### 6. Credits not decreasing after chatbot use

**Problem:** Frontend not sending user_uuid or backend not checking

**Check:** `frontend/static/js/chat.js` line ~142:
```javascript
body: JSON.stringify({
    message: message,
    user_uuid: futc && futc.userUUID ? futc.userUUID : null,  // Must be present
    use_rag: true,
    max_tokens: 200,
    temperature: 0.7
})
```

**Check:** `backend/api/app.py` line ~687:
```python
user_uuid = data.get('user_uuid')
if user_uuid:
    futc = get_orchestrator()
    credit_check = futc.check_and_consume_credits(...)
```

---

### 7. 402 Payment Required but no checkout modal

**Problem:** FUTC showCheckout() not being called

**Check:** `frontend/static/js/chat.js` line ~158:
```javascript
if (response.status === 402) {
    hideTypingIndicator();
    console.warn('Insufficient credits:', data);
    
    // This should trigger checkout
    if (futc && typeof futc.showCheckout === 'function') {
        await futc.showCheckout();
    }
    return;
}
```

---

## Testing Workflow

### 1. Run Diagnostics
```bash
python debug_futc.py
```

### 2. Start Server
```bash
python backend/api/app.py
```

**Expected output:**
```
============================================================
🏋️ LIFE COACH PRO - WEB APP
============================================================
📊 Models Loaded: ✅ Yes
🌐 Starting server...
============================================================

✅ Database tables created successfully!
✅ FUTC tables: futc_anonymous_users, futc_credit_transactions, ...
✅ FUTC routes registered at /api/futc/*
 * Running on all addresses (0.0.0.0)
 * Running on http://127.0.0.1:5001
 * Running on http://192.168.x.x:5001
```

### 3. Test in Browser

**Open:** http://localhost:5001

**Browser Console (F12):**
```javascript
// Should see:
✅ FUTC initialized successfully

// Check FUTC object:
futc
// FUTCClient {userUUID: "abc123...", creditBalance: 100, ...}

// Check credit balance:
futc.creditBalance
// 100
```

### 4. Test Chatbot

1. Go to http://localhost:5001/chat
2. Send a message: "Hello"
3. **Check browser console:**
   ```
   Credits updated: 99 (consumed: 1)
   ```
4. **Check credit meter** in top-right corner - should show 99

### 5. Test Credit Depletion

**Run in browser console:**
```javascript
// Manually set balance to 0 for testing
await fetch('/api/futc/consume', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        user_uuid: futc.userUUID,
        action_type: 'ChatbotQuerySimple',
        amount: 100  // Consume all credits
    })
});
```

**Then send chatbot message - should see:**
- ⚠️ Error message about insufficient credits
- Checkout modal appears

---

## API Endpoint Tests

Test FUTC endpoints with curl:

```bash
# 1. Initialize user
curl http://localhost:5001/api/futc/init \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"user_agent":"TestAgent/1.0","language":"en"}'

# Returns: {"success":true,"user_uuid":"abc123...","credit_balance":100}

# 2. Get status (replace USER_UUID)
curl http://localhost:5001/api/futc/status/USER_UUID

# Returns: {"exists":true,"credit_balance":100,"trust_level":"MEDIUM"}

# 3. Consume credits
curl http://localhost:5001/api/futc/consume \
  -X POST \
  -H "Content-Type: application/json" \
  -d '{"user_uuid":"USER_UUID","action_type":"ChatbotQuerySimple"}'

# Returns: {"approved":true,"consumed":1,"balance":99}
```

---

## File Checklist

Ensure these files exist and have correct content:

- ✅ `backend/futc/__init__.py` (package init)
- ✅ `backend/futc/base_agent.py` (361 lines)
- ✅ `backend/futc/agents.py` (613 lines)
- ✅ `backend/futc/orchestrator.py` (439 lines)
- ✅ `backend/futc/models.py` (311 lines)
- ✅ `backend/api/routes/futc_routes.py` (277 lines)
- ✅ `frontend/static/js/futc-client.js` (414 lines)
- ✅ `frontend/static/css/futc.css` (styling)

---

## Still Having Issues?

**Collect this info:**

1. **Python version:** `python --version`
2. **Flask installed:** `pip show flask`
3. **Server logs:** Copy full terminal output
4. **Browser console:** Copy all errors
5. **Route list:**
   ```bash
   python -c "from backend.api.app import app; [print(r) for r in app.url_map.iter_rules()]"
   ```
6. **Database tables:**
   ```bash
   sqlite3 instance/ai_fitness_coach.db ".tables"
   ```

Then debug based on specific error messages.

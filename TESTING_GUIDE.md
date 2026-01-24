# Testing Guide: Enhanced FUTC with Behavioral Biometrics

## 📋 Overview

This guide explains how to test the enhanced FUTC (First-Use Trust Credits) system with behavioral biometrics integration from Eya's Trust Score Engine.

## 🧪 Test Scripts

### 1. Automated Test Suite (`test_behavioral_biometrics.py`)

Run the comprehensive test suite with 5 test scenarios:

```bash
python test_behavioral_biometrics.py
```

**Test Scenarios:**

1. **Legitimate Human User** 👤
   - Normal typing speed (180ms)
   - Natural backspace rate (8%)
   - Reasonable field times (3.5s avg)
   - No excessive pasting
   - Normal hours (2pm)
   - **Expected:** ✅ Approved, no suspicion

2. **Obvious Bot** 🤖
   - Ultra-fast typing (15ms) - **Bot threshold: <50ms**
   - Zero backspace rate - **Humans make mistakes**
   - Instant field completion (0.2s) - **Bot threshold: <0.5s**
   - Excessive pasting (10 times) - **Threshold: >3**
   - Risky hours (3am) - **Risk hours: 1-5am**
   - **Expected:** 🚫 Blocked, suspicion score 115

3. **Suspicious Power User** ⚡
   - Fast typing (65ms) - borderline
   - Few mistakes (1% backspace)
   - Quick but not instant (0.7s)
   - Some pasting (4 times)
   - **Expected:** ⚠️ Flagged as suspicious, suspicion score 40

4. **Speed Typist** 💨
   - Fast but human typing (85ms)
   - Normal mistakes (12%)
   - Reasonable timing (2s)
   - **Expected:** ✅ Approved, legitimate fast typer

5. **Night Owl** 🦉
   - Normal typing (200ms)
   - Late hours (2am) - **+15 suspicion**
   - Otherwise normal behavior
   - **Expected:** ✅ Approved, low suspicion (15 points)

**Example Output:**
```
📊 [RiskAgent] AbuseDetected: {
  'type': 'bot_behavior_detected', 
  'suspicion_score': 115, 
  'flags': [
    'bot_typing_speed:15ms', 
    'zero_backspace_rate', 
    'bot_field_time:0.2s', 
    'excessive_pasting:10', 
    'risky_hour:3h'
  ]
}
```

### 2. FUTC Integration Test (`test_futc_integration.py`)

Test database tables, orchestrator, and basic credit flow:

```bash
python test_futc_integration.py
```

### 3. Interactive Notebook Testing

Open and run cells in the comparison notebook:

```bash
jupyter notebook trust_systems_comparison.ipynb
```

**Key Cells:**
- **Cell 9**: Trust score calculation with 3 scenarios
- **Cell 11**: Bot detection with test cases showing suspicion scores

## 🌐 API Testing

### Start the Flask Server

```bash
python backend/api/app.py
```

###curl Test Examples

#### 1. Human User Request
```bash
curl -X POST http://localhost:5000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "What exercises should I do today?",
    "fingerprint": {
      "screen_resolution": "1920x1080",
      "timezone": "America/New_York",
      "language": "en-US",
      "platform": "MacIntel"
    },
    "metadata": {
      "typing_speed_ms": 150,
      "backspace_rate": 0.07,
      "field_time_avg_s": 3.0,
      "paste_count": 0,
      "hour_of_day": 14
    }
  }'
```

**Expected Response:**
```json
{
  "response": "...",
  "credits_remaining": 45,
  "trust_score": 0.68,
  "trust_level": "MEDIUM"
}
```

#### 2. Bot Request (Should be Blocked)
```bash
curl -X POST http://localhost:5000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{
    "message": "test",
    "fingerprint": {
      "screen_resolution": "1920x1080",
      "timezone": "UTC",
      "language": "en"
    },
    "metadata": {
      "typing_speed_ms": 20,
      "backspace_rate": 0.0,
      "field_time_avg_s": 0.1,
      "paste_count": 8,
      "hour_of_day": 3
    }
  }'
```

**Expected Response:**
```json
{
  "error": "User blocked due to abuse",
  "reason": "bot_behavior_detected",
  "suspicion_score": 113,
  "flags": [
    "bot_typing_speed:20ms",
    "zero_backspace_rate",
    "bot_field_time:0.1s",
    "excessive_pasting:8",
    "risky_hour:3h"
  ]
}
```

#### 3. Check FUTC Dashboard
```bash
curl http://localhost:5000/api/futc/dashboard/<user_uuid>
```

## 🔍 Behavioral Biometrics Parameters

### Typing Speed
- **Bot Threshold:** < 50ms (instant typing = bot)
- **Normal Range:** 80-350ms
- **Suspicion:** +30 if bot-like, +10 if abnormal

### Backspace Rate
- **Bot Signal:** 0% (no mistakes = bot)
- **Normal Range:** 2-15%
- **Suspicion:** +25 if zero, +10 if abnormal

### Field Time Average
- **Bot Threshold:** < 0.5s (instant form completion)
- **Normal Minimum:** ≥ 1.0s
- **Suspicion:** +25 if bot-like, +10 if fast

### Paste Count
- **Suspicious Threshold:** > 3 pastes
- **Suspicion:** +20 if excessive

### Hour of Day
- **Risky Hours:** 1am-5am (higher fraud rates)
- **Suspicion:** +15 if in risky window

## 📊 Suspicion Score Thresholds

| Score | Action | Description |
|-------|--------|-------------|
| ≥ 50  | 🚫 **Block** | High confidence bot detection, user blocked, trust → 0 |
| 30-49 | ⚠️ **Flag** | Suspicious behavior logged for review |
| < 30  | ✅ **Allow** | Normal behavior, request approved |

## 🎯 What the Tests Validate

✅ **Behavioral Biometrics Integration:**
- Typing speed analysis working
- Backspace rate detection functional
- Field time measurement accurate
- Paste count tracking enabled
- Hour-of-day risk assessment active

✅ **FUTC System:**
- 4 agents (Identity, Credit, Trust, Risk) operational
- Event-driven communication working
- Credit consumption tracking
- Trust score calculations
- Blockchain ledger recording

✅ **Bot Detection:**
- High-confidence blocking (≥50 suspicion)
- Medium-confidence flagging (30-49 suspicion)
- False positive avoidance (<30 suspicion)

## 🔬 Debug Mode

Enable detailed logging to see all agent decisions:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

Check `backend/futc/agents.py` for logged events:
- `SuspiciousBehavior` (suspicion 30-49)
- `AbuseDetected` (suspicion ≥50)
- `UserBlocked` (bot confirmed)

## 📈 Database Inspection

Check behavioral biometrics in action:

```sql
-- Check trust scores after bot detection
SELECT user_uuid, trust_score, trust_level, is_blocked, abuse_flag_count 
FROM futc_anonymous_users 
ORDER BY abuse_flag_count DESC;

-- Check recent transactions with metadata
SELECT user_uuid, action_type, timestamp, credits_consumed 
FROM futc_credit_transactions 
ORDER BY timestamp DESC 
LIMIT 10;

-- Check trust score history
SELECT user_uuid, score_before, score_after, reason 
FROM futc_trust_scores 
ORDER BY timestamp DESC;
```

## 🏆 Hackathon Demo Tips

1. **Run the comparison notebook** first to show judges both systems
2. **Demonstrate bot detection** with Test #2 (obvious bot)
3. **Show the logs** with suspicion scores and flags
4. **Highlight team collaboration:**
   - Fedi: Identity Memory Graph
   - Eya: Behavioral Biometrics (Trust Score Engine)
   - Aziz: FUTC Integration & Enhancement

5. **Emphasize real-world value:**
   - 115 suspicion score on obvious bot (5/5 flags)
   - 0 suspicion on legitimate users (0/5 flags)
   - Graduated response (block vs flag vs allow)

## 🐛 Troubleshooting

### Test shows "approved" but bot was detected?

This is correct behavior! The sequence is:
1. CreditAgent approves and consumes credits
2. RiskAgent analyzes behavioral biometrics  
3. RiskAgent detects bot (suspicion ≥50)
4. RiskAgent emits `AbuseDetected` and `UserBlocked` events
5. **User is blocked for future requests** (is_blocked=True)

Check the logs for `📊 [RiskAgent] AbuseDetected` to confirm detection.

### Metadata not being passed?

Ensure the metadata dictionary includes all fields:
```python
metadata = {
    'typing_speed_ms': 150,      # Required
    'backspace_rate': 0.07,       # Required
    'field_time_avg_s': 3.0,      # Required
    'paste_count': 0,             # Required
    'hour_of_day': 14             # Required
}
```

### Virtual environment broken?

Rebuild:
```bash
rm -rf venv
python3 -m venv venv
source venv/bin/activate
pip install -r backend/requirements.txt
```

## 📚 Additional Resources

- **FUTC Documentation:** `FUTC_DEBUGGING_GUIDE.md`
- **Comparison Notebook:** `trust_systems_comparison.ipynb`
- **Team's Original Work:** `integrated_trust_system.ipynb`
- **Project Docs:** `docs/PROJECT_DOCUMENTATION.md`

---

**Team:** Mohammed Aziz Ben Amor & Mohamed Fedi Hamrouni  
**Project:** AI Fitness Coach Platform with FUTC + Identity Memory + Trust Score Engine  
**Date:** January 2026  

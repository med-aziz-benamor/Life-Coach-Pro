# Quick Start: One-Time Verification System

## What Was Implemented?
Users now verify their identity (face + card scan) **only once**. On subsequent purchases, they skip verification and go straight to payment.

## Before You Test - Run Database Migration ⚠️

### Option 1: Direct SQL (Fastest)
```bash
# Copy this SQL and run in your database client (pgAdmin, DBeaver, etc.)
ALTER TABLE futc_anonymous_users ADD COLUMN is_payment_verified BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE futc_anonymous_users ADD COLUMN verification_date TIMESTAMP;
ALTER TABLE futc_anonymous_users ADD COLUMN verified_card_last4 VARCHAR(4);
ALTER TABLE futc_anonymous_users ADD COLUMN verified_face_hash VARCHAR(64);
ALTER TABLE futc_anonymous_users ADD COLUMN face_verified BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE futc_anonymous_users ADD COLUMN card_verified BOOLEAN DEFAULT FALSE NOT NULL;

CREATE INDEX idx_payment_verified ON futc_anonymous_users(is_payment_verified);
CREATE INDEX idx_verification_date ON futc_anonymous_users(verification_date);
```

### Option 2: Python Script
```bash
cd backend
python3 migrations/run_migration.py
```

## Quick Test (2 minutes)

### Test 1: First-Time User
```bash
1. Open your AI Fitness Coach app
2. Open browser console (F12)
3. Clear storage: localStorage.clear()
4. Reload page (creates new user)
5. Use chatbot until credits run out
6. Expected: "🔒 Additional Verification Required"
7. Click "Verify Your Identity" → Complete face scan
8. Expected: ✅ Face Verified Successfully!
9. Click "Scan Card" → Complete card scan  
10. Expected: ✅ Card Verified!
11. Expected: Credit packages now enabled
```

### Test 2: Returning User (Same Session)
```bash
1. Complete a purchase (use any package)
2. Use chatbot until credits run out again
3. Trigger checkout again
4. Expected: "✅ Verified Customer" badge
5. Expected: NO face/card verification modals
6. Expected: Direct access to credit packages
7. Console log: "✅ FUTC: User already verified - Skipping verification steps"
```

## Verification Flow Diagram

```
┌─────────────────────┐
│  User Out of Credits │
└──────────┬──────────┘
           │
           ▼
    ┌──────────────┐
    │ Check Status │
    └──────┬───────┘
           │
      ┌────┴────┐
      │         │
 ┌────▼───┐  ┌─▼──────────┐
 │ First  │  │ Returning  │
 │  Time  │  │   User     │
 └────┬───┘  └─┬──────────┘
      │        │
      │        ▼
      │   ┌──────────────┐
      │   │ Quick Checkout│
      │   │ (Skip Verify) │
      │   └──────────────┘
      │
      ▼
 ┌────────────┐
 │ Face Verify│
 │    👤      │
 └────┬───────┘
      │
      ▼
 ┌────────────┐
 │ Card Verify│
 │    💳      │
 └────┬───────┘
      │
      ▼
 ┌────────────┐
 │  Purchase  │
 │   Credits  │
 └────────────┘
```

## Console Logs to Watch

### ✅ First-Time User
```
🔒 FUTC: First-time verification required
🛒 FUTC: Checkout triggered | Friction: high
✅ [FUTC] Face verified! Friction level: high
🔓 [FUTC] Enabling card verification buttons
✅ User abc123 fully verified (face + card)
```

### ✅ Returning User
```
✅ FUTC: User already verified - Skipping verification steps
   Verified on: 2026-01-25T10:30:00.000Z
🛒 FUTC: Quick checkout | User verified
```

## Troubleshooting

### "Column does not exist" Error
**Problem:** Database migration not run  
**Solution:** Run SQL migration script (see Option 1 above)

### Still Shows Verification for Returning User
**Problem:** Verification not saved in database  
**Check:**
```sql
SELECT user_uuid, is_payment_verified, face_verified, card_verified 
FROM futc_anonymous_users 
WHERE user_uuid = '<your_uuid>';
```
**Expected:** All three columns should be `TRUE`

### Verification Never Completes
**Problem:** Demo mode may be disabled  
**Check:** Look for `demo_mode=true` in card scanner submission  
**Fix:** Enable demo mode in `futc-card-scanner-modal.js`

## Files Modified Summary

| File | Changes | Lines |
|------|---------|-------|
| `backend/futc/models.py` | Added 6 verification fields | +15 |
| `backend/api/routes/futc_routes.py` | Added status endpoint + 3 updates | +80 |
| `frontend/static/js/futc-client.js` | Added status check + verified badge | +120 |

## What's Next?

After confirming it works:

1. **Enable Real OCR** (if desired):
   - Remove `demo_mode=true` flag
   - Configure EasyOCR service
   - Test with real cards

2. **Add Re-verification UI**:
   - Add button in user profile
   - "Payment Settings" section
   - "Re-verify Payment Method" option

3. **Add Expiry Logic**:
   - Check if verification > 6 months old
   - Require re-verification if expired

4. **Monitor Usage**:
   - Track how many users skip verification
   - Measure checkout conversion rate improvement

## Quick Reference

### Check User Status (Database)
```sql
SELECT user_uuid, is_payment_verified, verification_date, verified_card_last4
FROM futc_anonymous_users
WHERE is_payment_verified = TRUE;
```

### Reset Verification (Testing)
```sql
UPDATE futc_anonymous_users 
SET is_payment_verified = FALSE, 
    face_verified = FALSE, 
    card_verified = FALSE,
    verification_date = NULL
WHERE user_uuid = '<uuid>';
```

### API Endpoint
```bash
# Check verification status
curl http://localhost:5001/api/futc/payment/verification-status/<user_uuid>

# Response:
{
  "success": true,
  "is_verified": true,
  "face_verified": true,
  "card_verified": true,
  "verification_date": "2026-01-25T10:30:00",
  "needs_verification": false
}
```

---

**🎉 That's it! Run the migration and test the flow above.**

**Questions?** Check `ONE_TIME_VERIFICATION_IMPLEMENTATION.md` for full details.

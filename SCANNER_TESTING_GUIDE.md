# 📸 Card Scanner Testing Guide

## 🚀 Quick Start

### 1. Server Status
✅ Flask server is running on port 5001  
✅ Test card images generated  
✅ Scanner modules loaded

### 2. Access the Application
```
http://localhost:5001/calculator
```

## 🧪 Test Mode (Recommended)

Test Mode uses pre-generated card images instead of requiring a live camera. This is perfect for testing the complete verification flow without camera permissions.

### Step-by-Step Testing:

#### 1. **Trigger Checkout Flow**
- Use the calculator features to deplete credits (default: 10 credits)
- Perform 3-4 calculations to trigger low credit warning
- Click "💳 Get More Credits" button

#### 2. **Select Verification Level**
For HIGH friction (recommended for testing):
- Trust score < 40 requires BOTH face + card verification
- Trust score 40-70 requires card verification only
- Trust score > 70 requires payment only

#### 3. **Open Card Scanner**
- Click "💳 Verify Card" or "💳 Verify Payment Method" button
- Scanner modal should open with dark fullscreen interface

#### 4. **Activate Test Mode**
- Look for the **🧪 Test Mode** button (orange background)
- Click it to use pre-generated test images
- NO camera permissions required!

#### 5. **Watch the Flow**
```
🧪 Test Mode Activated
  ↓
✅ Test images loaded
  ↓
📄 Front side captured (auto)
  ├── Preview appears in top-right
  ├── Progress shows "Front" completed
  └── Instructions change to "Flip to BACK side"
  ↓
📄 Back side captured (after 2s delay)
  ├── Progress shows "Back" completed
  ├── "Analyzing card..." message
  └── Calls /api/futc/payment/verify-card-scan
  ↓
✅ Verification Result
  ├── Green success: Both sides verified
  ├── Risk level displayed
  └── Payment enabled
```

## 📊 Expected Console Output

### When page loads:
```javascript
✅ futc-loading.js loaded
✅ CardScanner loaded
✅ CardScannerModal loaded
✅ FUTC initialized successfully
💳 Credits updated: 10 (consumed: 0)
```

### When Test Mode clicked:
```javascript
🧪 Running in test mode with generated images...
✅ Test images loaded
  Front: data:image/jpeg;base64,/9j/4AAQSkZJRgABA...
  Back: data:image/jpeg;base64,/9j/4AAQSkZJRgABA...
✅ Front side captured
✅ Both sides captured
🔍 Verifying card with backend...
```

### Backend Processing:
```python
INFO: Processing two-sided card scan: <user_uuid>
INFO:   Front: 54231 bytes
INFO:   Back: 52198 bytes
INFO: Processing front side...
INFO: Card OCR extracted: {'number': '4532', 'name': 'JOHN DOE', ...}
INFO: Processing back side...
INFO: Card OCR extracted: {'cvv': '123', ...}
INFO: Combined analysis: {'approved': True, 'risk_level': 'LOW'}
```

### Verification Result:
```javascript
✅ Verification result: {
  "success": true,
  "approved": true,
  "combined_analysis": {
    "approved": true,
    "risk_score": 15.5,
    "risk_level": "LOW",
    "cross_validation": {
      "card_number_match": true,
      "name_consistency": true,
      "both_sides_valid": true
    },
    "message": "Both sides verified successfully"
  },
  "message": "Both sides verified successfully"
}
```

## 🎥 Live Camera Mode (Advanced)

If you want to test with actual camera:

### 1. **Grant Camera Permissions**
- Browser will prompt for camera access
- Allow access to test with real camera

### 2. **Scanner UI Elements**
- **Video Feed**: Live camera preview (1280x720)
- **Overlay Canvas**: Real-time detection visualization
- **Corner Markers**: Color-coded quality feedback
  - 🟢 Green: Quality ≥80 (ready for capture)
  - 🟡 Yellow: Quality 60-79 (getting better)
  - 🔴 Red: Quality <60 (adjust card position)

### 3. **Card Detection**
- Hold any rectangular card/paper
- Position within frame (dashed guide rectangle)
- Keep steady for 3 frames
- Auto-capture triggers automatically

### 4. **Quality Scoring (0-100)**
```
Size Check (30 points)
  - Card must fill 30-70% of frame
  
Aspect Ratio Check (20 points)
  - Must match 1.586 ± 0.15 (credit card standard)
  
Position Check (25 points)
  - Must be within 100px of center
  
Blur Check (25 points)
  - Image sharpness validation
```

## 🔍 Network Inspection

### Check API Request:
Open DevTools (F12) → Network tab → Filter: `verify-card-scan`

**Request:**
```
POST /api/futc/payment/verify-card-scan
Content-Type: multipart/form-data

FormData:
  - card_front: (blob) 54231 bytes
  - card_back: (blob) 52198 bytes
  - user_uuid: "abc123..."
```

**Response (200 OK):**
```json
{
  "success": true,
  "approved": true,
  "combined_analysis": {
    "approved": true,
    "risk_score": 15.5,
    "risk_level": "LOW",
    "cross_validation": {
      "card_number_match": true,
      "name_consistency": true,
      "both_sides_valid": true
    },
    "message": "Both sides verified successfully"
  },
  "message": "Both sides verified successfully"
}
```

**Response (402 Payment Required) - If Failed:**
```json
{
  "success": true,
  "approved": false,
  "combined_analysis": {
    "approved": false,
    "risk_score": 85.3,
    "risk_level": "HIGH",
    "message": "Verification failed"
  },
  "message": "Verification failed"
}
```

## 🐛 Troubleshooting

### Issue: "Test images not found"
**Solution:**
```bash
# Test images should exist at:
frontend/static/card_templates/test_card_front.jpg
frontend/static/card_templates/test_card_back.jpg

# Re-generate if missing:
python -c "from PIL import Image, ImageDraw; ..."
```

### Issue: "CardScannerModal is not defined"
**Solution:**
- Check browser console for JS errors
- Ensure futc_scripts.html is included
- Verify load order:
  1. futc-card-scanner.js
  2. futc-card-scanner-modal.js
  3. futc-client.js

### Issue: Camera permissions denied
**Solution:**
- Use Test Mode instead (🧪 button)
- Or grant camera permissions in browser settings

### Issue: Network error on /verify-card-scan
**Solution:**
- Check Flask server is running: `lsof -ti:5001`
- Check server logs: `tail -f /tmp/flask_server.log`
- Verify route exists in backend/api/routes/futc_routes.py

### Issue: "CardUploadModule is not a constructor"
**Solution:**
- This means old code is still referenced
- Clear browser cache (Cmd+Shift+R on Mac, Ctrl+Shift+R on Windows)
- Verify futc-client.js uses `CardScannerModal` not `CardUploadModule`

## 📝 Test Card Details

The generated test images contain:

**Front Side:**
- Card Number: `4532 1234 5678 9010` (demo prefix)
- Name: `JOHN DOE`
- Expiry: `12/25`
- Bank: `DEMO BANK`

**Back Side:**
- CVV: `123`
- Magnetic stripe (black bar)
- Customer service info

These values are recognized as demo cards by the backend fraud detection system and will auto-approve.

## ✅ Success Criteria

Test is successful when:

1. ✅ Scanner modal opens with UI elements visible
2. ✅ Test Mode button works without camera permissions
3. ✅ Front capture shows preview thumbnail
4. ✅ Back capture triggers after 2-second delay
5. ✅ Network request sent to /verify-card-scan with both images
6. ✅ Backend returns approval with risk analysis
7. ✅ UI shows green success message
8. ✅ Card button updates to "✅ Card Verified"
9. ✅ Payment section becomes enabled
10. ✅ No console errors (warnings about sklearn versions are OK)

## 🎯 Next Steps After Testing

Once testing is complete and successful:

1. **Production Enhancements:**
   - Replace simplified boundary detection with OpenCV.js
   - Implement real blur detection (Laplacian variance)
   - Add glare detection for better capture quality
   - Implement perspective transform for card cropping

2. **Security Improvements:**
   - Add image encryption before transmission
   - Implement server-side image validation
   - Add rate limiting to prevent abuse
   - Log all verification attempts for audit

3. **UX Improvements:**
   - Add sound effects (beep on capture)
   - Add haptic feedback on mobile
   - Add countdown timer (3...2...1...) before auto-capture
   - Add flip animation when transitioning front→back

4. **Mobile Optimization:**
   - Test on real mobile devices
   - Optimize for rear camera (facingMode: environment)
   - Test with various lighting conditions
   - Add touch gesture support

## 📸 Screenshots to Capture

During testing, take screenshots of:

1. ✅ Scanner modal initial state
2. ✅ Progress steps (Front active)
3. ✅ Front captured with preview
4. ✅ Progress steps (Back active)
5. ✅ "Analyzing card..." feedback
6. ✅ Verification success message
7. ✅ Network tab showing API request/response
8. ✅ Browser console output

---

**Ready to test!** 🚀

Open: http://localhost:5001/calculator

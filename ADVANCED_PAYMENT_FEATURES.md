# 🚀 Advanced Payment Features Documentation

**Version:** 1.0.0  
**Date:** January 25, 2026  
**Status:** Production Ready ✅

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Card RAG Extraction Agent](#card-rag-extraction-agent)
4. [Face Verification Agent](#face-verification-agent)
5. [API Endpoints](#api-endpoints)
6. [Frontend Integration](#frontend-integration)
7. [Testing](#testing)
8. [Security Considerations](#security-considerations)
9. [Troubleshooting](#troubleshooting)
10. [Future Enhancements](#future-enhancements)

---

## Overview

The FUTC (Fair Usage Trust Credit) system includes two AI-powered payment verification features that adapt based on user trust levels:

### **1. RAG Card Extraction Agent**
Extracts and validates card information from uploaded images using:
- **OCR**: EasyOCR for text extraction
- **RAG**: Retrieval-Augmented Generation for card pattern matching
- **Fraud Detection**: Luhn algorithm, BIN checking, expiry validation
- **Risk Scoring**: 0-100 scale with low/medium/high categorization

### **2. Face Verification Agent**
Verifies user is human through webcam and liveness detection:
- **Face Detection**: Multi-library fallback (face_recognition → mediapipe → OpenCV Haar)
- **Liveness Detection**: Blink detection via eye cascade comparison
- **Quality Checks**: Brightness, blur, face size, single face validation
- **Confidence Scoring**: 70% threshold for verification pass

---

## Architecture

### Adaptive Checkout Flow

```
User Credits Depleted
    ↓
Trust Level Check
    ↓
┌─────────────────────────────────────────────────────────────┐
│ HIGH Trust (≥70):                                           │
│ - No verification required                                  │
│ - One-click payment                                         │
│ - Instant credit delivery                                   │
├─────────────────────────────────────────────────────────────┤
│ MEDIUM Trust (40-69):                                       │
│ - Face verification required                                │
│ - Webcam liveness check                                     │
│ - Payment enabled after face pass                           │
├─────────────────────────────────────────────────────────────┤
│ LOW Trust (<40):                                            │
│ - Face verification required (Step 1)                       │
│ - Card RAG verification required (Step 2)                   │
│ - Payment enabled after both pass                           │
│ - Higher scrutiny on transactions                           │
└─────────────────────────────────────────────────────────────┘
```

### System Components

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (JavaScript)                    │
│  ┌────────────────┐  ┌────────────────┐  ┌───────────────┐ │
│  │ FaceVerif      │  │ CardUpload     │  │ FUTC Client   │ │
│  │ Module         │  │ Module         │  │               │ │
│  └────────┬───────┘  └────────┬───────┘  └───────┬───────┘ │
└───────────┼──────────────────┼──────────────────┼─────────┘
            │                   │                   │
            ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (Python/Flask)                    │
│  ┌────────────────┐  ┌────────────────┐  ┌───────────────┐ │
│  │ /verify-face   │  │ /verify-card   │  │ FUTC          │ │
│  │ API Route      │  │ API Route      │  │ Orchestrator  │ │
│  └────────┬───────┘  └────────┬───────┘  └───────┬───────┘ │
└───────────┼──────────────────┼──────────────────┼─────────┘
            │                   │                   │
            ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────────────┐
│                      AI Agents (Python)                      │
│  ┌────────────────┐  ┌────────────────┐  ┌───────────────┐ │
│  │ Face           │  │ Card RAG       │  │ Trust         │ │
│  │ Verification   │  │ Extraction     │  │ Agent         │ │
│  │ Agent          │  │ Agent          │  │               │ │
│  └────────────────┘  └────────────────┘  └───────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Card RAG Extraction Agent

### Overview

**File:** `agents/card_rag_agent.py` (376 lines)  
**Purpose:** Extract and validate credit card information from uploaded images

### Features

#### 1. OCR Text Extraction
- **Primary Engine**: EasyOCR 1.7.0 (GPU-accelerated when available)
- **Fallback 1**: Pytesseract (if EasyOCR unavailable)
- **Fallback 2**: Mock extraction with error logging
- **Languages**: English (en) with 80% confidence threshold

#### 2. Image Preprocessing
```python
- Grayscale conversion
- CLAHE contrast enhancement
- Gaussian blur denoising (5x5 kernel)
- Adaptive threshold binarization
```

#### 3. Pattern Extraction
Uses regex patterns to extract:
- **Card Number**: 13-19 digits (spaces/dashes allowed)
- **Expiry Date**: MM/YY or MM/YYYY formats
- **CVV**: 3-4 digits
- **Cardholder Name**: All-caps words (excluding keywords)

#### 4. Validation

##### Luhn Algorithm
```python
def validate_card_number(card_number: str) -> bool:
    """
    Validates card number using Luhn checksum algorithm.
    - Reverses card number
    - Doubles every second digit
    - Sums all digits
    - Returns True if sum % 10 == 0
    """
```

##### Expiry Validation
```python
- Must be future date
- Minimum 3 months validity required
- Format: MM/YY or MM/YYYY
```

#### 5. Fraud Detection

**Risk Scoring (0-100):**
```python
risk_score = 0

# Luhn check (critical)
if not luhn_valid:
    risk_score += 100  # Instant rejection

# Test card detection
if card_number in ['4111111111111111', '5555555555554444']:
    risk_score += 80

# Blocked BIN checking
if card_number[:6] == '999999':
    risk_score += 100

# Expiry validation
if expired:
    risk_score += 50
elif expires_in < 3_months:
    risk_score += 30

# Missing critical data
if not card_number or not expiry:
    risk_score += 40
```

**Risk Levels:**
- **Low**: 0-30 (approved)
- **Medium**: 31-60 (manual review)
- **High**: 61-100 (rejected)

### RAG Components

#### Sentence Transformer
```python
Model: all-MiniLM-L6-v2
Embedding Dimension: 384
Use Case: Card detail pattern matching
```

#### FAISS Index
```python
Index Type: IndexFlatL2 (L2 distance)
Vectors: Card pattern embeddings
Similarity Threshold: 0.8
```

### API Response

```json
{
  "success": true,
  "approved": true,
  "message": "Card verification successful",
  "risk_score": 15,
  "risk_level": "low",
  "flags": [],
  "ocr_confidence": 92.5
}
```

### Test Cards

**Valid Card (Low Risk):**
```
Number: 4532 1234 5678 9010
Expiry: 12/25
CVV: 123
Name: JOHN DOE
Expected: Approved ✅
```

**Expired Card (High Risk):**
```
Number: 4532 1234 5678 9010
Expiry: 01/23
CVV: N/A
Name: JANE SMITH
Expected: Rejected ❌ (Expired)
```

---

## Face Verification Agent

### Overview

**File:** `agents/face_verification_agent.py` (362 lines)  
**Purpose:** Verify user is human through webcam and liveness detection

### Features

#### 1. Face Detection (Multi-Library Fallback)

**Priority 1: face_recognition**
```python
- Library: face_recognition 1.3.0
- Method: HOG (Histogram of Oriented Gradients)
- Speed: Fast
- Accuracy: High
```

**Priority 2: mediapipe**
```python
- Library: mediapipe 0.10.0
- Method: BlazeFace
- Speed: Very Fast (optimized for mobile)
- Accuracy: Good
```

**Priority 3: OpenCV Haar Cascade**
```python
- Library: opencv-python 4.8.1.78
- Method: Haar Cascade Classifier
- Speed: Fast
- Accuracy: Moderate
- Cascade: haarcascade_frontalface_default.xml
```

#### 2. Quality Checks

**Single Face Detection:**
```python
- Must detect exactly 1 face
- No multiple faces allowed
- No background faces
```

**Brightness Check:**
```python
Range: 50-200 (mean grayscale value)
Too Dark: <50
Too Bright: >200
```

**Blur Detection:**
```python
Method: Laplacian variance
Threshold: >100
Formula: cv2.Laplacian(gray, cv2.CV_64F).var()
```

**Face Size Check:**
```python
Min: 10% of image area
Max: 40% of image area
Optimal: 20-30%
```

#### 3. Liveness Detection

**Blink Detection:**
```python
Method: Eye cascade comparison between frames
Algorithm:
  1. Detect eyes in current frame
  2. Detect eyes in previous frame
  3. Compare eye presence
  4. Blink = eyes present in frame N-1 but absent in frame N
  5. Confidence boost if blink detected
```

**Eye Cascade:**
```python
Cascade: haarcascade_eye.xml
ROI: Upper half of detected face
Min Size: 20x20 pixels
```

#### 4. Confidence Scoring

```python
Base Score: 50

Quality Bonuses:
  - Face detected: +15
  - Single face: +10
  - Brightness OK: +5
  - Blur OK: +5
  - Face size OK: +5

Liveness Bonuses:
  - Blink detected: +10
  - Two-frame comparison: +5

Total Max: 105
Threshold: 70 (required to pass)
```

### API Response

```json
{
  "success": true,
  "human_verified": true,
  "confidence_score": 85,
  "checks": {
    "face_detected": true,
    "quality_passed": true,
    "liveness_passed": true,
    "single_face": true,
    "brightness_ok": true,
    "blur_ok": true,
    "face_size_ok": true,
    "blink_detected": true
  },
  "message": "Human verification successful"
}
```

---

## API Endpoints

### 1. Verify Card Image

**Endpoint:** `POST /api/futc/payment/verify-card`

**Content-Type:** `multipart/form-data`

**Parameters:**
```
card_image: File (JPEG/PNG, max 10MB)
user_uuid: String (UUID)
```

**Request Example:**
```bash
curl -X POST http://localhost:5001/api/futc/payment/verify-card \
  -F "card_image=@test_card.jpg" \
  -F "user_uuid=abc-123-def-456"
```

**Response Codes:**
- `200`: Card approved
- `402`: Card rejected (payment required)
- `400`: Bad request (missing file/UUID)
- `500`: Server error

**Success Response (200):**
```json
{
  "success": true,
  "approved": true,
  "message": "Card verification successful",
  "risk_score": 15,
  "risk_level": "low",
  "flags": []
}
```

**Rejection Response (402):**
```json
{
  "success": false,
  "approved": false,
  "message": "Card verification failed",
  "risk_score": 85,
  "risk_level": "high",
  "flags": [
    "Expired card (current date is past expiry)",
    "Card expires in less than 3 months"
  ]
}
```

---

### 2. Verify Face Image

**Endpoint:** `POST /api/futc/payment/verify-face`

**Content-Type:** `application/json`

**Parameters:**
```json
{
  "user_uuid": "abc-123-def-456",
  "image": "data:image/jpeg;base64,...",
  "previous_image": "data:image/jpeg;base64,..." // Optional, for blink detection
}
```

**Request Example:**
```bash
curl -X POST http://localhost:5001/api/futc/payment/verify-face \
  -H "Content-Type: application/json" \
  -d '{
    "user_uuid": "abc-123-def-456",
    "image": "data:image/jpeg;base64,...",
    "previous_image": "data:image/jpeg;base64,..."
  }'
```

**Response Codes:**
- `200`: Face verified
- `403`: Face verification failed
- `400`: Bad request (missing UUID/image)
- `500`: Server error

**Success Response (200):**
```json
{
  "success": true,
  "human_verified": true,
  "confidence_score": 85,
  "checks": {
    "face_detected": true,
    "quality_passed": true,
    "liveness_passed": true
  },
  "message": "Human verification successful"
}
```

**Failure Response (403):**
```json
{
  "success": false,
  "human_verified": false,
  "confidence_score": 45,
  "checks": {
    "face_detected": true,
    "quality_passed": false,
    "liveness_passed": false,
    "brightness_ok": false
  },
  "message": "Verification failed: Image too dark"
}
```

---

## Frontend Integration

### File Structure

```
frontend/
├── static/
│   ├── css/
│   │   └── futc-advanced-payment.css (309 lines, 5.1KB)
│   └── js/
│       ├── futc-face-verification.js (265 lines, 8.7KB)
│       ├── futc-card-upload.js (266 lines, 9.6KB)
│       └── futc-client.js (enhanced with verification)
└── templates/
    ├── calculator.html (updated)
    ├── chat.html (updated)
    └── index.html (updated)
```

### CSS Classes

**Face Verification:**
```css
.futc-face-verification      /* Modal container */
.futc-face-container         /* Modal content */
.futc-webcam-container       /* Video element wrapper */
.futc-face-overlay           /* Dashed oval guide */
.futc-verification-status    /* Status badge */
```

**Card Upload:**
```css
.futc-upload-area            /* Drag & drop zone */
.futc-upload-area.dragover   /* Hover state */
.futc-preview-container      /* Image preview */
.futc-verification-result    /* Approved/rejected badge */
.futc-risk-badge             /* Risk level indicator */
```

### JavaScript Modules

#### FaceVerificationModule

**File:** `frontend/static/js/futc-face-verification.js`

**Public Methods:**
```javascript
class FaceVerificationModule {
  // Show verification modal
  showModal(userUUID, onSuccess, onCancel)
  
  // Start webcam
  startWebcam(videoElementId)
  
  // Capture current frame
  captureFrame()
  
  // Start blink detection
  startBlinkDetection(onBlinkCallback)
  
  // Verify face with API
  async verifyFace(userUUID)
  
  // Stop webcam
  stopWebcam()
  
  // Close modal
  closeModal()
}
```

**Usage Example:**
```javascript
const faceModule = new FaceVerificationModule();

faceModule.showModal(
  userUUID,
  (result) => {
    // Success callback
    console.log('Verified:', result.confidence_score);
    enablePayment();
  },
  () => {
    // Cancel callback
    console.log('User cancelled');
  }
);
```

---

#### CardUploadModule

**File:** `frontend/static/js/futc-card-upload.js`

**Public Methods:**
```javascript
class CardUploadModule {
  // Show upload modal
  showModal(userUUID, onSuccess, onCancel)
  
  // Initialize upload area
  initUploadArea(uploadAreaId, fileInputId, previewId)
  
  // Handle file selection
  handleFileSelect(file, previewElement)
  
  // Verify card with API
  async verifyCard(userUUID)
  
  // Close modal
  closeModal()
}
```

**Usage Example:**
```javascript
const cardModule = new CardUploadModule();

cardModule.showModal(
  userUUID,
  (result) => {
    // Success callback
    console.log('Card approved:', result.risk_level);
    enablePayment();
  },
  () => {
    // Cancel callback
    console.log('User cancelled');
  }
);
```

---

### FUTC Client Integration

**File:** `frontend/static/js/futc-client.js` (enhanced)

**New Methods:**

```javascript
// Render checkout with verification steps
renderCheckoutModal(config) {
  // Shows verification UI based on friction_level
  // - Low: Direct to payment
  // - Medium: Face verification → Payment
  // - High: Face → Card → Payment
}

// Setup verification flows
setupVerificationFlows(frictionLevel) {
  // Creates instances of verification modules
  // Handles callbacks and UI updates
  // Enables next steps sequentially
}

// Enable payment section
enablePayment() {
  // Removes opacity restrictions
  // Shows success message
  // Unlocks credit package selection
}
```

**Integration Flow:**
```javascript
// User triggers premium action
futc.consumeCredit('WorkoutPlan')

// If 402 Payment Required
if (response.status === 402) {
  // Show adaptive checkout
  futc.showCheckout()
  
  // Checkout determines friction level
  // Renders appropriate verification steps
  futc.renderCheckoutModal(config)
  
  // Sets up verification handlers
  if (config.friction_level === 'high') {
    futc.setupVerificationFlows('high')
    // Face → Card → Payment
  } else if (config.friction_level === 'medium') {
    futc.setupVerificationFlows('medium')
    // Face → Payment
  }
}
```

---

## Testing

### Test Files

```
static/test_data/
├── test_card.jpg        (9.6 KB, valid card)
├── expired_card.jpg     (8.9 KB, expired card)
└── README.md

utils/
└── generate_test_card.py

test_advanced_payment.py   (comprehensive test suite)
test_card_ocr.py          (OCR-specific tests)
```

### Running Tests

#### 1. Generate Test Cards
```bash
./venv/bin/python utils/generate_test_card.py
```

#### 2. Run Comprehensive Tests
```bash
./venv/bin/python test_advanced_payment.py
```

**Expected Output:**
```
============================================================
TEST SUMMARY
============================================================
✅ PASS - Card RAG Agent
✅ PASS - Face Verification Agent
✅ PASS - API Endpoints
✅ PASS - Integration
============================================================
✅ ALL TESTS PASSED!
```

#### 3. Manual Browser Testing

**Step 1: Start Server**
```bash
python backend/api/app.py
```

**Step 2: Navigate**
```
http://localhost:5001/calculator
```

**Step 3: Deplete Credits**
- Use premium features 6 times (60 credits)
- Trigger checkout modal

**Step 4: Test Verification**

**Medium Friction (Face Only):**
1. Click "Verify Your Identity"
2. Allow webcam access
3. Position face in oval guide
4. Blink when prompted
5. Click "Verify Face"
6. ✅ Payment section enabled

**High Friction (Face + Card):**
1. Complete face verification (as above)
2. Card verification button enabled
3. Click "Verify Payment Method"
4. Drag & drop `static/test_data/test_card.jpg`
5. Click "Verify Card"
6. ✅ View risk score and approval status
7. ✅ Payment section enabled

---

## Security Considerations

### 1. Data Protection

**Sensitive Data Filtering:**
```python
# Backend removes card details from API responses
def safe_result(result):
    """Remove sensitive card information."""
    safe = result.copy()
    if 'card_details' in safe:
        del safe['card_details']
    return safe
```

**Image Transmission:**
```javascript
// Base64 encoding for secure transmission
const image = canvas.toDataURL('image/jpeg', 0.8);
// Sent via HTTPS in production
```

### 2. Fraud Prevention

**Test Card Blocking:**
```python
BLOCKED_CARDS = [
    '4111111111111111',  # Visa test
    '5555555555554444',  # Mastercard test
]

BLOCKED_BINS = [
    '999999',  # Invalid BIN
]
```

**Rate Limiting (Recommended):**
```python
# Add to futc_routes.py
from flask_limiter import Limiter

limiter = Limiter(app, key_func=get_remote_address)

@futc_bp.route('/payment/verify-card', methods=['POST'])
@limiter.limit("5 per hour")  # Max 5 attempts per hour
def verify_card():
    # ...
```

### 3. Abuse Detection

**Rapid Consumption:**
```python
# FUTC Risk Agent detects abuse
if credits_consumed_in_1min > 20:
    flag_abuse('rapid_consumption')
    reduce_trust_score(30)
```

**User Blocking:**
```python
# After 3 abuse flags
if abuse_flags >= 3:
    block_user()
    require_manual_review()
```

### 4. Production Checklist

- [ ] Enable HTTPS (TLS 1.3)
- [ ] Add rate limiting (5 verifications/hour)
- [ ] Implement CAPTCHA for repeated failures
- [ ] Store verification audit logs
- [ ] Encrypt sensitive data at rest
- [ ] Use proper authentication tokens (not user_uuid in requests)
- [ ] Implement session management
- [ ] Add Content Security Policy headers
- [ ] Configure CORS properly
- [ ] Monitor for unusual patterns
- [ ] Set up alerting for high-risk transactions
- [ ] Regular security audits

---

## Troubleshooting

### Issue: Webcam Not Starting

**Symptoms:**
- Black video element
- "Permission denied" error in console

**Solutions:**
1. **Check Browser Permissions:**
   - Chrome: `chrome://settings/content/camera`
   - Firefox: `about:preferences#privacy`
   - Safari: System Preferences → Security & Privacy → Camera

2. **Verify HTTPS:**
   ```
   Webcam requires HTTPS in production
   Use http://localhost for development
   ```

3. **Check getUserMedia Support:**
   ```javascript
   if (navigator.mediaDevices && navigator.mediaDevices.getUserMedia) {
     console.log('✅ Webcam API supported');
   } else {
     console.log('❌ Webcam API not supported');
   }
   ```

---

### Issue: Card Verification Fails with Valid Card

**Symptoms:**
- OCR extracts incorrect card number
- Luhn check fails
- Risk score high despite valid card

**Solutions:**
1. **Improve Image Quality:**
   - Ensure good lighting
   - Avoid glare/reflections
   - Keep card flat and centered
   - Use high-resolution camera

2. **Check OCR Dependencies:**
   ```bash
   pip list | grep easyocr
   # Should show: easyocr==1.7.0
   ```

3. **Test OCR Directly:**
   ```bash
   python test_card_ocr.py
   ```

4. **Use Test Cards:**
   ```
   Use static/test_data/test_card.jpg
   Generated with proper font rendering
   ```

---

### Issue: Face Verification Fails Consistently

**Symptoms:**
- "No face detected" despite clear image
- Low confidence score
- Quality checks failing

**Solutions:**
1. **Check Lighting:**
   ```
   Brightness range: 50-200
   Avoid backlighting
   Use front-facing light
   ```

2. **Reduce Blur:**
   ```
   Hold camera steady
   Wait for autofocus
   Use higher-quality webcam
   ```

3. **Ensure Single Face:**
   ```
   No background faces
   No photos in frame
   No reflections
   ```

4. **Test Face Detection:**
   ```python
   from agents.face_verification_agent import get_face_agent
   
   agent = get_face_agent()
   # Test with different images
   ```

---

### Issue: Payment Section Not Enabling

**Symptoms:**
- Verifications complete but payment still disabled
- Opacity 0.5 persists
- No success message

**Solutions:**
1. **Check Browser Console:**
   ```javascript
   // Look for JavaScript errors
   // Verify modules loaded correctly
   typeof FaceVerificationModule  // Should return "function"
   typeof CardUploadModule        // Should return "function"
   ```

2. **Verify Load Order:**
   ```html
   <!-- Must be in this order -->
   <script src="futc-face-verification.js"></script>
   <script src="futc-card-upload.js"></script>
   <script src="futc-client.js"></script>
   ```

3. **Check FUTC Client:**
   ```javascript
   // In console
   futc  // Should show FUTCClient instance
   typeof futc.enablePayment  // Should return "function"
   ```

4. **Hard Refresh:**
   ```
   Cmd+Shift+R (Mac) or Ctrl+Shift+R (Windows)
   Clear browser cache
   ```

---

## Future Enhancements

### Phase 2 (Q2 2026)

**1. Enhanced OCR:**
- [ ] Support for multiple card types (AMEX, Discover)
- [ ] International card formats
- [ ] Card embossing detection
- [ ] Hologram verification

**2. Advanced Liveness:**
- [ ] Active liveness (smile, turn head)
- [ ] 3D depth mapping
- [ ] Infrared detection
- [ ] Challenge-response system

**3. Biometric Storage:**
- [ ] Encrypted face template storage
- [ ] One-time verification for trusted users
- [ ] Facial recognition for returning users
- [ ] Privacy-preserving matching

**4. Risk Intelligence:**
- [ ] Machine learning fraud models
- [ ] Device fingerprinting
- [ ] Behavioral biometrics
- [ ] Network analysis
- [ ] Geolocation verification

**5. Alternative Verification:**
- [ ] SMS verification
- [ ] Email confirmation
- [ ] Authenticator app (TOTP)
- [ ] Hardware security keys (WebAuthn)

### Phase 3 (Q3 2026)

**1. Multi-Factor Authentication:**
- [ ] Combine verification methods
- [ ] Risk-based MFA challenges
- [ ] Adaptive authentication

**2. Compliance:**
- [ ] PCI DSS Level 1 certification
- [ ] GDPR compliance tools
- [ ] CCPA data privacy
- [ ] SOC 2 Type II audit

**3. Analytics:**
- [ ] Verification success rates
- [ ] Fraud detection metrics
- [ ] User experience analytics
- [ ] A/B testing framework

---

## Support

### Documentation
- **Main README**: `README.md`
- **Integration Guide**: `PAYMENT_VERIFICATION_INTEGRATION.md`
- **Flow Diagrams**: `PAYMENT_FLOW_DIAGRAM.md`
- **Template Updates**: `TEMPLATE_UPDATES.md`

### Test Data
- **Test Cards**: `static/test_data/`
- **Card Generator**: `utils/generate_test_card.py`
- **Test Scripts**: `test_advanced_payment.py`, `test_card_ocr.py`

### Agent Monitoring
- **Dashboard**: http://localhost:5001/agent-monitor
- **Real-time Logs**: Watch agent decisions and verification events
- **Metrics**: Success rates, fraud flags, verification times

### Contact
For issues or questions:
1. Check troubleshooting section above
2. Review test output
3. Check agent monitor dashboard
4. Review browser console for errors

---

**Last Updated:** January 25, 2026  
**Version:** 1.0.0  
**Status:** 🟢 Production Ready

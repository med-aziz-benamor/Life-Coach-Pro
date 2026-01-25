# FUTC Payment Verification Flow Diagram

## System Architecture
```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                          │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐        │
│  │ Calculator   │  │     Chat     │  │   Dashboard  │        │
│  │   Feature    │  │   Feature    │  │   Feature    │        │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘        │
│         │                  │                  │                 │
│         └──────────────────┼──────────────────┘                │
│                            │                                    │
│                            ▼                                    │
│                  ┌─────────────────┐                           │
│                  │ Premium Action  │                           │
│                  │  (1 credit)     │                           │
│                  └────────┬────────┘                           │
└─────────────────────────────┼────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FUTC SYSTEM (Backend)                      │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │  Identity Agent: Validate user_uuid                       │ │
│  └─────────────────────────┬─────────────────────────────────┘ │
│                            │                                    │
│  ┌─────────────────────────▼─────────────────────────────────┐ │
│  │  Credit Agent: Check balance (0 credits)                  │ │
│  └─────────────────────────┬─────────────────────────────────┘ │
│                            │                                    │
│  ┌─────────────────────────▼─────────────────────────────────┐ │
│  │  Trust Agent: Calculate trust score → friction_level      │ │
│  │    • Low friction: trust ≥70 (instant payment)            │ │
│  │    • Medium friction: 40≤ trust <70 (face only)           │ │
│  │    • High friction: trust <40 (face + card)               │ │
│  └─────────────────────────┬─────────────────────────────────┘ │
│                            │                                    │
│  ┌─────────────────────────▼─────────────────────────────────┐ │
│  │  Risk Agent: Check fraud indicators                       │ │
│  └─────────────────────────┬─────────────────────────────────┘ │
│                            │                                    │
│                            ▼                                    │
│            ┌───────────────────────────────┐                   │
│            │   Return 402 Payment Required │                   │
│            │   + friction_level config     │                   │
│            └───────────────┬───────────────┘                   │
└─────────────────────────────┼──────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   ADAPTIVE CHECKOUT MODAL                       │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │                  Trust Level Badge                         │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │ Low Friction  │ Medium Friction │ High Friction     │  │ │
│  │  │   (green)     │    (yellow)     │    (red)          │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  └───────────────────────────────────────────────────────────┘ │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │              VERIFICATION SECTION (if needed)              │ │
│  │  ┌───────────────────────────────────────────────────┐    │ │
│  │  │ ⚠️ Additional verification required before payment│    │ │
│  │  └───────────────────────────────────────────────────┘    │ │
│  │                                                            │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │ Step 1: Face Verification                           │  │ │
│  │  │  [🔒 Verify Your Identity]  ← Click to open modal  │  │ │
│  │  │  Status: ⏳ Pending / ✅ Verified / ❌ Failed       │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  │                                                            │ │
│  │  ┌─────────────────────────────────────────────────────┐  │ │
│  │  │ Step 2: Card Verification (high friction only)      │  │ │
│  │  │  [💳 Verify Payment Method] ← Disabled until face   │  │ │
│  │  │  Status: ⏳ Pending / ✅ Verified / ❌ Failed       │  │ │
│  │  └─────────────────────────────────────────────────────┘  │ │
│  └───────────────────────────────────────────────────────────┘ │
│                                                                 │
│  ┌───────────────────────────────────────────────────────────┐ │
│  │              PAYMENT SECTION (Step 3 if verified)          │ │
│  │  ┌───────────┐  ┌───────────┐  ┌───────────┐             │ │
│  │  │ 10 Credits│  │ 50 Credits│  │100 Credits│             │ │
│  │  │   $4.99   │  │  $19.99   │  │  $34.99   │ ← Recommended│ │
│  │  │ [Purchase]│  │ [Purchase]│  │ [Purchase]│             │ │
│  │  └───────────┘  └───────────┘  └───────────┘             │ │
│  └───────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘


## Face Verification Flow (Medium & High Friction)
```
User clicks [🔒 Verify Your Identity]
         │
         ▼
┌──────────────────────────────────────┐
│   FACE VERIFICATION MODAL            │
│                                      │
│  ┌────────────────────────────────┐ │
│  │      Webcam Feed (640x480)     │ │
│  │   ┌────────────────────────┐   │ │
│  │   │    ╭─────────────╮     │   │ │
│  │   │   │   Face Guide  │    │   │ │
│  │   │   │  (dashed oval)│    │   │ │
│  │   │    ╰─────────────╯     │   │ │
│  │   └────────────────────────┘   │ │
│  └────────────────────────────────┘ │
│                                      │
│  Instructions:                       │
│  • Position your face in the oval   │
│  • Ensure good lighting              │
│  • Blink when prompted               │
│                                      │
│  Status: ⏳ Awaiting blink...        │
│                                      │
│  [✓ Verify Face] [✗ Cancel]         │
└──────────────────────────────────────┘
         │
         ▼
  Frame Capture (2 frames: current + previous)
         │
         ▼
POST /api/futc/payment/verify-face
{
  user_uuid: "abc123",
  image: "data:image/jpeg;base64,...",
  previous_image: "data:image/jpeg;base64,..."
}
         │
         ▼
┌──────────────────────────────────────┐
│   FaceVerificationAgent.verify_human │
│                                      │
│  1. Decode base64 images             │
│  2. Detect faces (OpenCV Haar)       │
│  3. Check quality:                   │
│     • Single face                    │
│     • Brightness (50-200)            │
│     • Blur (Laplacian >100)          │
│     • Face size (10-40%)             │
│  4. Detect eyes in both frames       │
│  5. Check for blink (eyes change)    │
│  6. Calculate confidence (0-100)     │
└──────────────────────────────────────┘
         │
         ▼
Response: {
  success: true,
  human_verified: true,
  confidence_score: 85,
  checks: {
    face_detected: true,
    quality_passed: true,
    liveness_passed: true
  }
}
         │
         ▼
✅ Face Verified (Confidence: 85%)
         │
         ├─ Medium Friction: Enable payment section
         │
         └─ High Friction: Enable card verification button


## Card Verification Flow (High Friction Only)
```
User clicks [💳 Verify Payment Method]
         │
         ▼
┌──────────────────────────────────────┐
│   CARD UPLOAD MODAL                  │
│                                      │
│  ┌────────────────────────────────┐ │
│  │  ⚠️ DEMO ONLY - USE TEST CARDS │ │
│  │  Test Card: 4532 1234 5678 9010│ │
│  │  Exp: 12/25  CVV: 123          │ │
│  └────────────────────────────────┘ │
│                                      │
│  ┌────────────────────────────────┐ │
│  │    📷 Upload Card Image        │ │
│  │                                │ │
│  │    Click or drag & drop        │ │
│  │    Accepted: JPG, PNG          │ │
│  └────────────────────────────────┘ │
│                                      │
│  [Preview: card.jpg (245 KB)]       │
│                                      │
│  [✓ Verify Card] [✗ Cancel]         │
└──────────────────────────────────────┘
         │
         ▼
POST /api/futc/payment/verify-card
FormData {
  user_uuid: "abc123",
  card_image: File(card.jpg)
}
         │
         ▼
┌──────────────────────────────────────┐
│  CardExtractionRAGAgent.process_card │
│                                      │
│  1. Preprocess image:                │
│     • Grayscale                      │
│     • CLAHE contrast                 │
│     • Denoise                        │
│     • Adaptive threshold             │
│                                      │
│  2. OCR with EasyOCR:                │
│     • Extract all text               │
│     • Confidence scores              │
│                                      │
│  3. Pattern matching (regex):        │
│     • Card number (13-19 digits)     │
│     • Expiry (MM/YY format)          │
│     • CVV (3-4 digits)               │
│     • Cardholder name                │
│                                      │
│  4. Validate card number:            │
│     • Luhn algorithm                 │
│                                      │
│  5. Validate expiry:                 │
│     • Future date                    │
│     • Min 3 months validity          │
│                                      │
│  6. Fraud detection:                 │
│     • Test cards (4111..., 5555...)  │
│     • Blocked BINs (999999)          │
│     • Risk scoring (0-100)           │
└──────────────────────────────────────┘
         │
         ▼
Response: {
  success: true,
  approved: true,
  risk_score: 15,
  risk_level: "low",
  flags: []
}
         │
         ▼
✅ Card Verified (Risk: low)
         │
         ▼
Enable payment section


## Complete High Friction Flow
```
┌─────────────────────────────────────────────────────────────┐
│ Step 1: Face Verification                                   │
│   User clicks [🔒 Verify Your Identity]                     │
│   ↓                                                          │
│   Webcam modal opens                                         │
│   ↓                                                          │
│   User positions face + blinks                               │
│   ↓                                                          │
│   ✅ Face verified (confidence: 85%)                         │
│   ↓                                                          │
│   Card button enabled                                        │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 2: Card Verification                                   │
│   User clicks [💳 Verify Payment Method]                    │
│   ↓                                                          │
│   Upload modal opens                                         │
│   ↓                                                          │
│   User uploads card image (drag & drop or click)            │
│   ↓                                                          │
│   Preview shows: test-card.jpg (245 KB)                     │
│   ↓                                                          │
│   User clicks [✓ Verify Card]                               │
│   ↓                                                          │
│   OCR + RAG + Fraud detection                               │
│   ↓                                                          │
│   ✅ Card verified (risk: low)                              │
│   ↓                                                          │
│   Payment section enabled                                    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ Step 3: Payment                                             │
│   Success message: "✅ All verifications complete!"         │
│   ↓                                                          │
│   Credit packages section active                             │
│   ↓                                                          │
│   User selects 100 Credits ($34.99)                         │
│   ↓                                                          │
│   User clicks [Purchase]                                     │
│   ↓                                                          │
│   Payment processing...                                      │
│   ↓                                                          │
│   ✅ Credits added to account                               │
│   ↓                                                          │
│   Trust score increased                                      │
│   ↓                                                          │
│   Modal closes, user can now use premium features           │
└─────────────────────────────────────────────────────────────┘


## State Management in futc-client.js
```
FUTCClient {
  userUUID: "abc123"
  balance: 0
  trustLevel: "new_user"
  frictionLevel: "high"
  
  renderCheckoutModal(config) {
    if (frictionLevel === 'high') {
      render:
        - Step 1: Face verification (enabled)
        - Step 2: Card verification (disabled) ← Unlocked after face
        - Step 3: Payment (disabled) ← Unlocked after card
    }
    setupVerificationFlows(frictionLevel)
  }
  
  setupVerificationFlows(frictionLevel) {
    faceVerified: false
    cardVerified: false
    
    faceBtn.onclick = () => {
      FaceVerificationModule.showModal(
        onSuccess: (result) => {
          faceVerified = true
          update UI: ✅ Face verified
          if (high friction) enable cardBtn
          if (medium friction) enablePayment()
        }
      )
    }
    
    cardBtn.onclick = () => {
      CardUploadModule.showModal(
        onSuccess: (result) => {
          cardVerified = true
          update UI: ✅ Card verified
          if (faceVerified && cardVerified) enablePayment()
        }
      )
    }
  }
  
  enablePayment() {
    creditPackagesSection.style.opacity = 1
    creditPackagesSection.style.pointerEvents = 'auto'
    show success message
  }
}


## File Dependencies
```
HTML Template (calculator.html, chat.html, etc.)
  │
  ├─ includes/futc_scripts.html
  │    │
  │    ├─ CSS: futc-advanced-payment.css (309 lines)
  │    │    │
  │    │    └─ Styles: modals, webcam, upload, status, badges
  │    │
  │    ├─ JS: futc-face-verification.js (265 lines)
  │    │    │
  │    │    └─ FaceVerificationModule
  │    │         ├─ startWebcam()
  │    │         ├─ captureFrame()
  │    │         ├─ startBlinkDetection()
  │    │         ├─ verifyFace(userUUID)
  │    │         └─ showModal(userUUID, onSuccess, onCancel)
  │    │
  │    ├─ JS: futc-card-upload.js (266 lines)
  │    │    │
  │    │    └─ CardUploadModule
  │    │         ├─ initUploadArea()
  │    │         ├─ handleFileSelect()
  │    │         ├─ verifyCard(userUUID)
  │    │         └─ showModal(userUUID, onSuccess, onCancel)
  │    │
  │    └─ JS: futc-client.js (updated)
  │         │
  │         └─ FUTCClient
  │              ├─ renderCheckoutModal(config) ← Enhanced
  │              ├─ setupVerificationFlows(frictionLevel) ← NEW
  │              └─ enablePayment() ← NEW
  │
  └─ User triggers premium action
       │
       └─ fetch('/api/futc/consume')
            │
            └─ 402 Payment Required
                 │
                 └─ renderCheckoutModal(config)


## Backend API Flow
```
Flask App (app.py)
  │
  └─ Blueprint: futc_routes
       │
       ├─ POST /api/futc/payment/verify-face
       │    │
       │    └─ agents/face_verification_agent.py
       │         └─ FaceVerificationAgent.verify_human()
       │              ├─ decode_base64_image()
       │              ├─ detect_face() ← Haar Cascade
       │              ├─ detect_eyes() ← Blink detection
       │              └─ check_image_quality()
       │
       └─ POST /api/futc/payment/verify-card
            │
            └─ agents/card_rag_agent.py
                 └─ CardExtractionRAGAgent.process_card_image()
                      ├─ preprocess_image() ← CLAHE, denoise
                      ├─ extract_text_from_image() ← EasyOCR
                      ├─ extract_card_details() ← Regex patterns
                      ├─ validate_card_number() ← Luhn
                      ├─ validate_expiry() ← 3 months min
                      └─ fraud_detection() ← Risk scoring


## Success Path Summary
```
1. User has 0 credits, clicks premium feature
2. 402 Payment Required → Checkout modal opens
3. Trust Agent determines friction_level: high
4. Modal shows:
   ✓ Step 1: Face verification (enabled)
   ⏳ Step 2: Card verification (disabled)
   ⏳ Step 3: Payment (disabled, opacity 0.5)
5. User clicks "Verify Your Identity"
6. Webcam modal opens, user blinks
7. ✅ Face verified (85% confidence)
8. Card verification button enabled
9. User clicks "Verify Payment Method"
10. Upload modal opens, user drags test-card.jpg
11. Preview shows image, user clicks "Verify Card"
12. ✅ Card verified (risk: low)
13. Payment section enabled, success message shows
14. User selects 100 credits, clicks "Purchase"
15. ✅ Credits added, trust score increased
16. Modal closes, user can now use feature
```

---
**Generated**: Integration complete and ready for testing

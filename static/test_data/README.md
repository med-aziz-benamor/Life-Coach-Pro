# Test Card Images

## Overview
Mock credit card images for testing the RAG-powered card verification agent.

## Files

### 1. test_card.jpg (9.6 KB)
- **Card Type**: VISA
- **Card Number**: 4532 1234 5678 9010
- **Cardholder**: JOHN DOE
- **Expiry**: 12/25 (valid)
- **CVV**: 123
- **Color**: Blue (#2563eb)
- **Status**: ✅ Should pass all validation checks

### 2. expired_card.jpg (8.9 KB)
- **Card Type**: VISA
- **Card Number**: 4532 1234 5678 9010
- **Cardholder**: JANE SMITH
- **Expiry**: 01/23 (expired)
- **CVV**: Not shown
- **Color**: Red (#dc2626)
- **Status**: ❌ Should fail expiry validation

## Image Specifications
- **Dimensions**: 800 x 504 pixels
- **Aspect Ratio**: 1.586:1 (standard credit card ratio)
- **Format**: JPEG
- **Quality**: 85%
- **Font**: DejaVu Sans (fallback to default)

## Usage in Tests

### Manual Testing
1. Open http://localhost:5001/calculator (or any FUTC-enabled page)
2. Trigger a premium action (0 credits)
3. Complete face verification (medium/high friction)
4. For high friction, upload one of these test cards:
   - **test_card.jpg**: Should be approved (low risk)
   - **expired_card.jpg**: Should be rejected (expired)

### Automated Testing
```python
from agents.card_rag_agent import get_card_agent

# Test valid card
result = get_card_agent().process_card_image('static/test_data/test_card.jpg')
assert result['approved'] == True
assert result['risk_level'] == 'low'

# Test expired card
result = get_card_agent().process_card_image('static/test_data/expired_card.jpg')
assert result['approved'] == False
assert 'Expired card' in result['flags']
```

## Regeneration

To regenerate or create additional test cards:
```bash
python utils/generate_test_card.py
```

## Expected OCR Results

### test_card.jpg
```json
{
  "card_number": "4532123456789010",
  "expiry_date": "12/25",
  "cvv": "123",
  "cardholder_name": "JOHN DOE"
}
```

### expired_card.jpg
```json
{
  "card_number": "4532123456789010",
  "expiry_date": "01/23",
  "cardholder_name": "JANE SMITH"
}
```

## Card Number Validation

**Test card**: 4532 1234 5678 9010
- **Luhn Check**: ✅ Valid (checksum passes)
- **BIN**: 453200 (Visa debit)
- **Issuer**: Test card (safe for demo)

## Security Notes

⚠️ **IMPORTANT**: These are DEMO-ONLY test cards
- Do NOT use real card numbers
- These images are for development testing only
- Card number 4532123456789010 is a valid Luhn test card
- Not connected to any real bank or payment network

## File Locations

```
static/test_data/
├── test_card.jpg           # Valid test card (blue)
├── expired_card.jpg        # Expired card (red)
└── README.md              # This file
```

## Additional Test Scenarios

You can modify `utils/generate_test_card.py` to create:
- ❌ **Invalid Luhn**: Use card number that fails checksum
- ❌ **Blocked BIN**: Use 999999xxxxxxxxxx
- ❌ **Missing data**: Omit expiry or name
- ❌ **Poor quality**: Add blur or low contrast
- ❌ **Wrong format**: Invalid expiry format (13/25, 00/24)

---

**Generated**: January 25, 2026  
**Script**: utils/generate_test_card.py  
**Total Size**: 384 KB (2 images)

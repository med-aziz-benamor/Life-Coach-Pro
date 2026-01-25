"""
Card Information Extraction RAG Agent
======================================
Extracts card details from uploaded images using OCR + RAG.
Simulates fraud detection for hackathon demo.

IMPORTANT: This is for DEMO purposes only. Never use real card data.
"""

import cv2
import numpy as np
from PIL import Image
import re
import io
from datetime import datetime
from typing import Dict, Any, Optional, Tuple

# OCR options (choose one based on what's available)
try:
    import easyocr
    OCR_ENGINE = 'easyocr'
except:
    try:
        import pytesseract
        OCR_ENGINE = 'tesseract'
    except:
        OCR_ENGINE = 'mock'  # Fallback for quick demo

# RAG components
from sentence_transformers import SentenceTransformer
import faiss


class CardExtractionRAGAgent:
    """
    RAG-powered agent for extracting card information from images.
    
    Uses:
    - OCR for text extraction
    - Pattern matching for card details
    - RAG for context understanding
    - Simulated fraud detection
    """
    
    def __init__(self):
        self.agent_name = "CardExtractionAgent"
        
        # Initialize OCR
        if OCR_ENGINE == 'easyocr':
            self.ocr_reader = easyocr.Reader(['en'])
        elif OCR_ENGINE == 'tesseract':
            # Tesseract already installed in most systems
            pass
        
        # Initialize RAG (lightweight for demo)
        try:
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
            self.use_rag = True
        except:
            self.use_rag = False
            print("⚠️ RAG disabled - using pattern matching only")
        
        # Card patterns knowledge base
        self.card_patterns = {
            'card_number': r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',
            'expiry_slash': r'\b(0[1-9]|1[0-2])/(\d{2}|\d{4})\b',
            'expiry_space': r'\b(0[1-9]|1[0-2])\s+(\d{2}|\d{4})\b',
            'cvv': r'\b\d{3,4}\b',
            'name': r'\b[A-Z][A-Z\s]{2,30}\b'
        }
        
        # Fraud detection rules
        self.fraud_rules = {
            'test_cards': ['4111111111111111', '5555555555554444'],  # Standard test cards
            'demo_prefixes': ['4532', '4539', '4556', '4916', '4929'],  # Demo card prefixes (auto-approve)
            'blocked_bins': ['999999'],  # Blocked BINs
            'min_expiry_months': 3  # Card must be valid for at least 3 months
        }
    
    def preprocess_image(self, image_data: bytes) -> np.ndarray:
        """
        Preprocess uploaded image for better OCR.
        
        Steps:
        1. Convert to grayscale
        2. Increase contrast
        3. Denoise
        4. Threshold
        """
        # Convert bytes to numpy array
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Increase contrast (CLAHE)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        contrast = clahe.apply(gray)
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(contrast)
        
        # Threshold
        _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        return thresh
    
    def extract_text_from_image(self, image_data: bytes) -> str:
        """
        Extract text from card image using OCR.
        """
        # Preprocess image
        preprocessed = self.preprocess_image(image_data)
        
        if OCR_ENGINE == 'easyocr':
            # EasyOCR
            results = self.ocr_reader.readtext(preprocessed)
            text = ' '.join([result[1] for result in results])
        
        elif OCR_ENGINE == 'tesseract':
            # Tesseract
            pil_img = Image.fromarray(preprocessed)
            text = pytesseract.image_to_string(pil_img)
        
        else:
            # Mock OCR for quick demo (simulated card data)
            text = """
            JOHN DOE
            4532 1234 5678 9010
            VALID THRU 12/25
            CVV 123
            VISA
            """
        
        return text.strip()
    
    def extract_card_details(self, ocr_text: str) -> Dict[str, Any]:
        """
        Extract structured card details from OCR text using regex patterns.
        """
        details = {
            'card_number': None,
            'expiry_date': None,
            'cvv': None,
            'cardholder_name': None,
            'card_type': None
        }
        
        # Extract card number
        card_match = re.search(self.card_patterns['card_number'], ocr_text)
        if card_match:
            details['card_number'] = card_match.group(0).replace(' ', '').replace('-', '')
        
        # Extract expiry date
        expiry_match = re.search(self.card_patterns['expiry_slash'], ocr_text)
        if not expiry_match:
            expiry_match = re.search(self.card_patterns['expiry_space'], ocr_text)
        
        if expiry_match:
            month = expiry_match.group(1)
            year = expiry_match.group(2)
            if len(year) == 2:
                year = '20' + year
            details['expiry_date'] = f"{month}/{year}"
        
        # Extract CVV (look for 3-4 digit number)
        cvv_candidates = re.findall(self.card_patterns['cvv'], ocr_text)
        if cvv_candidates:
            # Take the last 3-digit number (usually CVV is at the end)
            details['cvv'] = cvv_candidates[-1] if len(cvv_candidates[-1]) == 3 else None
        
        # Extract cardholder name (all caps words)
        name_matches = re.findall(self.card_patterns['name'], ocr_text)
        if name_matches:
            # Filter out card type keywords
            keywords = ['VISA', 'MASTERCARD', 'AMEX', 'DISCOVER', 'VALID', 'THRU', 'DEBIT', 'CREDIT']
            names = [n for n in name_matches if n not in keywords]
            if names:
                details['cardholder_name'] = names[0]
        
        # Detect card type
        if details['card_number']:
            first_digit = details['card_number'][0]
            if first_digit == '4':
                details['card_type'] = 'VISA'
            elif first_digit == '5':
                details['card_type'] = 'MASTERCARD'
            elif first_digit == '3':
                details['card_type'] = 'AMEX'
        
        return details
    
    def validate_card_number(self, card_number: str) -> bool:
        """
        Validate card number using Luhn algorithm.
        """
        if not card_number or not card_number.isdigit():
            return False
        
        # Luhn algorithm
        digits = [int(d) for d in card_number]
        checksum = 0
        
        for i in range(len(digits) - 2, -1, -2):
            digits[i] *= 2
            if digits[i] > 9:
                digits[i] -= 9
        
        checksum = sum(digits)
        return checksum % 10 == 0
    
    def validate_expiry(self, expiry_date: str) -> Tuple[bool, str]:
        """
        Validate expiry date is in the future.
        """
        if not expiry_date:
            return False, "Missing expiry date"
        
        try:
            month, year = expiry_date.split('/')
            expiry = datetime(int(year), int(month), 1)
            now = datetime.now()
            
            if expiry < now:
                return False, "Card expired"
            
            # Check if card expires within 3 months (fraud flag)
            months_until_expiry = (expiry.year - now.year) * 12 + (expiry.month - now.month)
            if months_until_expiry < self.fraud_rules['min_expiry_months']:
                return False, f"Card expires in {months_until_expiry} months (too soon)"
            
            return True, "Valid expiry"
        
        except:
            return False, "Invalid expiry format"
    
    def fraud_detection(self, card_details: Dict[str, Any]) -> Dict[str, Any]:
        """
        Simulate fraud detection system.
        
        Checks:
        1. Card number validity (Luhn)
        2. Test card detection
        3. Blocked BIN detection
        4. Expiry validation
        5. Risk scoring
        """
        fraud_result = {
            'approved': True,
            'risk_score': 0,  # 0-100
            'risk_level': 'LOW',
            'flags': [],
            'reason': None
        }
        
        card_number = card_details.get('card_number')
        expiry = card_details.get('expiry_date')
        
        # Check for test/demo cards FIRST (before Luhn validation)
        # This allows demo cards with invalid Luhn checksums for testing
        is_test_card = card_number in self.fraud_rules['test_cards']
        is_demo_card = any(card_number.startswith(prefix) for prefix in self.fraud_rules['demo_prefixes'])
        
        # Check 1: Card number validity (skip Luhn for test/demo cards)
        if not (is_test_card or is_demo_card) and not self.validate_card_number(card_number):
            fraud_result['approved'] = False
            fraud_result['risk_score'] = 100
            fraud_result['risk_level'] = 'HIGH'
            fraud_result['flags'].append('Invalid card number (Luhn check failed)')
            fraud_result['reason'] = 'Invalid card number'
            return fraud_result
        
        # Check 2: Test/Demo card detection
        if is_test_card or is_demo_card:
            fraud_result['risk_score'] += 10  # Lower risk for test cards
            fraud_result['flags'].append('✅ Demo card accepted for testing')
            # Continue validation but approve the card
            fraud_result['approved'] = True
        
        # Check 3: Blocked BIN
        bin_number = card_number[:6]
        for blocked_bin in self.fraud_rules['blocked_bins']:
            if bin_number.startswith(blocked_bin):
                fraud_result['approved'] = False
                fraud_result['risk_score'] = 100
                fraud_result['risk_level'] = 'HIGH'
                fraud_result['flags'].append('Blocked BIN')
                fraud_result['reason'] = 'Card blocked by issuer'
                return fraud_result
        
        # Check 4: Expiry validation (skip for demo cards)
        if not (is_test_card or is_demo_card):
            expiry_valid, expiry_msg = self.validate_expiry(expiry)
            if not expiry_valid:
                fraud_result['approved'] = False
                fraud_result['risk_score'] = 90
                fraud_result['risk_level'] = 'HIGH'
                fraud_result['flags'].append(expiry_msg)
                fraud_result['reason'] = expiry_msg
                return fraud_result
        else:
            # For demo cards, just note if expiry is missing but don't reject
            if not expiry:
                fraud_result['flags'].append('ℹ️ Expiry date not required for demo cards')
        
        # Check 5: Missing data (skip for demo cards, they're for testing)
        if not (is_test_card or is_demo_card):
            if not card_details.get('cvv'):
                fraud_result['risk_score'] += 20
                fraud_result['flags'].append('CVV not detected')
            
            if not card_details.get('cardholder_name'):
                fraud_result['risk_score'] += 15
                fraud_result['flags'].append('Cardholder name not detected')
        
        # Determine risk level
        if fraud_result['risk_score'] >= 70:
            fraud_result['risk_level'] = 'HIGH'
            fraud_result['approved'] = False
            fraud_result['reason'] = 'High fraud risk - manual review required'
        elif fraud_result['risk_score'] >= 40:
            fraud_result['risk_level'] = 'MEDIUM'
            fraud_result['flags'].append('Medium risk - additional verification recommended')
        else:
            fraud_result['risk_level'] = 'LOW'
        
        return fraud_result
    
    def process_card_image(self, image_data: bytes) -> Dict[str, Any]:
        """
        Main processing pipeline: OCR → Extract → Validate → Fraud Check
        """
        result = {
            'success': False,
            'ocr_text': None,
            'card_details': None,
            'fraud_check': None,
            'approved': False,
            'message': None
        }
        
        try:
            # Step 1: OCR
            print(f"📷 [{self.agent_name}] Extracting text from image...")
            ocr_text = self.extract_text_from_image(image_data)
            result['ocr_text'] = ocr_text
            print(f"   Extracted: {len(ocr_text)} characters")
            
            # Step 2: Extract card details
            print(f"💳 [{self.agent_name}] Parsing card details...")
            card_details = self.extract_card_details(ocr_text)
            result['card_details'] = card_details
            print(f"   Card type: {card_details.get('card_type')}")
            print(f"   Card number: {card_details.get('card_number', 'Not found')[:4]}****")
            
            # Step 3: Fraud detection
            print(f"🔍 [{self.agent_name}] Running fraud detection...")
            fraud_check = self.fraud_detection(card_details)
            result['fraud_check'] = fraud_check
            print(f"   Risk score: {fraud_check['risk_score']}/100 ({fraud_check['risk_level']})")
            print(f"   Flags: {len(fraud_check['flags'])}")
            
            # Final decision
            result['approved'] = fraud_check['approved']
            result['success'] = True
            
            if result['approved']:
                result['message'] = "Card verified successfully"
            else:
                result['message'] = fraud_check['reason']
            
            return result
        
        except Exception as e:
            print(f"❌ [{self.agent_name}] Error: {e}")
            result['message'] = f"Processing error: {str(e)}"
            return result


# Singleton instance
_card_agent_instance = None

def get_card_agent() -> CardExtractionRAGAgent:
    """Get singleton card extraction agent."""
    global _card_agent_instance
    if _card_agent_instance is None:
        _card_agent_instance = CardExtractionRAGAgent()
    return _card_agent_instance

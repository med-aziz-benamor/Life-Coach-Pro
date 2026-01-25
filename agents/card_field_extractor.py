"""
Card Field Extractor with Template Learning
============================================
Extracts specific fields from credit cards using OCR and pattern matching.

Recognizes:
- Front: 16-digit card number, expiration date, cardholder name
- Back: 3-digit CVV code

Can learn from reference images to improve accuracy.
"""

import cv2
import numpy as np
from PIL import Image
import re
import io
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime

# OCR setup
try:
    import easyocr
    OCR_ENGINE = 'easyocr'
    print("✅ Using EasyOCR")
except ImportError:
    try:
        import pytesseract
        OCR_ENGINE = 'tesseract'
        print("✅ Using Tesseract")
    except ImportError:
        OCR_ENGINE = 'mock'
        print("⚠️ No OCR engine - using mock mode")


class CardFieldExtractor:
    """
    Advanced card field extraction with template learning.
    """

    def __init__(self, reference_front=None, reference_back=None):
        self.agent_name = "CardFieldExtractor"

        # Initialize OCR
        if OCR_ENGINE == 'easyocr':
            self.reader = easyocr.Reader(['en'], gpu=False)

        # Reference templates (for learning card layout)
        self.reference_front = reference_front
        self.reference_back = reference_back

        # Field patterns
        self.patterns = {
            'card_number': r'\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b',
            'card_number_grouped': r'(\d{4})[\s\-]?(\d{4})[\s\-]?(\d{4})[\s\-]?(\d{4})',
            'expiry_slash': r'\b(0[1-9]|1[0-2])[\/\-](20)?(\d{2})\b',
            'expiry_words': r'(?:VALID\s+THRU|EXP|EXPIRES?)\s*:?\s*(0[1-9]|1[0-2])[\/\-](\d{2,4})',
            # Pattern for expiry without slash (OCR sometimes misses it): 1225 or 12125
            'expiry_noslash': r'\b(0[1-9]|1[0-2])[\s]?(20)?(\d{2})\b',
            # Pattern for MMYY format without separator
            'expiry_compact': r'(?:THRU|EXP)[:\s]*["\']?(\d{2})[\s/]?(\d{2,4})',
            'cvv': r'\b\d{3}\b',
            'name': r'\b[A-Z][A-Z\s]{2,40}\b'
        }

        # Known card type keywords (to filter out from name)
        self.card_keywords = [
            'VISA', 'MASTERCARD', 'AMEX', 'DISCOVER', 'DEBIT', 'CREDIT',
            'PLATINUM', 'GOLD', 'SILVER', 'CLASSIC', 'PREMIER', 'REWARDS',
            'VALID', 'THRU', 'FROM', 'CARD', 'MEMBER', 'SINCE',
            'WALDTHRU', 'VALIDTHRU'  # OCR misreads
        ]

        print(f"✅ {self.agent_name} initialized")

    def load_reference_images(self, front_path: str, back_path: str):
        """Load reference card images for template learning."""
        try:
            self.reference_front = cv2.imread(front_path)
            self.reference_back = cv2.imread(back_path)

            if self.reference_front is not None and self.reference_back is not None:
                print(f"✅ Loaded reference images")
                print(f"   Front: {self.reference_front.shape}")
                print(f"   Back: {self.reference_back.shape}")
                return True
            else:
                print("❌ Failed to load reference images")
                return False
        except Exception as e:
            print(f"❌ Error loading references: {e}")
            return False

    def preprocess_card_image(self, image_data: bytes, enhance_for: str = 'general') -> np.ndarray:
        """
        Preprocess card image for OCR with field-specific enhancement.

        Args:
            image_data: Raw image bytes
            enhance_for: 'number', 'text', or 'general'
        """
        # Convert bytes to numpy array
        nparr = np.frombuffer(image_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        # Resize if too large (for faster processing)
        max_width = 1200
        if img.shape[1] > max_width:
            scale = max_width / img.shape[1]
            new_width = int(img.shape[1] * scale)
            new_height = int(img.shape[0] * scale)
            img = cv2.resize(img, (new_width, new_height))

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        if enhance_for == 'number':
            # Enhance for embossed numbers
            # Numbers are often raised/embossed on cards

            # Increase contrast
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # Sharpen
            kernel = np.array([[-1,-1,-1],
                              [-1, 9,-1],
                              [-1,-1,-1]])
            enhanced = cv2.filter2D(enhanced, -1, kernel)

            # Threshold
            _, binary = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            return binary

        elif enhance_for == 'text':
            # Enhance for printed text (name, CVV)

            # Denoise
            denoised = cv2.fastNlMeansDenoising(gray)

            # Adaptive threshold
            binary = cv2.adaptiveThreshold(
                denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )

            return binary

        else:
            # General enhancement
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)

            # Bilateral filter to reduce noise while keeping edges
            filtered = cv2.bilateralFilter(enhanced, 9, 75, 75)

            return filtered

    def extract_text_with_ocr(self, image: np.ndarray) -> List[Dict]:
        """
        Extract all text from image using OCR.

        Returns list of detected text with bounding boxes and confidence.
        """
        if OCR_ENGINE == 'easyocr':
            # EasyOCR returns: [[bbox, text, confidence], ...]
            results = self.reader.readtext(image)

            extracted = []
            for bbox, text, conf in results:
                extracted.append({
                    'text': text,
                    'confidence': conf,
                    'bbox': bbox
                })

            return extracted

        elif OCR_ENGINE == 'tesseract':
            # Tesseract
            pil_img = Image.fromarray(image)

            # Get detailed data
            data = pytesseract.image_to_data(pil_img, output_type=pytesseract.Output.DICT)

            extracted = []
            n_boxes = len(data['text'])
            for i in range(n_boxes):
                if int(data['conf'][i]) > 0:  # Only confident detections
                    extracted.append({
                        'text': data['text'][i],
                        'confidence': int(data['conf'][i]) / 100,
                        'bbox': [
                            data['left'][i],
                            data['top'][i],
                            data['width'][i],
                            data['height'][i]
                        ]
                    })

            return extracted

        else:
            # Mock mode - return simulated data
            return [
                {'text': '4532 1234 5678 9010', 'confidence': 0.95, 'bbox': [[100, 200], [400, 200], [400, 250], [100, 250]]},
                {'text': 'JOHN DOE', 'confidence': 0.90, 'bbox': [[100, 300], [300, 300], [300, 350], [100, 350]]},
                {'text': '12/25', 'confidence': 0.92, 'bbox': [[100, 400], [200, 400], [200, 450], [100, 450]]},
                {'text': '123', 'confidence': 0.88, 'bbox': [[250, 200], [320, 200], [320, 250], [250, 250]]}
            ]

    def extract_card_number(self, ocr_results: List[Dict]) -> Optional[Dict]:
        """Extract 16-digit card number."""
        all_text = ' '.join([r['text'] for r in ocr_results])

        # Try to find 16-digit number
        match = re.search(self.patterns['card_number_grouped'], all_text)

        if match:
            # Clean and format
            full_number = ''.join(match.groups())
            formatted = f"{match.group(1)} {match.group(2)} {match.group(3)} {match.group(4)}"

            # Determine card type from first digit
            first_digit = full_number[0]
            card_type = {
                '4': 'VISA',
                '5': 'MASTERCARD',
                '3': 'AMEX',
                '6': 'DISCOVER'
            }.get(first_digit, 'UNKNOWN')

            # Get BIN (first 6 digits)
            bin_number = full_number[:6]

            return {
                'number': full_number,
                'formatted': formatted,
                'masked': f"{match.group(1)} **** **** {match.group(4)}",
                'type': card_type,
                'bin': bin_number,
                'confidence': 0.95  # High confidence if pattern matches
            }

        return None

    def extract_expiry_date(self, ocr_results: List[Dict]) -> Optional[Dict]:
        """Extract expiration date."""
        all_text = ' '.join([r['text'] for r in ocr_results])
        month = None
        year = None

        # Try pattern with words first (VALID THRU, EXP, etc.)
        match = re.search(self.patterns['expiry_words'], all_text, re.IGNORECASE)
        if match:
            month = match.group(1)
            year = match.group(2)
            if len(year) == 2:
                year = '20' + year

        # Try simple slash pattern
        if not month:
            match = re.search(self.patterns['expiry_slash'], all_text)
            if match:
                month = match.group(1)
                year = match.group(3)
                if len(year) == 2:
                    year = '20' + year

        # Try compact format (THRU"1225 or similar)
        if not month:
            match = re.search(self.patterns['expiry_compact'], all_text, re.IGNORECASE)
            if match:
                month = match.group(1)
                year = match.group(2)
                if len(year) == 2:
                    year = '20' + year

        # Try finding MMYY pattern near THRU/VALID keywords
        if not month:
            # Look for 4-5 digit sequences that could be MMYY or MM1YY
            thru_match = re.search(r'THRU[:\s"\']*(\d{4,5})', all_text, re.IGNORECASE)
            if thru_match:
                digits = thru_match.group(1)
                if len(digits) == 4:  # MMYY
                    month = digits[:2]
                    year = '20' + digits[2:]
                elif len(digits) == 5:  # MM1YY (OCR added extra digit)
                    month = digits[:2]
                    year = '20' + digits[3:]  # Skip middle digit

        # Try standalone no-slash pattern as last resort
        if not month:
            match = re.search(self.patterns['expiry_noslash'], all_text)
            if match:
                month = match.group(1)
                year = match.group(3) if match.group(3) else match.group(2)
                if year and len(year) == 2:
                    year = '20' + year

        if month and year:
            # Validate
            try:
                expiry_date = datetime(int(year), int(month), 1)
                now = datetime.now()
                is_expired = expiry_date < now

                months_until_expiry = (expiry_date.year - now.year) * 12 + (expiry_date.month - now.month)

                return {
                    'month': month,
                    'year': year,
                    'formatted': f"{month}/{year[-2:]}",
                    'full_date': expiry_date.strftime('%m/%Y'),
                    'is_expired': is_expired,
                    'months_remaining': months_until_expiry,
                    'confidence': 0.90
                }
            except:
                pass

        return None

    def extract_cardholder_name(self, ocr_results: List[Dict]) -> Optional[Dict]:
        """Extract cardholder name."""
        # Find all capitalized text
        candidates = []

        # Short keywords to filter (3 letters or less that are likely not names)
        short_keywords = ['VSA', 'VIS', 'ISA', 'DOB', 'EXP', 'CVV', 'PIN', 'ATM', 'USA']

        for result in ocr_results:
            text = result['text'].strip()

            # Must be all caps and letters/spaces only
            if text.isupper() and re.match(r'^[A-Z\s]+$', text) and len(text) >= 3:
                # Skip short keywords
                if text in short_keywords:
                    continue

                # Skip text that exactly matches card keywords
                if text in self.card_keywords:
                    continue

                # Skip text that contains card type names
                if any(kw in text for kw in ['VISA', 'MASTER', 'AMEX', 'DISCOVER']):
                    continue

                # Prefer names with spaces (first + last name format)
                has_space = ' ' in text
                word_count = len(text.split())

                # Skip single short words (likely not a name)
                if not has_space and len(text) <= 4:
                    continue

                candidates.append({
                    'text': text,
                    'confidence': result['confidence'],
                    'has_space': has_space,
                    'word_count': word_count,
                    'length': len(text)
                })

        if candidates:
            # Prioritize: names with spaces > longer names > higher confidence
            candidates.sort(key=lambda x: (
                x['has_space'],      # Prefer names with spaces
                x['word_count'],     # More words = more likely a full name
                x['length'],         # Longer text
                x['confidence']      # Higher confidence
            ), reverse=True)

            best = candidates[0]

            return {
                'name': best['text'],
                'confidence': best['confidence']
            }

        return None

    def extract_cvv(self, ocr_results: List[Dict]) -> Optional[Dict]:
        """Extract 3-digit CVV code."""
        # CVV is typically isolated 3-digit number on back

        for result in ocr_results:
            text = result['text'].strip()

            # Must be exactly 3 digits
            if re.match(r'^\d{3}$', text):
                return {
                    'cvv': text,
                    'masked': '***',
                    'confidence': result['confidence']
                }

        # Fallback: search in combined text
        all_text = ' '.join([r['text'] for r in ocr_results])
        cvv_matches = re.findall(self.patterns['cvv'], all_text)

        if cvv_matches:
            # Take the last 3-digit number (CVV usually at bottom)
            return {
                'cvv': cvv_matches[-1],
                'masked': '***',
                'confidence': 0.70  # Lower confidence
            }

        return None

    def process_front_side(self, image_data: bytes) -> Dict[str, Any]:
        """
        Process front side of card.

        Extracts: card number, expiry date, cardholder name
        """
        print(f"🔍 [{self.agent_name}] Processing FRONT side...")

        result = {
            'success': False,
            'side': 'front',
            'fields': {},
            'missing_fields': [],
            'ocr_text': None
        }

        try:
            # Preprocess for numbers
            img_numbers = self.preprocess_card_image(image_data, enhance_for='number')

            # Preprocess for text
            img_text = self.preprocess_card_image(image_data, enhance_for='text')

            # Extract with OCR (try both preprocessed versions)
            ocr_results_numbers = self.extract_text_with_ocr(img_numbers)
            ocr_results_text = self.extract_text_with_ocr(img_text)

            # Combine results
            ocr_results = ocr_results_numbers + ocr_results_text

            # Store raw OCR text
            result['ocr_text'] = ' '.join([r['text'] for r in ocr_results])
            print(f"   OCR extracted: {result['ocr_text']}")

            # Extract card number
            card_number = self.extract_card_number(ocr_results)
            if card_number:
                result['fields']['card_number'] = card_number
                print(f"   ✅ Card number: {card_number['masked']}")
            else:
                result['missing_fields'].append('card_number')
                print(f"   ❌ Card number not found")

            # Extract expiry
            expiry = self.extract_expiry_date(ocr_results)
            if expiry:
                result['fields']['expiry_date'] = expiry
                print(f"   ✅ Expiry: {expiry['formatted']}")
            else:
                result['missing_fields'].append('expiry_date')
                print(f"   ❌ Expiry date not found")

            # Extract name
            name = self.extract_cardholder_name(ocr_results)
            if name:
                result['fields']['cardholder_name'] = name
                print(f"   ✅ Name: {name['name']}")
            else:
                result['missing_fields'].append('cardholder_name')
                print(f"   ❌ Cardholder name not found")

            # Success if we got at least card number
            result['success'] = 'card_number' in result['fields']

            return result

        except Exception as e:
            print(f"❌ Error processing front: {e}")
            result['error'] = str(e)
            return result

    def process_back_side(self, image_data: bytes) -> Dict[str, Any]:
        """
        Process back side of card.

        Extracts: CVV code
        """
        print(f"🔍 [{self.agent_name}] Processing BACK side...")

        result = {
            'success': False,
            'side': 'back',
            'fields': {},
            'missing_fields': [],
            'ocr_text': None
        }

        try:
            # Preprocess for text (CVV is printed text)
            img = self.preprocess_card_image(image_data, enhance_for='text')

            # Extract with OCR
            ocr_results = self.extract_text_with_ocr(img)

            # Store raw OCR text
            result['ocr_text'] = ' '.join([r['text'] for r in ocr_results])
            print(f"   OCR extracted: {result['ocr_text']}")

            # Extract CVV
            cvv = self.extract_cvv(ocr_results)
            if cvv:
                result['fields']['cvv'] = cvv
                print(f"   ✅ CVV: {cvv['masked']}")
            else:
                result['missing_fields'].append('cvv')
                print(f"   ❌ CVV not found")

            result['success'] = 'cvv' in result['fields']

            return result

        except Exception as e:
            print(f"❌ Error processing back: {e}")
            result['error'] = str(e)
            return result


# Singleton instance
_card_field_extractor = None

def get_card_field_extractor() -> CardFieldExtractor:
    """Get singleton card field extractor."""
    global _card_field_extractor
    if _card_field_extractor is None:
        _card_field_extractor = CardFieldExtractor()

        # Try to load reference images if they exist
        import os
        front_ref = 'static/card_templates/card_front_reference.jpg'
        back_ref = 'static/card_templates/card_back_reference.jpg'

        if os.path.exists(front_ref) and os.path.exists(back_ref):
            _card_field_extractor.load_reference_images(front_ref, back_ref)

    return _card_field_extractor

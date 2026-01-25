"""
Test Field Extraction System
=============================
Tests the card field extractor with generated test images.
"""

from agents.card_field_extractor import get_card_field_extractor
import os

def test_field_extraction():
    """Test extracting fields from front and back."""
    print("\n🧪 Testing Card Field Extraction")
    print("=" * 60)

    # Get extractor
    extractor = get_card_field_extractor()

    # Test files
    front_path = 'static/card_templates/test_card_front.jpg'
    back_path = 'static/card_templates/test_card_back.jpg'

    if not os.path.exists(front_path):
        print(f"❌ Front card not found. Run: python utils/generate_realistic_card.py")
        return False

    if not os.path.exists(back_path):
        print(f"❌ Back card not found. Run: python utils/generate_realistic_card.py")
        return False

    # Load images
    with open(front_path, 'rb') as f:
        front_data = f.read()

    with open(back_path, 'rb') as f:
        back_data = f.read()

    print(f"\n📸 Testing FRONT side extraction...")
    print("-" * 60)
    front_result = extractor.process_front_side(front_data)

    print(f"\n📊 Front Results:")
    print(f"   Success: {front_result['success']}")
    print(f"   Fields found: {list(front_result['fields'].keys())}")
    print(f"   Missing: {front_result['missing_fields']}")

    if 'card_number' in front_result['fields']:
        cn = front_result['fields']['card_number']
        print(f"\n   💳 Card Number:")
        print(f"      Number: {cn['masked']}")
        print(f"      Type: {cn['type']}")
        print(f"      Confidence: {cn['confidence']:.2f}")

    if 'expiry_date' in front_result['fields']:
        exp = front_result['fields']['expiry_date']
        print(f"\n   📅 Expiry Date:")
        print(f"      Date: {exp['formatted']}")
        print(f"      Expired: {exp['is_expired']}")
        print(f"      Months remaining: {exp['months_remaining']}")

    if 'cardholder_name' in front_result['fields']:
        name = front_result['fields']['cardholder_name']
        print(f"\n   👤 Cardholder:")
        print(f"      Name: {name['name']}")
        print(f"      Confidence: {name['confidence']:.2f}")

    print(f"\n📸 Testing BACK side extraction...")
    print("-" * 60)
    back_result = extractor.process_back_side(back_data)

    print(f"\n📊 Back Results:")
    print(f"   Success: {back_result['success']}")
    print(f"   Fields found: {list(back_result['fields'].keys())}")
    print(f"   Missing: {back_result['missing_fields']}")

    if 'cvv' in back_result['fields']:
        cvv = back_result['fields']['cvv']
        print(f"\n   🔒 CVV:")
        print(f"      Value: {cvv['masked']}")
        print(f"      Confidence: {cvv['confidence']:.2f}")

    # Overall success
    all_fields = front_result['success'] and back_result['success']
    required_fields = ['card_number', 'expiry_date', 'cardholder_name', 'cvv']
    found_fields = (
        list(front_result['fields'].keys()) +
        list(back_result['fields'].keys())
    )
    all_required_found = all(field in found_fields for field in required_fields)

    print(f"\n" + "=" * 60)
    if all_required_found:
        print("✅ ALL REQUIRED FIELDS EXTRACTED SUCCESSFULLY!")
        return True
    else:
        missing = [f for f in required_fields if f not in found_fields]
        print(f"❌ MISSING FIELDS: {', '.join(missing)}")
        return False

if __name__ == '__main__':
    success = test_field_extraction()
    exit(0 if success else 1)

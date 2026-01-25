"""
Test the generated card images with OCR agent.
"""

from agents.card_rag_agent import get_card_agent
import json

print('Testing card OCR on generated images...\n')

# Test valid card
print('1️⃣  Testing test_card.jpg (valid):')
print('=' * 50)
with open('static/test_data/test_card.jpg', 'rb') as f:
    image_bytes = f.read()

agent = get_card_agent()
result = agent.process_card_image(image_bytes)

# Remove sensitive data for display
if result.get('card_details'):
    display_result = result.copy()
    if 'card_details' in display_result:
        del display_result['card_details']
    print(json.dumps(display_result, indent=2))
else:
    print(json.dumps(result, indent=2))
print()

# Test expired card
print('2️⃣  Testing expired_card.jpg (expired):')
print('=' * 50)
with open('static/test_data/expired_card.jpg', 'rb') as f:
    image_bytes2 = f.read()

result2 = agent.process_card_image(image_bytes2)
if result2.get('card_details'):
    display_result2 = result2.copy()
    if 'card_details' in display_result2:
        del display_result2['card_details']
    print(json.dumps(display_result2, indent=2))
else:
    print(json.dumps(result2, indent=2))

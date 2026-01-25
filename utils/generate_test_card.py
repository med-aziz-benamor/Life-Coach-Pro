"""
Generate Test Card Images
==========================
Creates mock credit card images for testing the RAG agent.
"""

from PIL import Image, ImageDraw, ImageFont
import os

def create_test_card(output_path='static/test_data/test_card.jpg'):
    """Create a test card image with readable text."""
    
    # Create directory if needed
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # Create image (credit card size ratio: 85.6mm x 53.98mm ≈ 1.586:1)
    width, height = 800, 504
    img = Image.new('RGB', (width, height), color='#2563eb')
    draw = ImageDraw.Draw(img)
    
    # Try to use a font, fallback to default
    try:
        font_large = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40)
        font_medium = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 32)
        font_small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 24)
    except:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
    
    # Add card type
    draw.text((50, 50), 'VISA', fill='white', font=font_large)
    
    # Add card number
    card_number = '4532 1234 5678 9010'
    draw.text((50, 250), card_number, fill='white', font=font_large)
    
    # Add name
    draw.text((50, 350), 'JOHN DOE', fill='white', font=font_medium)
    
    # Add expiry
    draw.text((50, 420), 'VALID THRU', fill='#93c5fd', font=font_small)
    draw.text((200, 410), '12/25', fill='white', font=font_medium)
    
    # Add CVV (on back, but we'll show for demo)
    draw.text((650, 420), 'CVV', fill='#93c5fd', font=font_small)
    draw.text((650, 450), '123', fill='white', font=font_small)
    
    # Save
    img.save(output_path, 'JPEG', quality=85)
    print(f'✅ Test card created: {output_path}')
    
    return output_path

if __name__ == '__main__':
    create_test_card()
    
    # Create a few variations
    print('\nCreating test card variations...')
    
    # Expired card
    img2 = Image.new('RGB', (800, 504), color='#dc2626')
    draw2 = ImageDraw.Draw(img2)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40)
    except:
        font = ImageFont.load_default()
    
    draw2.text((50, 50), 'VISA', fill='white', font=font)
    draw2.text((50, 250), '4532 1234 5678 9010', fill='white', font=font)
    draw2.text((50, 350), 'JANE SMITH', fill='white', font=font)
    draw2.text((200, 410), '01/23', fill='white', font=font)  # Expired
    img2.save('static/test_data/expired_card.jpg', 'JPEG', quality=85)
    print('✅ Expired card created: static/test_data/expired_card.jpg')
    
    print('\n✅ All test cards created!')

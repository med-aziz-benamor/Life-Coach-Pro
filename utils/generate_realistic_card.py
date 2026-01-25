"""
Generate Realistic Test Card Images
====================================
Creates test card images matching specific card layout for testing.
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os
import random

def create_realistic_card_front(
    output_path='static/card_templates/test_card_front.jpg',
    card_number='4532 1234 5678 9010',
    cardholder_name='JOHN DOE',
    expiry_date='12/25',
    card_type='VISA'
):
    """
    Create realistic front card image.
    """
    # Card dimensions (ISO/IEC 7810 - 85.60 × 53.98 mm @ 300 DPI)
    width, height = 1016, 641

    # Create base image with gradient
    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)

    # Gradient background
    for y in range(height):
        # Blue gradient
        r = int(37 + (y / height) * 20)
        g = int(99 + (y / height) * 30)
        b = int(235 - (y / height) * 20)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Add subtle texture
    for _ in range(2000):
        x = random.randint(0, width - 1)
        y = random.randint(0, height - 1)
        brightness = random.randint(-10, 10)
        pixel = img.getpixel((x, y))
        new_pixel = tuple(max(0, min(255, c + brightness)) for c in pixel)
        draw.point((x, y), fill=new_pixel)

    # Load fonts - try multiple paths for cross-platform support
    font_paths = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/System/Library/Fonts/Helvetica.ttc',
        '/Library/Fonts/Arial.ttf',
        'C:/Windows/Fonts/arial.ttf'
    ]

    font_large = None
    for path in font_paths:
        try:
            font_large = ImageFont.truetype(path, 70)
            font_medium = ImageFont.truetype(path, 50)
            font_small = ImageFont.truetype(path, 36)
            font_tiny = ImageFont.truetype(path, 28)
            break
        except:
            continue

    if font_large is None:
        font_large = ImageFont.load_default()
        font_medium = font_large
        font_small = font_large
        font_tiny = font_large

    # Add card type logo (top left)
    draw.text((60, 60), card_type, fill='white', font=font_medium)

    # Add chip image placeholder (simplified gold rectangle)
    chip_x, chip_y = 100, 220
    chip_w, chip_h = 100, 80
    draw.rounded_rectangle(
        [(chip_x, chip_y), (chip_x + chip_w, chip_y + chip_h)],
        radius=10,
        fill='#FFD700',
        outline='#DAA520',
        width=3
    )
    # Chip details
    for i in range(3):
        for j in range(4):
            draw.rectangle(
                [(chip_x + 20 + j*20, chip_y + 20 + i*20),
                 (chip_x + 35 + j*20, chip_y + 35 + i*20)],
                fill='#DAA520'
            )

    # Add card number (embossed effect)
    number_y = 380
    # Shadow
    draw.text((102, number_y + 2), card_number, fill=(0, 0, 0, 60), font=font_large)
    # Main text
    draw.text((100, number_y), card_number, fill='white', font=font_large)

    # Add "VALID THRU" label
    label_y = 500
    draw.text((100, label_y), 'VALID THRU', fill=(255, 255, 255, 180), font=font_tiny)

    # Add expiry date
    expiry_y = 540
    # Shadow
    draw.text((102, expiry_y + 2), expiry_date, fill=(0, 0, 0, 60), font=font_small)
    # Main text
    draw.text((100, expiry_y), expiry_date, fill='white', font=font_small)

    # Add cardholder name
    name_y = 500
    name_x = 400
    # Shadow
    draw.text((name_x + 2, name_y + 2), cardholder_name, fill=(0, 0, 0, 60), font=font_small)
    # Main text
    draw.text((name_x, name_y), cardholder_name, fill='white', font=font_small)

    # Add contactless symbol (simplified)
    contactless_x = width - 120
    contactless_y = 100
    for i in range(3):
        draw.arc(
            [(contactless_x - i*15, contactless_y - i*15),
             (contactless_x + 50 + i*15, contactless_y + 50 + i*15)],
            start=225,
            end=315,
            fill=(255, 255, 255, 150),
            width=4
        )

    # Slight blur for realism
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))

    # Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path, 'JPEG', quality=90)
    print(f'✅ Front card saved: {output_path}')

    return output_path


def create_realistic_card_back(
    output_path='static/card_templates/test_card_back.jpg',
    cvv='123'
):
    """
    Create realistic back card image.
    """
    # Card dimensions
    width, height = 1016, 641

    # Create base image
    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)

    # Gradient background (slightly different from front)
    for y in range(height):
        r = int(50 + (y / height) * 20)
        g = int(110 + (y / height) * 25)
        b = int(220 - (y / height) * 15)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    # Magnetic stripe (black)
    stripe_y = 80
    stripe_h = 60
    draw.rectangle(
        [(0, stripe_y), (width, stripe_y + stripe_h)],
        fill='#000000'
    )
    # Magnetic stripe details (brown/rust lines)
    for i in range(5):
        offset = i * 12
        draw.line(
            [(0, stripe_y + offset), (width, stripe_y + offset)],
            fill='#8B4513',
            width=2
        )

    # Signature panel (white)
    sig_y = 200
    sig_h = 50
    draw.rectangle(
        [(60, sig_y), (width - 60, sig_y + sig_h)],
        fill='white'
    )

    # Load fonts
    font_paths = [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf',
        '/System/Library/Fonts/Helvetica.ttc',
        '/Library/Fonts/Arial.ttf',
        'C:/Windows/Fonts/arial.ttf'
    ]

    font_sig = None
    for path in font_paths:
        try:
            font_sig = ImageFont.truetype(path, 32)
            font_cvv = ImageFont.truetype(path, 32)
            font_tiny = ImageFont.truetype(path, 20)
            font_micro = ImageFont.truetype(path, 14)
            font_bank = ImageFont.truetype(path, 28)
            break
        except:
            continue

    if font_sig is None:
        font_sig = ImageFont.load_default()
        font_cvv = font_sig
        font_tiny = font_sig
        font_micro = font_sig
        font_bank = font_sig

    draw.text((80, sig_y + 10), 'John Doe', fill='#1a1a1a', font=font_sig)

    # CVV panel (white box)
    cvv_y = 280
    cvv_box_w = 100
    cvv_box_h = 40
    cvv_x = width - 200

    draw.rectangle(
        [(cvv_x, cvv_y), (cvv_x + cvv_box_w, cvv_y + cvv_box_h)],
        fill='white',
        outline='#cccccc',
        width=2
    )

    # CVV text - center in box
    cvv_text_bbox = draw.textbbox((0, 0), cvv, font=font_cvv)
    cvv_text_w = cvv_text_bbox[2] - cvv_text_bbox[0]
    cvv_text_x = cvv_x + (cvv_box_w - cvv_text_w) // 2

    draw.text((cvv_text_x, cvv_y + 5), cvv, fill='#000000', font=font_cvv)

    # CVV label
    draw.text((cvv_x, cvv_y + cvv_box_h + 10), 'CVV', fill='white', font=font_tiny)

    # Terms and conditions text (small print)
    terms_y = 400
    terms_text = [
        "Card is property of issuing bank. If found, please return to bank.",
        "For customer service call 1-800-XXX-XXXX",
        "Authorized signature required. Not valid unless signed."
    ]

    for i, line in enumerate(terms_text):
        draw.text((60, terms_y + i*20), line, fill=(255, 255, 255, 180), font=font_micro)

    # Bank logo/name (bottom right)
    draw.text((width - 280, height - 80), 'DEMO BANK', fill='white', font=font_bank)

    # Slight blur for realism
    img = img.filter(ImageFilter.GaussianBlur(radius=0.5))

    # Save
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img.save(output_path, 'JPEG', quality=90)
    print(f'✅ Back card saved: {output_path}')

    return output_path


def generate_card_set(
    card_number='4532 1234 5678 9010',
    cardholder_name='JOHN DOE',
    expiry_date='12/25',
    cvv='123',
    card_type='VISA',
    output_dir='static/card_templates'
):
    """Generate both front and back card images."""
    print(f"\n🎨 Generating test card set...")
    print(f"   Card: {card_number}")
    print(f"   Name: {cardholder_name}")
    print(f"   Expiry: {expiry_date}")
    print(f"   CVV: {cvv}")
    print(f"   Type: {card_type}\n")

    front_path = os.path.join(output_dir, 'test_card_front.jpg')
    back_path = os.path.join(output_dir, 'test_card_back.jpg')

    create_realistic_card_front(
        output_path=front_path,
        card_number=card_number,
        cardholder_name=cardholder_name,
        expiry_date=expiry_date,
        card_type=card_type
    )

    create_realistic_card_back(
        output_path=back_path,
        cvv=cvv
    )

    print(f"\n✅ Card set generated successfully!")
    print(f"   Front: {front_path}")
    print(f"   Back: {back_path}")

    return front_path, back_path


if __name__ == '__main__':
    # Generate default test card
    generate_card_set()

    # Also create reference images
    print(f"\n📋 Creating reference images...")
    create_realistic_card_front(
        output_path='static/card_templates/card_front_reference.jpg',
        card_number='4532 1234 5678 9010',
        cardholder_name='JOHN DOE',
        expiry_date='12/25',
        card_type='VISA'
    )
    create_realistic_card_back(
        output_path='static/card_templates/card_back_reference.jpg',
        cvv='123'
    )

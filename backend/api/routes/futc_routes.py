"""
FUTC Flask Routes
=================
REST API endpoints for First-Use Trust Credits system.

Routes:
- POST /api/futc/init - Initialize new/returning user
- POST /api/futc/consume - Consume credits for an action
- GET /api/futc/status/<user_uuid> - Get user status
- POST /api/futc/checkout - Trigger checkout flow
- POST /api/futc/payment - Process payment (simulated)
- GET /api/futc/ledger/verify - Verify blockchain integrity
- GET /api/futc/analytics - Get system analytics (admin)
"""

from flask import Blueprint, request, jsonify
from functools import wraps
import logging
from werkzeug.utils import secure_filename
import os

# Lazy import to avoid circular dependencies
def get_orchestrator():
    from backend.futc.orchestrator import get_orchestrator as _get_orchestrator
    return _get_orchestrator()

# Create blueprint
futc_bp = Blueprint('futc', __name__, url_prefix='/api/futc')

# Setup logging
logger = logging.getLogger(__name__)


# ============================================================================
# MIDDLEWARE & DECORATORS
# ============================================================================

def validate_json(required_fields):
    """Decorator to validate required JSON fields in request."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({
                    'success': False,
                    'error': 'Content-Type must be application/json'
                }), 400

            data = request.get_json()
            missing_fields = [field for field in required_fields if field not in data]

            if missing_fields:
                return jsonify({
                    'success': False,
                    'error': 'Missing required fields',
                    'missing': missing_fields
                }), 400

            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ============================================================================
# ROUTES
# ============================================================================

@futc_bp.route('/init', methods=['POST'])
@validate_json(['fingerprint'])
def initialize_user():
    """Initialize a new or returning user."""
    try:
        data = request.get_json()
        fingerprint_data = data['fingerprint']

        orchestrator = get_orchestrator()
        result = orchestrator.initialize_user(fingerprint_data)

        if result['success']:
            logger.info(f"User initialized: {result['user_uuid']} (new={result['is_new_user']})")
            return jsonify(result), 200
        else:
            logger.error(f"User initialization failed: {result.get('error')}")
            return jsonify(result), 500

    except Exception as e:
        logger.exception("Error in /init")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/consume', methods=['POST'])
@validate_json(['user_uuid', 'action_type'])
def consume_credits():
    """Consume credits for a premium action."""
    try:
        data = request.get_json()
        user_uuid = data['user_uuid']
        action_type = data['action_type']
        metadata = data.get('metadata', {})

        orchestrator = get_orchestrator()
        result = orchestrator.check_and_consume_credits(
            user_uuid=user_uuid,
            action_type=action_type,
            metadata=metadata
        )

        if result['approved']:
            logger.info(f"Credits consumed: {user_uuid} | {action_type} | -{result['consumed']} credits")
            return jsonify(result), 200
        else:
            logger.warning(f"Credit consumption denied: {user_uuid} | {result['reason']}")
            return jsonify(result), 402  # Payment Required

    except Exception as e:
        logger.exception("Error in /consume")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/status/<user_uuid>', methods=['GET'])
def get_user_status(user_uuid):
    """Get complete user status."""
    try:
        orchestrator = get_orchestrator()
        result = orchestrator.get_user_status(user_uuid)

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 404

    except Exception as e:
        logger.exception(f"Error getting status for {user_uuid}")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/checkout', methods=['POST'])
@validate_json(['user_uuid'])
def trigger_checkout():
    """Trigger adaptive checkout flow."""
    try:
        data = request.get_json()
        user_uuid = data['user_uuid']

        orchestrator = get_orchestrator()
        result = orchestrator.trigger_checkout(user_uuid)

        if result['success']:
            logger.info(f"Checkout triggered: {user_uuid} | friction={result['checkout']['friction_level']}")
            return jsonify(result), 200
        else:
            return jsonify(result), 404

    except Exception as e:
        logger.exception("Error in /checkout")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/payment', methods=['POST'])
@validate_json(['user_uuid', 'credits_purchased'])
def process_payment():
    """Process payment and grant credits (SIMULATED)."""
    try:
        data = request.get_json()
        user_uuid = data['user_uuid']
        credits_purchased = data['credits_purchased']

        orchestrator = get_orchestrator()
        result = orchestrator.process_payment(user_uuid, credits_purchased)

        if result['success']:
            logger.info(f"Payment processed: {user_uuid} | +{credits_purchased} credits")
            return jsonify(result), 200
        else:
            logger.error(f"Payment failed: {user_uuid} | {result.get('reason')}")
            return jsonify(result), 402

    except Exception as e:
        logger.exception("Error in /payment")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/ledger/verify', methods=['GET'])
def verify_ledger():
    """Verify blockchain ledger integrity."""
    try:
        orchestrator = get_orchestrator()
        result = orchestrator.verify_ledger_integrity()

        logger.info(f"Ledger verification: valid={result['ledger_verification']['valid']}")
        return jsonify(result), 200

    except Exception as e:
        logger.exception("Error in /ledger/verify")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/analytics', methods=['GET'])
def get_analytics():
    """Get system-wide analytics (admin endpoint)."""
    try:
        orchestrator = get_orchestrator()
        result = orchestrator.get_analytics()

        return jsonify(result), 200

    except Exception as e:
        logger.exception("Error in /analytics")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


# ============================================================================
# ADVANCED PAYMENT VERIFICATION ROUTES
# ============================================================================

from agents.card_rag_agent import get_card_agent
from agents.face_verification_agent import get_face_agent

@futc_bp.route('/payment/verify-card', methods=['POST'])
def verify_card_image():
    """
    Verify card from uploaded image using RAG agent.
    
    Request:
    - multipart/form-data with 'card_image' file
    - user_uuid in form data
    
    Response:
    {
        "success": true,
        "approved": true,
        "risk_score": 15,
        "risk_level": "LOW",
        "flags": []
    }
    """
    try:
        # Check if image was uploaded
        if 'card_image' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No image uploaded'
            }), 400
        
        file = request.files['card_image']
        user_uuid = request.form.get('user_uuid')
        
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Empty filename'
            }), 400
        
        # Read image data
        image_data = file.read()
        
        # Process with RAG agent
        card_agent = get_card_agent()
        result = card_agent.process_card_image(image_data)
        
        # Log event
        logger.info(f"Card verification: {user_uuid} | Approved: {result['approved']}")
        
        # Don't return sensitive card details to frontend (privacy)
        safe_result = {
            'success': result['success'],
            'approved': result['approved'],
            'message': result['message'],
            'risk_score': result['fraud_check']['risk_score'] if result['fraud_check'] else None,
            'risk_level': result['fraud_check']['risk_level'] if result['fraud_check'] else None,
            'flags': result['fraud_check']['flags'] if result['fraud_check'] else []
        }
        
        return jsonify(safe_result), 200 if result['approved'] else 402
        
    except Exception as e:
        logger.exception("Error in /payment/verify-card")
        return jsonify({
            'success': False,
            'error': 'Processing failed',
            'message': str(e)
        }), 500


def validate_luhn(card_number: str) -> bool:
    """Validate card number using Luhn algorithm."""
    if not card_number or not card_number.isdigit():
        return False

    digits = [int(d) for d in card_number]
    checksum = 0

    for i in range(len(digits) - 2, -1, -2):
        digits[i] *= 2
        if digits[i] > 9:
            digits[i] -= 9

    checksum = sum(digits)
    return checksum % 10 == 0


@futc_bp.route('/payment/verification-status/<user_uuid>', methods=['GET'])
def get_verification_status(user_uuid):
    """
    Check if user has already completed payment verification.
    
    Response:
    {
        "is_verified": true/false,
        "face_verified": true/false,
        "card_verified": true/false,
        "verification_date": "2026-01-25T10:30:00",
        "needs_verification": false
    }
    """
    try:
        from backend.futc.models import AnonymousUser
        
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        
        if not user:
            return jsonify({
                'success': False,
                'error': 'User not found'
            }), 404
        
        return jsonify({
            'success': True,
            'is_verified': user.is_payment_verified,
            'face_verified': user.face_verified,
            'card_verified': user.card_verified,
            'verification_date': user.verification_date.isoformat() if user.verification_date else None,
            'needs_verification': not user.is_payment_verified
        }), 200
        
    except Exception as e:
        logger.exception("Error checking verification status")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@futc_bp.route('/payment/verify-card-scan', methods=['POST'])
def verify_card_scan():
    """
    Verify card from both front and back scanned images with field extraction.

    Extracts and validates:
    - Front: 16-digit number, expiry date, cardholder name
    - Back: 3-digit CVV

    Response includes all extracted fields with confidence scores.
    """
    try:        # Check for demo mode
        demo_mode = request.form.get('demo_mode', 'false').lower() == 'true'
        user_uuid = request.form.get('user_uuid')
        
        if demo_mode:
            logger.info("🎭 DEMO MODE: Approving card without verification")
            
            # Mark user as card verified in demo mode
            if user_uuid:
                from backend.futc.models import AnonymousUser
                from backend.database import db
                from datetime import datetime
                
                user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
                if user:
                    user.card_verified = True
                    user.verified_card_last4 = '9999'  # Demo card
                    
                    # If face already verified, mark as fully verified
                    if user.face_verified:
                        user.is_payment_verified = True
                        if not user.verification_date:
                            user.verification_date = datetime.utcnow()
                        logger.info(f"✅ User {user_uuid} fully verified (face + card) - DEMO MODE")
                    
                    db.session.commit()
            
            return jsonify({
                'success': True,
                'approved': True,
                'demo_mode': True,
                'combined_analysis': {
                    'approved': True,
                    'risk_score': 15,
                    'risk_level': 'LOW',
                    'message': '✅ Card verified successfully (DEMO MODE)',
                    'cross_validation': {
                        'card_number_match': True,
                        'name_consistency': True,
                        'both_sides_valid': True
                    }
                },
                'message': '✅ Card verified successfully (DEMO MODE)'
            }), 200
                # Check if both images were uploaded
        if 'card_front' not in request.files or 'card_back' not in request.files:
            return jsonify({
                'success': False,
                'error': 'Both front and back images required'
            }), 400

        front_file = request.files['card_front']
        back_file = request.files['card_back']
        user_uuid = request.form.get('user_uuid')

        if front_file.filename == '' or back_file.filename == '':
            return jsonify({
                'success': False,
                'error': 'Empty filename'
            }), 400

        # Read image data
        front_data = front_file.read()
        back_data = back_file.read()

        logger.info(f"Processing card scan for user: {user_uuid}")
        logger.info(f"  Front: {len(front_data)} bytes")
        logger.info(f"  Back: {len(back_data)} bytes")

        # Import field extractor
        from agents.card_field_extractor import get_card_field_extractor
        extractor = get_card_field_extractor()

        # Process both sides
        front_result = extractor.process_front_side(front_data)
        back_result = extractor.process_back_side(back_data)

        logger.info(f"Front extraction: {front_result['success']}, fields: {list(front_result['fields'].keys())}")
        logger.info(f"Back extraction: {back_result['success']}, fields: {list(back_result['fields'].keys())}")

        # Validate all required fields were extracted
        required_front = ['card_number', 'expiry_date', 'cardholder_name']
        required_back = ['cvv']

        missing_fields = []
        missing_fields.extend(front_result.get('missing_fields', []))
        missing_fields.extend(back_result.get('missing_fields', []))

        # Determine approval
        all_fields_found = (
            front_result['success'] and
            back_result['success'] and
            len(missing_fields) == 0
        )

        # Fraud checks
        fraud_flags = []
        risk_score = 0

        # Check 1: Card number validity (Luhn algorithm)
        if 'card_number' in front_result['fields']:
            card_num = front_result['fields']['card_number']['number']
            if not validate_luhn(card_num):
                fraud_flags.append('Invalid card number (Luhn check failed)')
                risk_score += 50

        # Check 2: Expiry validation
        if 'expiry_date' in front_result['fields']:
            expiry = front_result['fields']['expiry_date']
            if expiry['is_expired']:
                fraud_flags.append('Card expired')
                risk_score += 40
            elif expiry['months_remaining'] < 3:
                fraud_flags.append(f'Card expires soon ({expiry["months_remaining"]} months)')
                risk_score += 20

        # Check 3: Missing fields
        if missing_fields:
            fraud_flags.append(f'Missing fields: {", ".join(missing_fields)}')
            risk_score += 30 * len(missing_fields)

        # Calculate final risk
        risk_score = min(100, risk_score)

        if risk_score < 40:
            risk_level = 'LOW'
        elif risk_score < 70:
            risk_level = 'MEDIUM'
        else:
            risk_level = 'HIGH'

        approved = all_fields_found and risk_score < 70

        # If approved, mark user as card verified
        if approved and user_uuid:
            from backend.futc.models import AnonymousUser
            from backend.database import db
            from datetime import datetime
            
            user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
            if user:
                user.card_verified = True
                
                # Store last 4 digits of card
                if 'card_number' in front_result['fields']:
                    card_number = front_result['fields']['card_number']['number']
                    user.verified_card_last4 = card_number[-4:] if len(card_number) >= 4 else card_number
                
                # If face already verified, mark as fully verified
                if user.face_verified:
                    user.is_payment_verified = True
                    if not user.verification_date:
                        user.verification_date = datetime.utcnow()
                    logger.info(f"✅ User {user_uuid} fully verified (face + card)")
                
                db.session.commit()
                logger.info(f"✅ Card verification saved for {user_uuid}")

        # Build response (mask sensitive data)
        response_data = {
            'success': True,
            'approved': approved,
            'front_result': {
                'success': front_result['success'],
                'fields_found': list(front_result['fields'].keys()),
                'missing_fields': front_result.get('missing_fields', []),
                # Masked data for frontend
                'card_number': front_result['fields'].get('card_number', {}).get('masked', None),
                'card_type': front_result['fields'].get('card_number', {}).get('type', None),
                'expiry_date': front_result['fields'].get('expiry_date', {}).get('formatted', None),
                'cardholder_name': front_result['fields'].get('cardholder_name', {}).get('name', None),
            },
            'back_result': {
                'success': back_result['success'],
                'fields_found': list(back_result['fields'].keys()),
                'missing_fields': back_result.get('missing_fields', []),
                'cvv': back_result['fields'].get('cvv', {}).get('masked', None),
            },
            'combined_analysis': {
                'all_fields_extracted': all_fields_found,
                'risk_score': risk_score,
                'risk_level': risk_level,
                'fraud_flags': fraud_flags,
                'missing_fields': missing_fields
            },
            'message': 'Card verified successfully' if approved else 'Verification failed - check missing fields or fraud flags'
        }

        logger.info(f"Verification result: {approved}, risk: {risk_level}")

        return jsonify(response_data), 200 if approved else 402

    except Exception as e:
        logger.exception("Error in /payment/verify-card-scan")
        return jsonify({
            'success': False,
            'error': 'Processing failed',
            'message': str(e)
        }), 500


@futc_bp.route('/payment/verify-face', methods=['POST'])
def verify_face():
    """
    Verify user is human through face recognition.
    
    Request:
    {
        "user_uuid": "...",
        "image": "data:image/jpeg;base64,...",
        "previous_image": "data:image/jpeg;base64,..." (optional for blink detection)
    }
    
    Response:
    {
        "success": true,
        "human_verified": true,
        "confidence_score": 85,
        "checks": {...},
        "message": "..."
    }
    """
    try:
        data = request.get_json()
        
        user_uuid = data.get('user_uuid')
        image_data = data.get('image')
        previous_image = data.get('previous_image')
        
        if not image_data:
            return jsonify({
                'success': False,
                'error': 'No image provided'
            }), 400
        
        # Verify with face agent
        face_agent = get_face_agent()
        result = face_agent.verify_human(image_data, previous_image)
        
        logger.info(f"Face verification: {user_uuid} | Score: {result['confidence_score']}%")
        
        # If verification successful, mark user as face verified
        if result['human_verified'] and user_uuid:
            from backend.futc.models import AnonymousUser
            from backend.database import db
            
            user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
            if user:
                user.face_verified = True
                
                # Store face hash for future reference
                import hashlib
                face_hash = hashlib.sha256(image_data.encode()).hexdigest()
                user.verified_face_hash = face_hash
                
                # If both face and card verified, mark as fully verified
                if user.card_verified:
                    user.is_payment_verified = True
                    if not user.verification_date:
                        from datetime import datetime
                        user.verification_date = datetime.utcnow()
                    logger.info(f"✅ User {user_uuid} fully verified (face + card)")
                
                db.session.commit()
                logger.info(f"✅ Face verification saved for {user_uuid}")
        
        return jsonify(result), 200 if result['human_verified'] else 403
        
    except Exception as e:
        logger.exception("Error in /payment/verify-face")
        return jsonify({
            'success': False,
            'error': 'Processing failed',
            'message': str(e)
        }), 500


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@futc_bp.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404


@futc_bp.errorhandler(405)
def method_not_allowed(error):
    """Handle method not allowed."""
    return jsonify({
        'success': False,
        'error': 'Method not allowed'
    }), 405


@futc_bp.errorhandler(500)
def internal_error(error):
    """Handle internal server errors."""
    logger.exception("Internal server error")
    return jsonify({
        'success': False,
        'error': 'Internal server error'
    }), 500


# ============================================================================
# BLUEPRINT REGISTRATION HELPER
# ============================================================================

def register_futc_routes(app):
    """Register FUTC routes with Flask app."""
    app.register_blueprint(futc_bp)
    logger.info("✅ FUTC routes registered at /api/futc/*")

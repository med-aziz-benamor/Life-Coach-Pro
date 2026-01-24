# ⚠️  THIS FILE IS FOR REFERENCE ONLY - DO NOT IMPORT ⚠️
# Active version: backend/futc/futc_routes.py
# This file uses incorrect imports.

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
from futc_orchestrator import get_orchestrator
import logging

# Create blueprint
futc_bp = Blueprint('futc', __name__, url_prefix='/api/futc')

# Setup logging
logger = logging.getLogger(__name__)


# ============================================================================
# MIDDLEWARE & DECORATORS
# ============================================================================

def validate_json(required_fields):
    """
    Decorator to validate required JSON fields in request.
    
    Usage:
        @validate_json(['user_uuid', 'action_type'])
        def my_route():
            ...
    """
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
    """
    Initialize a new or returning user.
    
    Request:
    ```json
    {
        "fingerprint": {
            "user_agent": "...",
            "language": "en-US",
            "screen_resolution": "1920x1080",
            "timezone": "America/New_York",
            "platform": "MacIntel"
        }
    }
    ```
    
    Response:
    ```json
    {
        "success": true,
        "user_uuid": "...",
        "credit_balance": 50,
        "trust_score": 50.0,
        "trust_level": "MEDIUM",
        "is_new_user": true
    }
    ```
    """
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
    """
    Consume credits for a premium action.
    
    Request:
    ```json
    {
        "user_uuid": "...",
        "action_type": "ChatbotQuerySimple",
        "metadata": {
            "query_length": 50,
            "complexity": "simple"
        }
    }
    ```
    
    Response (approved):
    ```json
    {
        "approved": true,
        "balance": 47,
        "consumed": 3,
        "trust_level": "MEDIUM"
    }
    ```
    
    Response (rejected):
    ```json
    {
        "approved": false,
        "reason": "Insufficient credits",
        "balance": 0,
        "required": 3,
        "trust_level": "HIGH"
    }
    ```
    """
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
    """
    Get complete user status.
    
    Response:
    ```json
    {
        "success": true,
        "user": {
            "user_uuid": "...",
            "credit_balance": 45,
            "trust_score": 65.5,
            "trust_level": "MEDIUM",
            ...
        },
        "recent_transactions": [...],
        "trust_history": [...]
    }
    ```
    """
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
    """
    Trigger adaptive checkout flow.
    
    Request:
    ```json
    {
        "user_uuid": "..."
    }
    ```
    
    Response:
    ```json
    {
        "success": true,
        "checkout": {
            "friction_level": "low",
            "steps": ["payment"],
            "verification_required": false,
            "credit_packages": [...],
            ...
        }
    }
    ```
    """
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
        logger.exception(f"Error in /checkout")
        return jsonify({
            'success': False,
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@futc_bp.route('/payment', methods=['POST'])
@validate_json(['user_uuid', 'credits_purchased'])
def process_payment():
    """
    Process payment and grant credits (SIMULATED).
    
    Request:
    ```json
    {
        "user_uuid": "...",
        "credits_purchased": 100,
        "payment_method": "credit_card",
        "payment_token": "tok_visa_simulated"
    }
    ```
    
    Response:
    ```json
    {
        "success": true,
        "message": "Payment processed successfully",
        "credits_granted": 100,
        "new_balance": 145,
        "new_trust_score": 75.5
    }
    ```
    """
    try:
        data = request.get_json()
        user_uuid = data['user_uuid']
        credits_purchased = data['credits_purchased']
        
        # Note: payment_method and payment_token are ignored in simulation
        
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
    """
    Verify blockchain ledger integrity.
    
    Response:
    ```json
    {
        "success": true,
        "ledger_verification": {
            "valid": true,
            "total_blocks": 42,
            "invalid_blocks": [],
            "broken_links": []
        }
    }
    ```
    """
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
    """
    Get system-wide analytics (admin endpoint).
    
    TODO: Add authentication for production
    
    Response:
    ```json
    {
        "success": true,
        "analytics": {
            "total_users": 1523,
            "total_transactions": 8456,
            "total_ledger_blocks": 234,
            "trust_distribution": {
                "high": 523,
                "medium": 834,
                "low": 166
            },
            "abuse_metrics": {
                "flagged_users": 45,
                "blocked_users": 12
            }
        }
    }
    ```
    """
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
    """
    Register FUTC routes with Flask app.
    
    Usage in app.py:
    ```python
    from routes.futc_routes import register_futc_routes
    
    app = Flask(__name__)
    register_futc_routes(app)
    ```
    """
    app.register_blueprint(futc_bp)
    logger.info("✅ FUTC routes registered at /api/futc/*")


# ============================================================================
# TESTING
# ============================================================================

if __name__ == '__main__':
    print("🌐 FUTC Routes Test")
    print("=" * 60)
    print("
Available endpoints:")
    print("  POST   /api/futc/init")
    print("  POST   /api/futc/consume")
    print("  GET    /api/futc/status/<user_uuid>")
    print("  POST   /api/futc/checkout")
    print("  POST   /api/futc/payment")
    print("  GET    /api/futc/ledger/verify")
    print("  GET    /api/futc/analytics")
    print("
To test, run the Flask app and use curl or Postman")

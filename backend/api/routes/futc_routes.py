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

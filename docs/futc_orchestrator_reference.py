# ⚠️  THIS FILE IS FOR REFERENCE ONLY - DO NOT IMPORT ⚠️
# Active version: backend/futc/futc_orchestrator.py
# This file uses incorrect imports.

"""
FUTC Orchestrator
=================
Coordinates all FUTC agents and provides unified API for the application.

This is the main entry point for all FUTC operations:
- Initialize new users
- Process feature requests with credit gating
- Coordinate agent decisions
- Return unified responses
"""

from typing import Dict, Any, Optional, Tuple
from base_agent import AgentEvent, EventTypes, event_bus
from futc_agents import IdentityAgent, CreditAgent, TrustAgent, RiskAgent
from futc_models import db, AnonymousUser, CreditTransaction, LedgerBlock


class FUTCOrchestrator:
    """
    Central coordinator for all FUTC agents.
    
    This class provides a clean API for the Flask app to interact with
    the FUTC system without needing to know about individual agents.
    """
    
    def __init__(self):
        """Initialize orchestrator and create all agents."""
        self.identity_agent = IdentityAgent()
        self.credit_agent = CreditAgent()
        self.trust_agent = TrustAgent()
        self.risk_agent = RiskAgent()
        
        self.agents = {
            'identity': self.identity_agent,
            'credit': self.credit_agent,
            'trust': self.trust_agent,
            'risk': self.risk_agent
        }
        
        print("🎮 FUTC Orchestrator initialized with 4 agents")
    
    # ========================================================================
    # PUBLIC API METHODS
    # ========================================================================
    
    def initialize_user(self, fingerprint_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Initialize a new or returning user.
        
        Args:
            fingerprint_data: Browser fingerprint information
            
        Returns:
            Dictionary with user_uuid, credits, and identity info
        """
        # Publish new visitor event
        event = AgentEvent.create(
            event_type=EventTypes.NEW_VISITOR,
            source_agent="Orchestrator",
            data={'fingerprint': fingerprint_data}
        )
        event_bus.publish(event)
        
        # Wait for identity agent response
        # In production, this would be async with proper event handling
        # For MVP, we query the database directly after agent processing
        
        import time
        time.sleep(0.1)  # Give agents time to process
        
        # Get the created/found user
        from base_agent import calculate_fingerprint_hash
        fingerprint_hash = calculate_fingerprint_hash(fingerprint_data)
        user = AnonymousUser.query.filter_by(fingerprint_hash=fingerprint_hash).first()
        
        if not user:
            return {
                'success': False,
                'error': 'Failed to create user identity'
            }
        
        return {
            'success': True,
            'user_uuid': user.user_uuid,
            'credit_balance': user.credit_balance,
            'trust_score': round(user.trust_score, 2),
            'trust_level': user.trust_level,
            'identity_confidence': round(user.identity_confidence, 2),
            'is_new_user': user.session_count == 1,
            'session_count': user.session_count
        }
    
    def check_and_consume_credits(self, 
                                 user_uuid: str, 
                                 action_type: str, 
                                 metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Check if user has sufficient credits and consume them.
        
        This is the main method called before executing premium features.
        
        Args:
            user_uuid: User's unique identifier
            action_type: Type of action (e.g., 'ChatbotQuerySimple')
            metadata: Optional action-specific data
            
        Returns:
            Dictionary with:
            - approved: bool
            - balance: current credit balance
            - consumed: credits consumed (if approved)
            - trust_level: user's current trust level
            - reason: explanation of decision
        """
        if metadata is None:
            metadata = {}
        
        # Get user
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        
        if not user:
            return {
                'approved': False,
                'reason': 'User not found',
                'balance': 0,
                'trust_level': 'LOW'
            }
        
        # Check if user is blocked
        if user.is_blocked:
            return {
                'approved': False,
                'reason': 'User blocked due to abuse',
                'balance': user.credit_balance,
                'trust_level': user.trust_level,
                'is_blocked': True
            }
        
        # Publish feature request event
        event = AgentEvent.create(
            event_type=EventTypes.FEATURE_REQUEST,
            source_agent="Orchestrator",
            data={
                'user_uuid': user_uuid,
                'action_type': action_type,
                'metadata': metadata
            }
        )
        event_bus.publish(event)
        
        # Give agents time to process
        import time
        time.sleep(0.1)
        
        # Refresh user from database to get updated values
        db.session.refresh(user)
        
        # Determine if request was approved based on credit consumption
        recent_transaction = CreditTransaction.query.filter_by(
            user_uuid=user_uuid
        ).order_by(CreditTransaction.timestamp.desc()).first()
        
        # Check if transaction was just created (within last second)
        from datetime import datetime, timedelta
        if recent_transaction:
            time_diff = datetime.utcnow() - recent_transaction.timestamp
            if time_diff.total_seconds() < 2:  # Recent transaction
                return {
                    'approved': True,
                    'reason': 'Credits consumed successfully',
                    'balance': user.credit_balance,
                    'consumed': recent_transaction.credits_consumed,
                    'trust_level': user.trust_level,
                    'trust_score': round(user.trust_score, 2),
                    'transaction_id': recent_transaction.id
                }
        
        # No recent transaction means insufficient credits
        cost = self.credit_agent.CREDIT_COSTS.get(action_type, 1)
        return {
            'approved': False,
            'reason': 'Insufficient credits',
            'balance': user.credit_balance,
            'required': cost,
            'trust_level': user.trust_level,
            'trust_score': round(user.trust_score, 2)
        }
    
    def get_user_status(self, user_uuid: str) -> Dict[str, Any]:
        """
        Get complete user status including credits, trust, and history.
        
        Args:
            user_uuid: User's unique identifier
            
        Returns:
            Complete user status dictionary
        """
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        
        if not user:
            return {
                'success': False,
                'error': 'User not found'
            }
        
        # Get recent transactions
        recent_transactions = CreditTransaction.query.filter_by(
            user_uuid=user_uuid
        ).order_by(CreditTransaction.timestamp.desc()).limit(10).all()
        
        # Get trust history
        trust_history = user.trust_history.order_by(
            TrustScore.timestamp.desc()
        ).limit(5).all()
        
        return {
            'success': True,
            'user': user.to_dict(),
            'recent_transactions': [t.to_dict() for t in recent_transactions],
            'trust_history': [th.to_dict() for th in trust_history],
            'total_transactions': user.transactions.count()
        }
    
    def trigger_checkout(self, user_uuid: str) -> Dict[str, Any]:
        """
        Trigger adaptive checkout flow based on user's trust level.
        
        Args:
            user_uuid: User's unique identifier
            
        Returns:
            Checkout configuration based on trust level
        """
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        
        if not user:
            return {
                'success': False,
                'error': 'User not found'
            }
        
        # Determine checkout friction level
        if user.trust_level == 'HIGH':
            checkout_config = {
                'friction_level': 'low',
                'steps': ['payment'],
                'verification_required': False,
                'captcha_required': False,
                'message': "You've explored our platform! Continue with more credits.",
                'payment_options': ['credit_card', 'saved_payment']
            }
        elif user.trust_level == 'MEDIUM':
            checkout_config = {
                'friction_level': 'medium',
                'steps': ['email_verification', 'payment'],
                'verification_required': True,
                'verification_type': 'email',
                'captcha_required': False,
                'message': 'Verify your email to continue.',
                'payment_options': ['credit_card']
            }
        else:  # LOW
            checkout_config = {
                'friction_level': 'high',
                'steps': ['phone_verification', 'captcha', 'payment', 'review'],
                'verification_required': True,
                'verification_type': 'phone',
                'captcha_required': True,
                'message': 'Additional verification required due to unusual activity.',
                'payment_options': ['credit_card'],
                'manual_review': True
            }
        
        # Add pricing options
        checkout_config['credit_packages'] = [
            {'credits': 50, 'price_usd': 5, 'recommended': user.trust_level == 'LOW'},
            {'credits': 120, 'price_usd': 10, 'recommended': user.trust_level == 'MEDIUM'},
            {'credits': 300, 'price_usd': 20, 'recommended': user.trust_level == 'HIGH'}
        ]
        
        checkout_config['user_info'] = {
            'user_uuid': user_uuid,
            'trust_level': user.trust_level,
            'trust_score': round(user.trust_score, 2),
            'current_balance': user.credit_balance
        }
        
        # Emit checkout triggered event
        event_bus.publish(AgentEvent.create(
            event_type=EventTypes.CHECKOUT_TRIGGERED,
            source_agent="Orchestrator",
            data={
                'user_uuid': user_uuid,
                'trust_level': user.trust_level,
                'friction_level': checkout_config['friction_level']
            }
        ))
        
        return {
            'success': True,
            'checkout': checkout_config
        }
    
    def process_payment(self, user_uuid: str, credits_purchased: int) -> Dict[str, Any]:
        """
        Process payment and grant credits (SIMULATED for MVP).
        
        Args:
            user_uuid: User's unique identifier
            credits_purchased: Number of credits to grant
            
        Returns:
            Payment processing result
        """
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        
        if not user:
            return {
                'success': False,
                'error': 'User not found'
            }
        
        # SIMULATED PAYMENT PROCESSING
        # In production, integrate with Stripe, PayPal, etc.
        
        import random
        payment_success = random.random() > 0.1  # 90% success rate for demo
        
        if payment_success:
            # Grant credits
            user.credit_balance += credits_purchased
            user.total_credits_granted += credits_purchased
            
            # Boost trust score (payment confirms legitimacy)
            user.trust_score = min(100, user.trust_score + 10)
            
            if user.trust_score >= 70:
                user.trust_level = 'HIGH'
            
            db.session.commit()
            
            # Log to ledger
            LedgerBlock.create_block([{
                'event_type': 'PaymentCompleted',
                'user_uuid': user_uuid,
                'credits_purchased': credits_purchased,
                'timestamp': datetime.utcnow().isoformat()
            }])
            
            return {
                'success': True,
                'message': 'Payment processed successfully',
                'credits_granted': credits_purchased,
                'new_balance': user.credit_balance,
                'new_trust_score': round(user.trust_score, 2),
                'new_trust_level': user.trust_level
            }
        else:
            return {
                'success': False,
                'error': 'Payment processing failed',
                'reason': 'Card declined (simulated for demo)'
            }
    
    def verify_ledger_integrity(self) -> Dict[str, Any]:
        """
        Verify blockchain ledger integrity.
        
        Returns:
            Verification results
        """
        results = LedgerBlock.verify_chain()
        return {
            'success': True,
            'ledger_verification': results
        }
    
    def get_analytics(self) -> Dict[str, Any]:
        """
        Get system-wide analytics.
        
        Returns:
            Analytics data for admin dashboard
        """
        total_users = AnonymousUser.query.count()
        total_transactions = CreditTransaction.query.count()
        total_blocks = LedgerBlock.query.count()
        
        # Trust level distribution
        high_trust = AnonymousUser.query.filter_by(trust_level='HIGH').count()
        medium_trust = AnonymousUser.query.filter_by(trust_level='MEDIUM').count()
        low_trust = AnonymousUser.query.filter_by(trust_level='LOW').count()
        
        # Abuse metrics
        flagged_users = AnonymousUser.query.filter(AnonymousUser.abuse_flags > 0).count()
        blocked_users = AnonymousUser.query.filter_by(is_blocked=True).count()
        
        return {
            'success': True,
            'analytics': {
                'total_users': total_users,
                'total_transactions': total_transactions,
                'total_ledger_blocks': total_blocks,
                'trust_distribution': {
                    'high': high_trust,
                    'medium': medium_trust,
                    'low': low_trust
                },
                'abuse_metrics': {
                    'flagged_users': flagged_users,
                    'blocked_users': blocked_users
                }
            }
        }


# ============================================================================
# SINGLETON INSTANCE
# ============================================================================

_orchestrator_instance = None

def get_orchestrator() -> FUTCOrchestrator:
    """
    Get singleton orchestrator instance.
    
    Returns:
        FUTCOrchestrator: The global orchestrator instance
    """
    global _orchestrator_instance
    if _orchestrator_instance is None:
        _orchestrator_instance = FUTCOrchestrator()
    return _orchestrator_instance


# ============================================================================
# CONVENIENCE FUNCTIONS FOR FLASK ROUTES
# ============================================================================

def init_user(fingerprint_data: Dict[str, Any]) -> Dict[str, Any]:
    """Convenience wrapper for initialize_user."""
    return get_orchestrator().initialize_user(fingerprint_data)


def consume_credits(user_uuid: str, action_type: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
    """Convenience wrapper for check_and_consume_credits."""
    return get_orchestrator().check_and_consume_credits(user_uuid, action_type, metadata)


def get_status(user_uuid: str) -> Dict[str, Any]:
    """Convenience wrapper for get_user_status."""
    return get_orchestrator().get_user_status(user_uuid)


def checkout(user_uuid: str) -> Dict[str, Any]:
    """Convenience wrapper for trigger_checkout."""
    return get_orchestrator().trigger_checkout(user_uuid)


def process_payment(user_uuid: str, credits: int) -> Dict[str, Any]:
    """Convenience wrapper for process_payment."""
    return get_orchestrator().process_payment(user_uuid, credits)


# ============================================================================
# TESTING
# ============================================================================

if __name__ == '__main__':
    from datetime import datetime
    
    print("🎮 FUTC Orchestrator Test")
    print("=" * 60)
    
    orchestrator = get_orchestrator()
    
    print("
1. Testing user initialization...")
    result = orchestrator.initialize_user({
        'user_agent': 'Mozilla/5.0...',
        'language': 'en-US',
        'screen_resolution': '1920x1080'
    })
    print(f"   Result: {result}")
    
    if result['success']:
        user_uuid = result['user_uuid']
        
        print(f"
2. Testing credit consumption...")
        consume_result = orchestrator.check_and_consume_credits(
            user_uuid=user_uuid,
            action_type='ChatbotQuerySimple'
        )
        print(f"   Result: {consume_result}")
        
        print(f"
3. Getting user status...")
        status = orchestrator.get_user_status(user_uuid)
        print(f"   Credits: {status['user']['credit_balance']}")
        print(f"   Trust: {status['user']['trust_score']} ({status['user']['trust_level']})")
        
        print(f"
4. Testing checkout trigger...")
        checkout_config = orchestrator.trigger_checkout(user_uuid)
        print(f"   Friction level: {checkout_config['checkout']['friction_level']}")
        print(f"   Steps required: {checkout_config['checkout']['steps']}")
    
    print(f"
5. Getting system analytics...")
    analytics = orchestrator.get_analytics()
    print(f"   Total users: {analytics['analytics']['total_users']}")
    print(f"   Trust distribution: {analytics['analytics']['trust_distribution']}")
    
    print("
✅ Orchestrator test complete!")

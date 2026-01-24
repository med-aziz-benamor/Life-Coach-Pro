"""
FUTC Agent Implementations
===========================
The four core agents for First-Use Trust Credits system:
1. Identity Agent - Anonymous user fingerprinting
2. Credit Agent - Credit allocation and consumption
3. Trust Agent - Behavioral trust scoring
4. Risk Agent - Abuse detection and prevention

Each agent operates autonomously and communicates via events.
"""

import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from backend.futc.base_agent import (
    BaseAgent, AgentEvent, EventTypes, AgentDecisionResult, calculate_fingerprint_hash
)
from backend.futc.models import db, AnonymousUser, CreditTransaction, TrustScore, LedgerBlock


# ============================================================================
# IDENTITY AGENT
# ============================================================================

class IdentityAgent(BaseAgent):
    """
    Manages anonymous user identities via browser fingerprinting.

    Responsibilities:
    - Create new anonymous users
    - Recognize returning users
    - Assign identity confidence scores
    - Detect multiple identity abuse
    """

    def __init__(self):
        super().__init__("IdentityAgent")
        self.fingerprint_cache = {}  # In-memory cache for session

    def setup_subscriptions(self):
        """Subscribe to new visitor events."""
        self.event_bus.subscribe(EventTypes.NEW_VISITOR, self.process_event)

    def process_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Process new visitor and create/retrieve identity."""
        fingerprint_data = event.data.get('fingerprint', {})
        fingerprint_hash = calculate_fingerprint_hash(fingerprint_data)

        # Check cache first
        if fingerprint_hash in self.fingerprint_cache:
            cached_uuid = self.fingerprint_cache[fingerprint_hash]
            user = AnonymousUser.query.filter_by(user_uuid=cached_uuid).first()
            if user:
                return self._handle_returning_user(user, event)

        # Query database
        user = AnonymousUser.query.filter_by(fingerprint_hash=fingerprint_hash).first()

        if user:
            # Returning user
            self.fingerprint_cache[fingerprint_hash] = user.user_uuid
            return self._handle_returning_user(user, event)
        else:
            # New user
            return self._create_new_user(fingerprint_hash, event)

    def _create_new_user(self, fingerprint_hash: str, original_event: AgentEvent) -> AgentEvent:
        """Create a new anonymous user."""
        new_uuid = str(uuid.uuid4())

        new_user = AnonymousUser(
            user_uuid=new_uuid,
            fingerprint_hash=fingerprint_hash,
            credit_balance=50,
            total_credits_granted=50,
            identity_confidence=80.0,
            trust_score=50.0,
            trust_level='MEDIUM'
        )

        db.session.add(new_user)
        db.session.commit()

        # Cache the mapping
        self.fingerprint_cache[fingerprint_hash] = new_uuid

        # Log decision
        self.log_decision('NewUserCreated', {
            'user_uuid': new_uuid,
            'initial_credits': 50,
            'identity_confidence': 80.0
        })

        # Emit identity created event
        return self.emit_event(
            EventTypes.IDENTITY_CREATED,
            {
                'user_uuid': new_uuid,
                'initial_credits': 50,
                'identity_confidence': 80.0,
                'is_new_user': True
            },
            correlation_id=original_event.event_id
        )

    def _handle_returning_user(self, user: AnonymousUser, original_event: AgentEvent) -> AgentEvent:
        """Handle a returning user."""
        user.increment_session()

        # Check for abuse flags
        if user.abuse_flags > 0:
            self.log_decision('ReturningUserWithFlags', {
                'user_uuid': user.user_uuid,
                'abuse_flags': user.abuse_flags,
                'reduced_confidence': 30.0
            })

            user.identity_confidence = 30.0
            db.session.commit()

            return self.emit_event(
                EventTypes.RETURNING_USER,
                {
                    'user_uuid': user.user_uuid,
                    'identity_confidence': 30.0,
                    'abuse_flags': user.abuse_flags,
                    'is_new_user': False,
                    'warning': 'Previous abuse detected'
                },
                correlation_id=original_event.event_id
            )
        else:
            # Good returning user
            user.identity_confidence = 90.0
            db.session.commit()

            self.log_decision('ReturningUserTrusted', {
                'user_uuid': user.user_uuid,
                'session_count': user.session_count
            })

            return self.emit_event(
                EventTypes.RETURNING_USER,
                {
                    'user_uuid': user.user_uuid,
                    'identity_confidence': 90.0,
                    'is_new_user': False,
                    'session_count': user.session_count
                },
                correlation_id=original_event.event_id
            )


# ============================================================================
# CREDIT AGENT
# ============================================================================

class CreditAgent(BaseAgent):
    """
    Manages credit allocation, consumption, and replenishment.

    Responsibilities:
    - Consume credits for premium actions
    - Track credit balance
    - Trigger checkout when depleted
    - Grant bonus credits to trusted users
    """

    # Credit costs by action type
    CREDIT_COSTS = {
        'ChatbotQuerySimple': 1,
        'ChatbotQueryComplex': 3,
        'NutritionPlan': 5,
        'WorkoutPlan': 10,
        'ExerciseRecommendation': 3,
        'FoodScan': 2,
        'DiabetesPrediction': 4,
        'HealthCheck': 3
    }

    def __init__(self):
        super().__init__("CreditAgent")

    def setup_subscriptions(self):
        """Subscribe to feature requests."""
        self.event_bus.subscribe(EventTypes.FEATURE_REQUEST, self.process_event)

    def process_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Process feature request and consume credits."""
        user_uuid = event.data.get('user_uuid')
        action_type = event.data.get('action_type')
        metadata = event.data.get('metadata', {})

        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        if not user:
            return self.emit_event(
                EventTypes.IDENTITY_VERIFICATION_FAILED,
                {'user_uuid': user_uuid, 'reason': 'User not found'},
                correlation_id=event.event_id
            )

        # Determine credit cost
        cost = self.CREDIT_COSTS.get(action_type, 1)

        # Check if user has enough credits
        if user.credit_balance >= cost:
            return self._consume_credits(user, action_type, cost, metadata, event)
        else:
            return self._insufficient_credits(user, action_type, cost, event)

    def _consume_credits(self, user: AnonymousUser, action_type: str,
                        cost: int, metadata: Dict, original_event: AgentEvent) -> AgentEvent:
        """Consume credits and record transaction."""
        balance_before = user.credit_balance
        user.credit_balance -= cost
        user.total_credits_consumed += cost
        user.update_activity()

        # Create transaction record
        transaction = CreditTransaction(
            user_uuid=user.user_uuid,
            action_type=action_type,
            credits_consumed=cost,
            balance_before=balance_before,
            balance_after=user.credit_balance,
            action_metadata=metadata
        )

        db.session.add(transaction)
        db.session.commit()

        # Log to ledger
        self._log_to_ledger(user, transaction)

        self.log_decision('CreditsConsumed', {
            'user_uuid': user.user_uuid,
            'action': action_type,
            'cost': cost,
            'new_balance': user.credit_balance
        })

        # Check if low balance warning needed
        if user.credit_balance <= 5 and user.credit_balance > 0:
            self.emit_event(
                EventTypes.LOW_CREDIT_WARNING,
                {
                    'user_uuid': user.user_uuid,
                    'balance': user.credit_balance,
                    'threshold': 5
                }
            )

        # Emit success event
        return self.emit_event(
            EventTypes.CREDIT_CONSUMED,
            {
                'user_uuid': user.user_uuid,
                'action_type': action_type,
                'credits_consumed': cost,
                'new_balance': user.credit_balance,
                'approved': True,
                'metadata': original_event.data.get('metadata', {})  # Pass through behavioral biometrics
            },
            correlation_id=original_event.event_id
        )

    def _insufficient_credits(self, user: AnonymousUser, action_type: str,
                            required: int, original_event: AgentEvent) -> AgentEvent:
        """Handle insufficient credits scenario."""
        self.log_decision('InsufficientCredits', {
            'user_uuid': user.user_uuid,
            'required': required,
            'available': user.credit_balance
        })

        # Trigger checkout
        self.emit_event(
            EventTypes.CHECKOUT_TRIGGERED,
            {
                'user_uuid': user.user_uuid,
                'trust_level': user.trust_level,
                'balance': user.credit_balance
            }
        )

        return self.emit_event(
            EventTypes.INSUFFICIENT_CREDITS,
            {
                'user_uuid': user.user_uuid,
                'required': required,
                'available': user.credit_balance,
                'approved': False,
                'trust_level': user.trust_level
            },
            correlation_id=original_event.event_id
        )

    def _log_to_ledger(self, user: AnonymousUser, transaction: CreditTransaction):
        """Log transaction to blockchain ledger."""
        event_data = {
            'event_type': 'CreditConsumption',
            'user_uuid': user.user_uuid,
            'action_type': transaction.action_type,
            'credits_consumed': transaction.credits_consumed,
            'balance_after': transaction.balance_after,
            'timestamp': transaction.timestamp.isoformat()
        }

        # Create ledger block (batching would be done in production)
        LedgerBlock.create_block([event_data])


# ============================================================================
# TRUST AGENT
# ============================================================================

class TrustAgent(BaseAgent):
    """
    Calculates and updates user trust scores based on behavior.

    Responsibilities:
    - Analyze interaction quality
    - Track usage consistency
    - Measure feature diversity
    - Calculate trust scores
    - Determine trust levels (HIGH/MEDIUM/LOW)
    """

    def __init__(self):
        super().__init__("TrustAgent")

    def setup_subscriptions(self):
        """Subscribe to credit consumption events."""
        self.event_bus.subscribe(EventTypes.CREDIT_CONSUMED, self.process_event)
        self.event_bus.subscribe(EventTypes.BEHAVIOR_ANALYZED, self.process_event)

    def process_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Analyze behavior and update trust score."""
        user_uuid = event.data.get('user_uuid')
        action_type = event.data.get('action_type', '')

        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        if not user:
            return None

        # Calculate trust score adjustments
        score_before = user.trust_score
        adjustments = self._calculate_trust_adjustments(user, action_type)

        new_score = score_before + sum(adjustments.values())
        new_score = max(0, min(100, new_score))  # Clamp to 0-100

        # Determine trust level
        if new_score >= 70:
            new_level = 'HIGH'
        elif new_score >= 40:
            new_level = 'MEDIUM'
        else:
            new_level = 'LOW'

        # Record trust score change
        trust_record = TrustScore(
            user_uuid=user.user_uuid,
            score_before=score_before,
            score_after=new_score,
            score_delta=new_score - score_before,
            change_reason=action_type,
            interaction_quality=adjustments.get('interaction_quality', 0),
            usage_consistency=adjustments.get('usage_consistency', 0),
            feature_diversity=adjustments.get('feature_diversity', 0),
            session_engagement=adjustments.get('session_engagement', 0),
            abuse_penalty=adjustments.get('abuse_penalty', 0),
            new_trust_level=new_level
        )

        user.trust_score = new_score
        old_level = user.trust_level
        user.trust_level = new_level

        db.session.add(trust_record)
        db.session.commit()

        self.log_decision('TrustUpdated', {
            'user_uuid': user.user_uuid,
            'score_change': f"{score_before:.1f} → {new_score:.1f}",
            'level': new_level,
            'adjustments': adjustments
        })

        # Emit trust update event
        result = self.emit_event(
            EventTypes.TRUST_UPDATE,
            {
                'user_uuid': user.user_uuid,
                'score_before': round(score_before, 2),
                'score_after': round(new_score, 2),
                'new_level': new_level,
                'adjustments': adjustments
            },
            correlation_id=event.event_id
        )

        # Emit level change if changed
        if old_level != new_level:
            self.emit_event(
                EventTypes.TRUST_LEVEL_CHANGED,
                {
                    'user_uuid': user.user_uuid,
                    'old_level': old_level,
                    'new_level': new_level,
                    'score': round(new_score, 2)
                }
            )

        return result

    def _calculate_trust_adjustments(self, user: AnonymousUser, action_type: str) -> Dict[str, float]:
        """Calculate trust score adjustments based on various factors."""
        adjustments = {
            'interaction_quality': 0.0,
            'usage_consistency': 0.0,
            'feature_diversity': 0.0,
            'session_engagement': 0.0,
            'abuse_penalty': 0.0
        }

        # Interaction quality: Reward coherent, diverse actions
        if 'Chatbot' in action_type:
            adjustments['interaction_quality'] = +2.0
        elif action_type in ['NutritionPlan', 'WorkoutPlan']:
            adjustments['interaction_quality'] = +3.0

        # Usage consistency: Reward regular use
        if user.session_count > 1:
            days_since_first = (datetime.utcnow() - user.first_visit).days
            if days_since_first > 0:
                sessions_per_day = user.session_count / days_since_first
                if sessions_per_day >= 0.5:  # At least once every 2 days
                    adjustments['usage_consistency'] = +2.0

        # Feature diversity: Check different action types used
        recent_transactions = CreditTransaction.query.filter_by(
            user_uuid=user.user_uuid
        ).order_by(CreditTransaction.timestamp.desc()).limit(10).all()

        unique_actions = set(t.action_type for t in recent_transactions)
        if len(unique_actions) >= 3:
            adjustments['feature_diversity'] = +2.0
        elif len(unique_actions) == 2:
            adjustments['feature_diversity'] = +1.0

        # Session engagement: Reward active sessions
        recent_activity = (datetime.utcnow() - user.last_activity).total_seconds() / 60
        if recent_activity < 5:  # Active in last 5 minutes
            adjustments['session_engagement'] = +1.0

        return adjustments


# ============================================================================
# RISK AGENT
# ============================================================================

class RiskAgent(BaseAgent):
    """
    Detects abuse patterns and prevents system exploitation.

    Responsibilities:
    - Monitor request frequency
    - Detect rapid credit consumption
    - Identify bot-like behavior (enhanced with behavioral biometrics)
    - Flag suspicious patterns
    - Block abusive users
    
    Enhanced Features (from Eya's Trust Score Engine):
    - Typing speed analysis (bot detection)
    - Backspace rate monitoring (human vs bot)
    - Form field timing analysis
    - Paste event tracking
    - Time-of-day risk assessment
    """

    def __init__(self):
        super().__init__("RiskAgent")
        self.rate_limits = {}  # user_uuid -> list of timestamps
        
        # Behavioral biometrics thresholds (from Eya's research)
        self.TYPING_SPEED_BOT_THRESHOLD = 50  # ms - too fast indicates bot
        self.TYPING_SPEED_NORMAL_MIN = 80     # ms
        self.TYPING_SPEED_NORMAL_MAX = 350    # ms
        self.BACKSPACE_RATE_NORMAL_MIN = 0.02  # 2%
        self.BACKSPACE_RATE_NORMAL_MAX = 0.15  # 15%
        self.FIELD_TIME_BOT_THRESHOLD = 0.5    # seconds - too fast
        self.FIELD_TIME_NORMAL_MIN = 1.0       # seconds
        self.PASTE_COUNT_SUSPICIOUS = 3        # more than 3 pastes is suspicious
        self.RISKY_HOURS = range(1, 6)         # 1am-5am

    def setup_subscriptions(self):
        """Subscribe to all credit events."""
        self.event_bus.subscribe(EventTypes.CREDIT_CONSUMED, self.process_event)
        self.event_bus.subscribe(EventTypes.FEATURE_REQUEST, self.monitor_rate_limit)

    def process_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """Analyze credit consumption for abuse patterns."""
        user_uuid = event.data.get('user_uuid')
        metadata = event.data.get('metadata', {})

        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        if not user:
            return None

        # NEW: Check behavioral biometrics if available in metadata
        biometric_abuse = self._check_behavioral_biometrics(user, metadata)
        if biometric_abuse:
            return biometric_abuse

        # Check rapid consumption
        one_minute_ago = datetime.utcnow() - timedelta(minutes=1)
        recent_transactions = CreditTransaction.query.filter(
            CreditTransaction.user_uuid == user_uuid,
            CreditTransaction.timestamp >= one_minute_ago
        ).all()

        rapid_consumption = sum(t.credits_consumed for t in recent_transactions)

        if rapid_consumption > 20:
            return self._handle_abuse(user, 'rapid_consumption', {
                'credits_in_1min': rapid_consumption,
                'threshold': 20
            })

        # Check single feature exploitation
        last_10_transactions = CreditTransaction.query.filter_by(
            user_uuid=user_uuid
        ).order_by(CreditTransaction.timestamp.desc()).limit(10).all()

        if len(last_10_transactions) >= 10:
            same_action_count = sum(
                1 for t in last_10_transactions
                if t.action_type == last_10_transactions[0].action_type
            )

            if same_action_count >= 8:  # 80% same action
                return self._handle_abuse(user, 'feature_exploitation', {
                    'action_type': last_10_transactions[0].action_type,
                    'repetition_rate': same_action_count / 10
                })

        return None

    def monitor_rate_limit(self, event: AgentEvent):
        """Monitor request rate to detect bot behavior."""
        user_uuid = event.data.get('user_uuid')
        now = datetime.utcnow()

        # Initialize or get rate limit tracking
        if user_uuid not in self.rate_limits:
            self.rate_limits[user_uuid] = []

        # Add current request
        self.rate_limits[user_uuid].append(now)

        # Remove requests older than 10 seconds
        ten_seconds_ago = now - timedelta(seconds=10)
        self.rate_limits[user_uuid] = [
            ts for ts in self.rate_limits[user_uuid]
            if ts >= ten_seconds_ago
        ]

        # Check if too many requests in 10 seconds
        if len(self.rate_limits[user_uuid]) > 15:  # > 1.5 req/sec
            user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
            if user:
                self._handle_abuse(user, 'rate_limit_exceeded', {
                    'requests_in_10sec': len(self.rate_limits[user_uuid]),
                    'threshold': 15
                })

    def _check_behavioral_biometrics(self, user: AnonymousUser, metadata: Dict) -> Optional[AgentEvent]:
        """
        Check behavioral biometrics for bot-like behavior.
        
        Integrated from Eya's Trust Score Engine.
        Analyzes typing patterns, form interaction, and timing signals.
        """
        suspicion_score = 0
        flags = []
        
        # 1. Typing speed analysis
        typing_speed = metadata.get('typing_speed_ms')
        if typing_speed is not None:
            if typing_speed < self.TYPING_SPEED_BOT_THRESHOLD:
                suspicion_score += 30
                flags.append(f'bot_typing_speed:{typing_speed}ms')
            elif typing_speed < self.TYPING_SPEED_NORMAL_MIN or typing_speed > self.TYPING_SPEED_NORMAL_MAX:
                suspicion_score += 10
                flags.append(f'abnormal_typing:{typing_speed}ms')
        
        # 2. Backspace rate (humans make mistakes, bots don't)
        backspace_rate = metadata.get('backspace_rate')
        if backspace_rate is not None:
            if backspace_rate == 0.0:
                suspicion_score += 25
                flags.append('zero_backspace_rate')
            elif backspace_rate < self.BACKSPACE_RATE_NORMAL_MIN or backspace_rate > self.BACKSPACE_RATE_NORMAL_MAX:
                suspicion_score += 10
                flags.append(f'abnormal_backspace:{backspace_rate:.2%}')
        
        # 3. Field time (how long spent on each form field)
        field_time = metadata.get('field_time_avg_s')
        if field_time is not None:
            if field_time < self.FIELD_TIME_BOT_THRESHOLD:
                suspicion_score += 25
                flags.append(f'bot_field_time:{field_time}s')
            elif field_time < self.FIELD_TIME_NORMAL_MIN:
                suspicion_score += 10
                flags.append(f'fast_field_time:{field_time}s')
        
        # 4. Paste count (excessive pasting is suspicious)
        paste_count = metadata.get('paste_count', 0)
        if paste_count > self.PASTE_COUNT_SUSPICIOUS:
            suspicion_score += 20
            flags.append(f'excessive_pasting:{paste_count}')
        
        # 5. Time of day (1am-5am is riskier for fraud)
        hour_of_day = metadata.get('hour_of_day')
        if hour_of_day is not None and hour_of_day in self.RISKY_HOURS:
            suspicion_score += 15
            flags.append(f'risky_hour:{hour_of_day}h')
        
        # If suspicion score is high enough, flag as bot-like behavior
        if suspicion_score >= 50:  # High confidence bot detection
            return self._handle_abuse(user, 'bot_behavior_detected', {
                'suspicion_score': suspicion_score,
                'flags': flags,
                'typing_speed_ms': typing_speed,
                'backspace_rate': backspace_rate,
                'field_time_avg_s': field_time,
                'paste_count': paste_count,
                'hour_of_day': hour_of_day
            })
        elif suspicion_score >= 30:  # Medium suspicion - log but don't block
            self.log_decision('SuspiciousBehavior', {
                'user_uuid': user.user_uuid,
                'suspicion_score': suspicion_score,
                'flags': flags
            })
        
        return None

    def _handle_abuse(self, user: AnonymousUser, abuse_type: str, details: Dict) -> AgentEvent:
        """Handle detected abuse."""
        user.abuse_flags += 1

        # Update trust score dramatically
        user.trust_score = max(0, user.trust_score - 30)

        if user.trust_score < 20:
            user.trust_level = 'LOW'

        # Block if too many flags
        if user.abuse_flags >= 3:
            user.is_blocked = True
            self.log_decision('UserBlocked', {
                'user_uuid': user.user_uuid,
                'abuse_type': abuse_type,
                'total_flags': user.abuse_flags
            })

        db.session.commit()

        self.log_decision('AbuseDetected', {
            'user_uuid': user.user_uuid,
            'type': abuse_type,
            'details': details,
            'new_trust': user.trust_score
        })

        return self.emit_event(
            EventTypes.ABUSE_DETECTED,
            {
                'user_uuid': user.user_uuid,
                'abuse_type': abuse_type,
                'details': details,
                'abuse_flags': user.abuse_flags,
                'is_blocked': user.is_blocked,
                'new_trust_score': user.trust_score
            }
        )


# ============================================================================
# AGENT FACTORY
# ============================================================================

def create_all_agents():
    """
    Factory function to create all FUTC agents.

    Returns:
        tuple: (IdentityAgent, CreditAgent, TrustAgent, RiskAgent)
    """
    return (
        IdentityAgent(),
        CreditAgent(),
        TrustAgent(),
        RiskAgent()
    )

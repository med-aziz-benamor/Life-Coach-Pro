# ⚠️  THIS FILE IS FOR REFERENCE ONLY - DO NOT IMPORT ⚠️
# Active version: backend/futc/base_agent.py
# This file uses incorrect imports.

"""
Base Agent Architecture
=======================
Foundation for all FUTC agents with M2M communication.

This module provides:
- Abstract base agent class
- Event system for inter-agent communication
- Event types and schemas
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
import uuid


@dataclass
class AgentEvent:
    """
    Standard event structure for M2M communication.
    
    Events are the primary communication mechanism between agents.
    Each event has a type, source agent, payload, and timestamp.
    """
    event_id: str
    event_type: str
    source_agent: str
    data: Dict[str, Any]
    timestamp: datetime
    correlation_id: Optional[str] = None  # Links related events
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary for serialization."""
        return {
            'event_id': self.event_id,
            'event_type': self.event_type,
            'source_agent': self.source_agent,
            'data': self.data,
            'timestamp': self.timestamp.isoformat(),
            'correlation_id': self.correlation_id
        }
    
    @classmethod
    def create(cls, event_type: str, source_agent: str, data: Dict[str, Any], correlation_id: Optional[str] = None):
        """Factory method to create a new event."""
        return cls(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            source_agent=source_agent,
            data=data,
            timestamp=datetime.utcnow(),
            correlation_id=correlation_id
        )


class EventBus:
    """
    Simple in-memory event bus for agent communication.
    
    In production, this would be replaced with:
    - Redis Pub/Sub
    - Apache Kafka
    - RabbitMQ
    - AWS EventBridge
    
    For MVP, we use in-memory queues.
    """
    
    def __init__(self):
        self.subscribers = {}  # event_type -> list of callback functions
        self.event_history = []  # For debugging
        
    def subscribe(self, event_type: str, callback):
        """Subscribe to a specific event type."""
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(callback)
    
    def publish(self, event: AgentEvent):
        """Publish an event to all subscribers."""
        self.event_history.append(event)
        
        # Notify subscribers
        if event.event_type in self.subscribers:
            for callback in self.subscribers[event.event_type]:
                try:
                    callback(event)
                except Exception as e:
                    print(f"❌ Error in subscriber for {event.event_type}: {e}")
    
    def get_recent_events(self, limit: int = 100) -> List[AgentEvent]:
        """Get recent events for debugging."""
        return self.event_history[-limit:]
    
    def clear_history(self):
        """Clear event history (for testing)."""
        self.event_history.clear()


# Global event bus instance
event_bus = EventBus()


class BaseAgent(ABC):
    """
    Abstract base class for all FUTC agents.
    
    All agents must:
    1. Subscribe to relevant event types
    2. Process events when received
    3. Emit new events based on decisions
    4. Log decisions to ledger
    """
    
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.event_bus = event_bus
        self.decision_count = 0
        self.setup_subscriptions()
    
    @abstractmethod
    def setup_subscriptions(self):
        """Subscribe to relevant event types."""
        pass
    
    @abstractmethod
    def process_event(self, event: AgentEvent) -> Optional[AgentEvent]:
        """
        Process an event and optionally emit a new event.
        
        Args:
            event: The incoming event to process
            
        Returns:
            Optional new event to emit, or None
        """
        pass
    
    def emit_event(self, event_type: str, data: Dict[str, Any], correlation_id: Optional[str] = None):
        """
        Create and publish a new event.
        
        Args:
            event_type: Type of event to emit
            data: Event payload
            correlation_id: Optional ID linking related events
        """
        event = AgentEvent.create(
            event_type=event_type,
            source_agent=self.agent_name,
            data=data,
            correlation_id=correlation_id
        )
        self.event_bus.publish(event)
        self.decision_count += 1
        return event
    
    def log_decision(self, decision_type: str, details: Dict[str, Any]):
        """
        Log an agent decision for auditability.
        
        This is separate from events - it's purely for logging/debugging.
        """
        log_entry = {
            'agent': self.agent_name,
            'decision_type': decision_type,
            'details': details,
            'timestamp': datetime.utcnow().isoformat()
        }
        # In production, send to logging service
        print(f"📊 [{self.agent_name}] {decision_type}: {details}")
        return log_entry


class EventTypes:
    """
    Centralized registry of all event types.
    
    This ensures consistency across agents and
    makes it easy to see all possible events.
    """
    
    # Identity Agent Events
    NEW_VISITOR = "NewVisitor"
    IDENTITY_CREATED = "IdentityCreated"
    RETURNING_USER = "ReturningUser"
    IDENTITY_VERIFICATION_FAILED = "IdentityVerificationFailed"
    
    # Credit Agent Events
    FEATURE_REQUEST = "FeatureRequest"
    CREDIT_CONSUMED = "CreditConsumed"
    INSUFFICIENT_CREDITS = "InsufficientCredits"
    LOW_CREDIT_WARNING = "LowCreditWarning"
    CREDITS_GRANTED = "CreditsGranted"
    CHECKOUT_TRIGGERED = "CheckoutTriggered"
    
    # Trust Agent Events
    TRUST_UPDATE = "TrustUpdate"
    TRUST_LEVEL_CHANGED = "TrustLevelChanged"
    BEHAVIOR_ANALYZED = "BehaviorAnalyzed"
    
    # Risk Agent Events
    ABUSE_DETECTED = "AbuseDetected"
    RATE_LIMIT_TRIGGERED = "RateLimitTriggered"
    USER_BLOCKED = "UserBlocked"
    SUSPICIOUS_PATTERN = "SuspiciousPattern"
    
    # Payment Events
    PAYMENT_INITIATED = "PaymentInitiated"
    PAYMENT_COMPLETED = "PaymentCompleted"
    PAYMENT_FAILED = "PaymentFailed"
    
    # Ledger Events
    BLOCK_CREATED = "BlockCreated"
    CHAIN_VERIFIED = "ChainVerified"


class AgentDecisionResult:
    """
    Standardized result structure for agent decisions.
    
    This makes it easy to return consistent responses
    from agents to the orchestrator.
    """
    
    def __init__(self, 
                 approved: bool,
                 reason: str,
                 data: Optional[Dict[str, Any]] = None,
                 next_action: Optional[str] = None):
        self.approved = approved
        self.reason = reason
        self.data = data or {}
        self.next_action = next_action
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            'approved': self.approved,
            'reason': self.reason,
            'data': self.data,
            'next_action': self.next_action
        }
    
    @classmethod
    def approve(cls, reason: str, data: Optional[Dict[str, Any]] = None):
        """Factory method for approval decisions."""
        return cls(approved=True, reason=reason, data=data)
    
    @classmethod
    def deny(cls, reason: str, next_action: Optional[str] = None):
        """Factory method for denial decisions."""
        return cls(approved=False, reason=reason, next_action=next_action)


# Utility functions

def calculate_fingerprint_hash(fingerprint_data: Dict[str, Any]) -> str:
    """
    Calculate cryptographic hash of browser fingerprint.
    
    Args:
        fingerprint_data: Dictionary with browser metadata
        
    Returns:
        SHA-256 hash string
    """
    import hashlib
    import json
    
    # Sort keys for consistent hashing
    fingerprint_string = json.dumps(fingerprint_data, sort_keys=True)
    return hashlib.sha256(fingerprint_string.encode()).hexdigest()


def get_action_complexity(action_type: str, metadata: Dict[str, Any]) -> str:
    """
    Determine complexity level of an action.
    
    This helps agents decide how many credits to consume
    and how much to adjust trust scores.
    
    Args:
        action_type: Type of action (e.g., 'ChatbotQuery')
        metadata: Additional context about the action
        
    Returns:
        Complexity level: 'simple', 'medium', 'complex'
    """
    complexity_rules = {
        'ChatbotQuery': lambda m: 'complex' if m.get('query_length', 0) > 100 else 'simple',
        'NutritionPlan': lambda m: 'complex',  # Always complex
        'WorkoutPlan': lambda m: 'complex',
        'ExerciseRecommendation': lambda m: 'medium',
        'FoodScan': lambda m: 'medium'
    }
    
    rule = complexity_rules.get(action_type)
    if rule:
        return rule(metadata)
    return 'simple'


def should_trigger_checkout(credit_balance: int, trust_level: str) -> bool:
    """
    Determine if checkout should be triggered.
    
    Args:
        credit_balance: Current credit balance
        trust_level: User's trust level (HIGH/MEDIUM/LOW)
        
    Returns:
        bool: True if checkout should be shown
    """
    if credit_balance == 0:
        return True
    
    # High trust users get earlier warnings
    if trust_level == 'HIGH' and credit_balance <= 10:
        return False  # Just warn, don't force checkout yet
    
    # Medium/Low trust users must checkout when low
    if trust_level in ['MEDIUM', 'LOW'] and credit_balance <= 5:
        return True
    
    return False


# Example usage and testing

if __name__ == '__main__':
    # Test event creation and publishing
    class TestAgent(BaseAgent):
        def setup_subscriptions(self):
            self.event_bus.subscribe(EventTypes.NEW_VISITOR, self.process_event)
        
        def process_event(self, event: AgentEvent):
            print(f"Received event: {event.event_type}")
            self.emit_event(
                EventTypes.IDENTITY_CREATED,
                {'user_uuid': 'test-123', 'credits': 50},
                correlation_id=event.event_id
            )
    
    # Create test agent
    agent = TestAgent("TestAgent")
    
    # Publish test event
    test_event = AgentEvent.create(
        event_type=EventTypes.NEW_VISITOR,
        source_agent="System",
        data={'fingerprint': 'test_fp'}
    )
    event_bus.publish(test_event)
    
    # Check event history
    print(f"Events processed: {len(event_bus.get_recent_events())}")
    for event in event_bus.get_recent_events():
        print(f"  - {event.event_type} from {event.source_agent}")

"""
FUTC - First-Use Trust Credits System
======================================
AI-powered credit and trust management for anonymous users.

NOTE: Models, agents, and orchestrator are imported lazily to avoid
circular imports with Flask-SQLAlchemy. Import them directly when needed:

    from backend.futc.models import AnonymousUser, CreditTransaction
    from backend.futc.agents import CreditAgent
    from backend.futc.orchestrator import get_orchestrator
"""

from .base_agent import (
    BaseAgent,
    AgentEvent,
    EventTypes,
    AgentDecisionResult,
    event_bus,
    calculate_fingerprint_hash,
    get_action_complexity,
    should_trigger_checkout
)

__all__ = [
    # Base agent
    'BaseAgent',
    'AgentEvent',
    'EventTypes',
    'AgentDecisionResult',
    'event_bus',
    'calculate_fingerprint_hash',
    'get_action_complexity',
    'should_trigger_checkout',
]

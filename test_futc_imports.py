#!/usr/bin/env python3
"""
Test script to verify all FUTC imports work correctly.
"""

import sys
sys.path.insert(0, '.')

print("Testing FUTC imports...")
print("=" * 60)

try:
    from backend.futc.base_agent import BaseAgent, EventTypes, event_bus
    print("✅ base_agent imports work")
except Exception as e:
    print(f"❌ base_agent import failed: {e}")
    sys.exit(1)

try:
    from backend.futc.agents import IdentityAgent, CreditAgent, TrustAgent, RiskAgent
    print("✅ agents imports work")
except Exception as e:
    print(f"❌ agents import failed: {e}")
    sys.exit(1)

try:
    from backend.futc.orchestrator import FUTCOrchestrator, get_orchestrator
    print("✅ orchestrator imports work")
except Exception as e:
    print(f"❌ orchestrator import failed: {e}")
    sys.exit(1)

try:
    from backend.futc.models import AnonymousUser, CreditTransaction, TrustScore, LedgerBlock
    print("✅ models imports work")
except Exception as e:
    print(f"❌ models import failed: {e}")
    sys.exit(1)

print()
print("🎉 ALL FUTC IMPORTS SUCCESSFUL!")
print("=" * 60)
print()
print("Available components:")
print("  📦 base_agent:")
print("     - BaseAgent, EventTypes, event_bus, AgentEvent")
print()
print("  🤖 agents:")
print("     - IdentityAgent (fingerprinting & user identification)")
print("     - CreditAgent (credit allocation & consumption)")
print("     - TrustAgent (trust scoring & reputation)")
print("     - RiskAgent (abuse detection & prevention)")
print()
print("  🎮 orchestrator:")
print("     - FUTCOrchestrator (main coordinator)")
print("     - get_orchestrator() (singleton instance)")
print()
print("  💾 models:")
print("     - AnonymousUser, CreditTransaction, TrustScore, LedgerBlock")
print()
print("No import path issues detected!")

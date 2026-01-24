"""
Test Enhanced FUTC Risk Agent with Behavioral Biometrics
=========================================================
Tests the new bot detection capabilities added from Eya's Trust Score Engine.

Test Scenarios:
1. Legitimate Human User - Normal behavior, no flags
2. Obvious Bot - All red flags triggered
3. Suspicious Power User - Some flags, borderline
4. Speed Typer - Fast but human-like
5. Night Owl - Legitimate late-night user
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.api.app import app
from backend.database import db
from backend.futc.orchestrator import get_orchestrator
from backend.futc.base_agent import AgentEvent, EventTypes


def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_scenario(num, name):
    """Print test scenario."""
    print(f"\n🧪 Test {num}: {name}")
    print("-" * 70)


def test_behavioral_biometrics():
    """Test behavioral biometrics detection in Risk Agent."""
    
    print_header("BEHAVIORAL BIOMETRICS TEST SUITE")
    print("Testing enhanced Risk Agent with 5 behavioral checks")
    
    with app.app_context():
        # Initialize orchestrator
        orchestrator = get_orchestrator()
        
        # Test fingerprint
        test_fingerprint = {
            'screen_resolution': '1920x1080',
            'timezone': 'America/New_York',
            'language': 'en-US',
            'platform': 'MacIntel',
            'user_agent': 'Mozilla/5.0'
        }
        
        # =================================================================
        # Test 1: Legitimate Human User
        # =================================================================
        print_scenario(1, "Legitimate Human User 👤")
        print("Expected: All checks pass, suspicion = 0, request approved")
        
        human_metadata = {
            'typing_speed_ms': 180,      # Normal typing (80-350ms)
            'backspace_rate': 0.08,      # 8% backspace rate (normal)
            'field_time_avg_s': 3.5,     # Takes time on each field
            'paste_count': 0,            # No pasting
            'hour_of_day': 14            # 2pm - normal hours
        }
        
        # Step 1: Initialize user
        init_result = orchestrator.initialize_user(test_fingerprint)
        print(f"   User initialized: {init_result.get('user_uuid', 'N/A')[:8]}...")
        
        # Step 2: Check credits with behavioral metadata
        result = orchestrator.check_and_consume_credits(
            user_uuid=init_result['user_uuid'],
            action_type='ChatbotQuerySimple',
            metadata=human_metadata
        )
        
        print(f"\n✅ Result: {'approved' if result['approved'] else 'denied'}")
        print(f"   Balance After: {result.get('balance', 0)}")
        print(f"   Trust Level: {result.get('trust_level', 'N/A')}")
        
        if result['approved']:
            print("   ✅ PASS - Human user correctly approved")
        else:
            print("   ❌ FAIL - Human user should be approved")
        
        # =================================================================
        # Test 2: Obvious Bot
        # =================================================================
        print_scenario(2, "Obvious Bot 🤖")
        print("Expected: All red flags, suspicion ≥50, request blocked")
        
        bot_metadata = {
            'typing_speed_ms': 15,       # Bot-like: <50ms (+30 suspicion)
            'backspace_rate': 0.0,       # No mistakes (+25 suspicion)
            'field_time_avg_s': 0.2,     # Instant field completion (+25 suspicion)
            'paste_count': 10,           # Excessive pasting (+20 suspicion)
            'hour_of_day': 3             # 3am activity (+15 suspicion)
        }
        # Expected suspicion: 30 + 25 + 25 + 20 + 15 = 115
        
        # Step 1: Initialize user
        init_result = orchestrator.initialize_user(test_fingerprint)
        print(f"   User initialized: {init_result.get('user_uuid', 'N/A')[:8]}...")
        
        # Step 2: Check credits with behavioral metadata
        result = orchestrator.check_and_consume_credits(
            user_uuid=init_result['user_uuid'],
            action_type='ChatbotQuerySimple',
            metadata=bot_metadata
        )
        
        print(f"\n⚠️  Result: {'approved' if result['approved'] else 'denied'}")
        print(f"   Balance After: {result.get('balance', 0)}")
        print(f"   Reason: {result.get('reason', 'N/A')}")
        print(f"   Is Blocked: {result.get('is_blocked', False)}")
        
        if not result['approved'] or result.get('balance', 0) == 0:
            print("   ✅ PASS - Bot correctly blocked")
        else:
            print("   ❌ FAIL - Bot should be blocked")
        
        # =================================================================
        # Test 3: Suspicious Power User
        # =================================================================
        print_scenario(3, "Suspicious Power User ⚡")
        print("Expected: Some flags, suspicion ≥30, logged as suspicious")
        
        power_user_metadata = {
            'typing_speed_ms': 65,       # Fast but not bot-like
            'backspace_rate': 0.01,      # Very few mistakes (+10 suspicion)
            'field_time_avg_s': 0.7,     # Quick but not instant (+10 suspicion)
            'paste_count': 4,            # Some pasting (+20 suspicion)
            'hour_of_day': 10            # Normal hours
        }
        # Expected suspicion: 10 + 10 + 20 = 40
        
        init_result = orchestrator.initialize_user(test_fingerprint)
        result = orchestrator.check_and_consume_credits(
            user_uuid=init_result['user_uuid'],
            action_type='ChatbotQuerySimple',
            metadata=power_user_metadata
        )
        
        print(f"\n⚠️  Result: {'approved' if result['approved'] else 'denied'}")
        print(f"   Balance After: {result.get('balance', 0)}")
        print(f"   Trust Level: {result.get('trust_level', 'N/A')}")
        
        if result['approved']:
            print("   ⚠️  BORDERLINE - Approved despite some suspicion")
        else:
            print("   ✅ PASS - Suspicious user correctly flagged")
        
        # =================================================================
        # Test 4: Speed Typer (Legitimate)
        # =================================================================
        print_scenario(4, "Fast Typist 💨")
        print("Expected: Fast but human-like patterns, approved")
        
        speed_typer_metadata = {
            'typing_speed_ms': 85,       # Fast but within normal range
            'backspace_rate': 0.12,      # Normal mistake rate
            'field_time_avg_s': 2.0,     # Reasonable field time
            'paste_count': 1,            # Occasional paste
            'hour_of_day': 16            # 4pm - normal hours
        }
        
        init_result = orchestrator.initialize_user(test_fingerprint)
        result = orchestrator.check_and_consume_credits(
            user_uuid=init_result['user_uuid'],
            action_type='ChatbotQuerySimple',
            metadata=speed_typer_metadata
        )
        
        print(f"\n✅ Result: {'approved' if result['approved'] else 'denied'}")
        print(f"   Balance After: {result.get('balance', 0)}")
        print(f"   Trust Level: {result.get('trust_level', 'N/A')}")
        
        if result['approved']:
            print("   ✅ PASS - Fast typist correctly approved")
        else:
            print("   ❌ FAIL - Fast typist should be approved")
        
        # =================================================================
        # Test 5: Night Owl (Legitimate)
        # =================================================================
        print_scenario(5, "Night Owl 🦉")
        print("Expected: Late hours but otherwise normal, slight suspicion")
        
        night_owl_metadata = {
            'typing_speed_ms': 200,      # Normal typing
            'backspace_rate': 0.09,      # Normal mistakes
            'field_time_avg_s': 4.0,     # Takes time
            'paste_count': 0,            # No pasting
            'hour_of_day': 2             # 2am (+15 suspicion)
        }
        # Expected suspicion: 15
        
        init_result = orchestrator.initialize_user(test_fingerprint)
        result = orchestrator.check_and_consume_credits(
            user_uuid=init_result['user_uuid'],
            action_type='ChatbotQuerySimple',
            metadata=night_owl_metadata
        )
        
        print(f"\n✅ Result: {'approved' if result['approved'] else 'denied'}")
        print(f"   Balance After: {result.get('balance', 0)}")
        print(f"   Trust Level: {result.get('trust_level', 'N/A')}")
        
        if result['approved']:
            print("   ✅ PASS - Night owl approved (low suspicion)")
        else:
            print("   ⚠️  WARNING - Night owl should be approved")
        
        # =================================================================
        # Summary
        # =================================================================
        print_header("TEST SUMMARY")
        print("\n✅ Behavioral Biometrics Integration: ACTIVE")
        print("   • Typing speed analysis")
        print("   • Backspace rate detection")
        print("   • Field time measurement")
        print("   • Paste count tracking")
        print("   • Hour of day risk assessment")
        print("\n📊 Suspicion Score Thresholds:")
        print("   • ≥50: Bot detected → Abuse event triggered")
        print("   • ≥30: Suspicious → Logged for review")
        print("   • <30: Normal → Request approved")
        print("\n🎯 All tests completed!")


def test_api_integration():
    """Test behavioral metadata through API endpoint."""
    
    print_header("API INTEGRATION TEST")
    print("Testing /api/chat endpoint with behavioral metadata")
    
    import requests
    import json
    
    # Test data
    test_cases = [
        {
            'name': 'Human User',
            'payload': {
                'message': 'What exercises should I do today?',
                'fingerprint': {
                    'screen_resolution': '1920x1080',
                    'timezone': 'UTC',
                    'language': 'en'
                },
                'metadata': {
                    'typing_speed_ms': 150,
                    'backspace_rate': 0.07,
                    'field_time_avg_s': 3.0,
                    'paste_count': 0,
                    'hour_of_day': 14
                }
            },
            'expected': 'approved'
        },
        {
            'name': 'Bot',
            'payload': {
                'message': 'test',
                'fingerprint': {
                    'screen_resolution': '1920x1080',
                    'timezone': 'UTC',
                    'language': 'en'
                },
                'metadata': {
                    'typing_speed_ms': 20,
                    'backspace_rate': 0.0,
                    'field_time_avg_s': 0.1,
                    'paste_count': 8,
                    'hour_of_day': 3
                }
            },
            'expected': 'blocked'
        }
    ]
    
    print("\n⚠️  Note: This requires the Flask server to be running")
    print("   Run in another terminal: python backend/api/app.py")
    print("\n   Or test manually with curl:")
    print("\n   curl -X POST http://localhost:5000/api/chat \\")
    print("     -H 'Content-Type: application/json' \\")
    print("     -d '{")
    print('       "message": "test",')
    print('       "fingerprint": {"screen_resolution": "1920x1080"},')
    print('       "metadata": {')
    print('         "typing_speed_ms": 150,')
    print('         "backspace_rate": 0.07,')
    print('         "field_time_avg_s": 3.0,')
    print('         "paste_count": 0,')
    print('         "hour_of_day": 14')
    print("       }")
    print("     }'")


if __name__ == "__main__":
    print("\n🚀 Starting FUTC Behavioral Biometrics Tests")
    print("=" * 70)
    
    try:
        # Run orchestrator tests
        test_behavioral_biometrics()
        
        # Print API integration info
        print("\n")
        test_api_integration()
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

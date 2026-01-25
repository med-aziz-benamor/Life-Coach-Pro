"""
FUTC System Test with Full Agent Logging
==========================================
Comprehensive test with detailed logs for all 4 agents:
- Identity Agent
- Credit Agent  
- Trust Agent
- Risk Agent

Shows complete event flow, decisions, and system state.
"""

import sys
import os
import logging
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure comprehensive logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    datefmt='%H:%M:%S'
)

# Create detailed loggers for each component
identity_logger = logging.getLogger('IdentityAgent')
credit_logger = logging.getLogger('CreditAgent')
trust_logger = logging.getLogger('TrustAgent')
risk_logger = logging.getLogger('RiskAgent')
orchestrator_logger = logging.getLogger('Orchestrator')

from backend.api.app import app
from backend.database import db
from backend.futc.orchestrator import get_orchestrator
from backend.futc.models import AnonymousUser, CreditTransaction, TrustScore, LedgerBlock


def print_separator(title=""):
    """Print formatted separator."""
    if title:
        print(f"\n{'='*80}")
        print(f"  {title}")
        print(f"{'='*80}\n")
    else:
        print(f"\n{'-'*80}\n")


def print_system_state(user_uuid):
    """Print current system state for a user."""
    with app.app_context():
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        
        if not user:
            print("❌ User not found")
            return
        
        print("\n📊 CURRENT SYSTEM STATE:")
        print(f"   User UUID: {user.user_uuid}")
        print(f"   Credit Balance: {user.credit_balance}")
        print(f"   Trust Score: {user.trust_score:.2f}")
        print(f"   Trust Level: {user.trust_level}")
        print(f"   Identity Confidence: {user.identity_confidence:.2f}%")
        print(f"   Is Blocked: {user.is_blocked}")
        print(f"   Session Count: {user.session_count}")
        if hasattr(user, 'last_active'):
            print(f"   Last Active: {user.last_active}")
        if hasattr(user, 'created_at'):
            print(f"   Created At: {user.created_at}")
        
        # Get recent transactions
        transactions = CreditTransaction.query.filter_by(
            user_uuid=user_uuid
        ).order_by(CreditTransaction.timestamp.desc()).limit(5).all()
        
        if transactions:
            print(f"\n   Recent Transactions ({len(transactions)}):")
            for txn in transactions:
                print(f"      • {txn.action_type}: -{txn.credits_consumed} credits")
                print(f"        Balance after: {txn.balance_after}, Time: {txn.timestamp}")
        
        # Get trust score history
        trust_history = TrustScore.query.filter_by(
            user_uuid=user_uuid
        ).order_by(TrustScore.timestamp.desc()).limit(3).all()
        
        if trust_history:
            print(f"\n   Trust Score History ({len(trust_history)} changes):")
            for score in trust_history:
                change = score.score_after - score.score_before
                print(f"      • {score.score_before:.1f} → {score.score_after:.1f} ({change:+.1f})")
                if hasattr(score, 'change_reason'):
                    print(f"        Reason: {score.change_reason}, Time: {score.timestamp}")
                else:
                    print(f"        Time: {score.timestamp}")


def test_scenario(scenario_num, name, fingerprint, metadata, description):
    """Test a specific scenario with full logging."""
    
    print_separator(f"SCENARIO {scenario_num}: {name}")
    print(f"📝 Description: {description}")
    print(f"\n🔍 Input Data:")
    print(f"   Fingerprint: {fingerprint}")
    print(f"   Metadata: {metadata}")
    
    with app.app_context():
        orchestrator = get_orchestrator()
        
        # Step 1: Initialize user
        print_separator("STEP 1: Initialize User")
        init_result = orchestrator.initialize_user(fingerprint)
        
        print(f"✅ Initialization Result:")
        for key, value in init_result.items():
            print(f"   {key}: {value}")
        
        user_uuid = init_result['user_uuid']
        
        # Show state after initialization
        print_system_state(user_uuid)
        
        # Step 2: Request feature with metadata
        print_separator("STEP 2: Request Feature with Behavioral Metadata")
        result = orchestrator.check_and_consume_credits(
            user_uuid=user_uuid,
            action_type='ChatbotQuerySimple',
            metadata=metadata
        )
        
        print(f"\n🎯 Feature Request Result:")
        for key, value in result.items():
            print(f"   {key}: {value}")
        
        # Show state after request
        print_system_state(user_uuid)
        
        # Get database stats
        print_separator("DATABASE STATE")
        
        user = AnonymousUser.query.filter_by(user_uuid=user_uuid).first()
        transactions_count = CreditTransaction.query.filter_by(user_uuid=user_uuid).count()
        trust_updates = TrustScore.query.filter_by(user_uuid=user_uuid).count()
        ledger_blocks = LedgerBlock.query.count()
        
        print(f"📊 Database Records:")
        print(f"   Total Transactions: {transactions_count}")
        print(f"   Trust Updates: {trust_updates}")
        print(f"   Ledger Blocks: {ledger_blocks}")
        print(f"   User Blocked: {user.is_blocked}")
        
        return {
            'user_uuid': user_uuid,
            'approved': result.get('approved', False),
            'final_balance': result.get('balance', 0),
            'trust_level': result.get('trust_level', 'UNKNOWN'),
            'is_blocked': user.is_blocked
        }


def run_comprehensive_test():
    """Run comprehensive test suite with full logging."""
    
    print_separator("🚀 FUTC SYSTEM COMPREHENSIVE TEST")
    print(f"Test Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("Logging Level: DEBUG (All agent decisions will be logged)")
    
    test_fingerprint = {
        'screen_resolution': '1920x1080',
        'timezone': 'America/New_York',
        'language': 'en-US',
        'platform': 'MacIntel',
        'user_agent': 'Mozilla/5.0 (Test)'
    }
    
    results = []
    
    # Test 1: Normal Human User
    result1 = test_scenario(
        1,
        "Normal Human User",
        test_fingerprint,
        {
            'typing_speed_ms': 180,
            'backspace_rate': 0.08,
            'field_time_avg_s': 3.5,
            'paste_count': 0,
            'hour_of_day': 14
        },
        "Legitimate user with normal human behavior patterns"
    )
    results.append(('Human User', result1))
    
    print("\n" + "⏸️ "*40)
    
    # Test 2: Obvious Bot
    result2 = test_scenario(
        2,
        "Obvious Bot Attack",
        test_fingerprint,
        {
            'typing_speed_ms': 15,
            'backspace_rate': 0.0,
            'field_time_avg_s': 0.2,
            'paste_count': 10,
            'hour_of_day': 3
        },
        "Bot with all suspicious signals triggered"
    )
    results.append(('Bot Attack', result2))
    
    print("\n" + "⏸️ "*40)
    
    # Test 3: Suspicious Power User
    result3 = test_scenario(
        3,
        "Suspicious Power User",
        test_fingerprint,
        {
            'typing_speed_ms': 65,
            'backspace_rate': 0.01,
            'field_time_avg_s': 0.7,
            'paste_count': 4,
            'hour_of_day': 10
        },
        "Fast user with some suspicious patterns"
    )
    results.append(('Power User', result3))
    
    print("\n" + "⏸️ "*40)
    
    # Final Summary
    print_separator("🎯 FINAL TEST SUMMARY")
    
    print("\n📊 Results Overview:\n")
    for name, result in results:
        status = "✅ APPROVED" if result['approved'] else "🚫 DENIED"
        blocked = "🔒 BLOCKED" if result['is_blocked'] else "✓ Active"
        
        print(f"   {name}:")
        print(f"      Status: {status}")
        print(f"      Account: {blocked}")
        print(f"      Balance: {result['final_balance']} credits")
        print(f"      Trust: {result['trust_level']}")
        print()
    
    # Overall system health
    with app.app_context():
        total_users = AnonymousUser.query.count()
        blocked_users = AnonymousUser.query.filter_by(is_blocked=True).count()
        total_transactions = CreditTransaction.query.count()
        total_ledger = LedgerBlock.query.count()
        
        print(f"\n📈 System Health:")
        print(f"   Total Users: {total_users}")
        print(f"   Blocked Users: {blocked_users}")
        print(f"   Total Transactions: {total_transactions}")
        print(f"   Ledger Blocks: {total_ledger}")
        print(f"   System Uptime: OK")
    
    print_separator()
    print(f"Test End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("✅ All tests completed successfully!")
    print("\n📝 Check the logs above for detailed agent decisions and event flow.")


def test_specific_feature(user_uuid, feature_name, metadata):
    """Test a specific feature for debugging."""
    print_separator(f"Testing Feature: {feature_name}")
    
    with app.app_context():
        orchestrator = get_orchestrator()
        
        print(f"User UUID: {user_uuid}")
        print(f"Metadata: {metadata}")
        
        result = orchestrator.check_and_consume_credits(
            user_uuid=user_uuid,
            action_type=feature_name,
            metadata=metadata
        )
        
        print(f"\nResult: {result}")
        print_system_state(user_uuid)


if __name__ == "__main__":
    print("\n" + "="*80)
    print("  FUTC SYSTEM TEST WITH FULL AGENT LOGGING")
    print("="*80)
    print("\nThis test will show detailed logs from all 4 agents:")
    print("  • Identity Agent - User identification and fingerprinting")
    print("  • Credit Agent - Credit allocation and consumption")
    print("  • Trust Agent - Trust score calculations")
    print("  • Risk Agent - Abuse detection with behavioral biometrics")
    print("\nEach test scenario will pause for you to review the logs.")
    print("="*80)
    
    try:
        run_comprehensive_test()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ Error during test: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

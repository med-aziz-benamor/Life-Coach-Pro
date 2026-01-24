"""
FUTC Integration Test Script
Tests database tables, orchestrator, agents, and credit flow
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.api.app import app
from backend.database import db
from backend.futc.models import AnonymousUser, CreditTransaction, TrustScore, LedgerBlock
from backend.futc.orchestrator import get_orchestrator

def test_futc_integration():
    """Test FUTC integration."""
    print("🧪 Testing FUTC Integration")
    print("=" * 60)
    
    with app.app_context():
        # Test 1: Database tables exist
        print("\n1. Checking database tables...")
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        
        required_tables = ['futc_anonymous_users', 'futc_credit_transactions', 'futc_trust_scores', 'futc_ledger_blocks']
        all_tables_exist = True
        for table in required_tables:
            if table in tables:
                print(f"   ✅ {table}")
            else:
                print(f"   ❌ {table} - MISSING!")
                all_tables_exist = False
        
        if not all_tables_exist:
            print("\n⚠️  Run 'python create_futc_tables.py' to create missing tables")
            return False
        
        # Test 2: Orchestrator initializes
        print("\n2. Testing orchestrator...")
        try:
            orchestrator = get_orchestrator()
            print(f"   ✅ Orchestrator created")
            print(f"   Agents: {list(orchestrator.agents.keys())}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 3: Create test user
        print("\n3. Testing user initialization...")
        try:
            result = orchestrator.initialize_user({
                'user_agent': 'TestAgent/1.0',
                'language': 'en-US',
                'screen_resolution': '1920x1080',
                'timezone': 'UTC'
            })
            if result['success']:
                print(f"   ✅ User created: {result['user_uuid']}")
                print(f"   Credits: {result['credit_balance']}")
                print(f"   Trust: {result['trust_score']} ({result['trust_level']})")
                test_uuid = result['user_uuid']
            else:
                print(f"   ❌ Failed: {result.get('error')}")
                return False
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 4: Consume credits
        print("\n4. Testing credit consumption...")
        try:
            result = orchestrator.check_and_consume_credits(
                user_uuid=test_uuid,
                action_type='ChatbotQuerySimple',
                metadata={'test': True}
            )
            if result['approved']:
                print(f"   ✅ Credits consumed")
                print(f"   Consumed: {result['consumed']}")
                print(f"   Balance: {result['balance']}")
                print(f"   Trust Level: {result['trust_level']}")
            else:
                print(f"   ❌ Failed: {result.get('reason', 'Unknown')}")
                return False
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 5: Check user status
        print("\n5. Testing user status retrieval...")
        try:
            status = orchestrator.get_user_status(test_uuid)
            if status['exists']:
                print(f"   ✅ User status retrieved")
                print(f"   Credit Balance: {status['credit_balance']}")
                print(f"   Trust Score: {status['trust_score']}")
                print(f"   Trust Level: {status['trust_level']}")
                print(f"   Total Transactions: {status['transaction_count']}")
            else:
                print(f"   ❌ User not found")
                return False
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return False
        
        # Test 6: Ledger integrity
        print("\n6. Testing ledger...")
        try:
            blocks = LedgerBlock.query.count()
            print(f"   ✅ Ledger blocks: {blocks}")
            
            if blocks > 0:
                verification = LedgerBlock.verify_chain()
                if verification['valid']:
                    print(f"   ✅ Chain integrity: VALID")
                else:
                    print(f"   ❌ Chain integrity: INVALID")
                    print(f"   Issues: {verification}")
            else:
                print(f"   ⚠️  No blocks in ledger yet")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
        
        # Test 7: Database record counts
        print("\n7. Database statistics...")
        try:
            user_count = AnonymousUser.query.count()
            transaction_count = CreditTransaction.query.count()
            trust_count = TrustScore.query.count()
            ledger_count = LedgerBlock.query.count()
            
            print(f"   📊 Anonymous Users: {user_count}")
            print(f"   📊 Credit Transactions: {transaction_count}")
            print(f"   📊 Trust Scores: {trust_count}")
            print(f"   📊 Ledger Blocks: {ledger_count}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
        
        print("\n" + "=" * 60)
        print("✅ FUTC Integration Test Complete!")
        print("\n📋 Next steps:")
        print("1. Run: python backend/api/app.py")
        print("2. Open: http://localhost:5000")
        print("3. Open browser console (F12)")
        print("4. Check for: '✅ FUTC initialized successfully'")
        print("5. Try chatbot - credits should decrease")
        print("6. Check credit meter in top-right corner")
        
        return True

if __name__ == '__main__':
    try:
        success = test_futc_integration()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

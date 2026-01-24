"""
FUTC Integration Diagnostic Script
Run this before starting the server to catch issues early
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def check_imports():
    """Check if all FUTC modules can be imported"""
    print("🔍 Checking FUTC Imports...")
    print("-" * 60)
    
    issues = []
    
    # Check backend.futc modules
    try:
        from backend.futc import base_agent
        print("✅ backend.futc.base_agent")
    except Exception as e:
        print(f"❌ backend.futc.base_agent - {e}")
        issues.append(("base_agent", str(e)))
    
    try:
        from backend.futc import agents
        print("✅ backend.futc.agents")
    except Exception as e:
        print(f"❌ backend.futc.agents - {e}")
        issues.append(("agents", str(e)))
    
    try:
        from backend.futc import orchestrator
        print("✅ backend.futc.orchestrator")
    except Exception as e:
        print(f"❌ backend.futc.orchestrator - {e}")
        issues.append(("orchestrator", str(e)))
    
    try:
        from backend.futc import models
        print("✅ backend.futc.models")
    except Exception as e:
        print(f"❌ backend.futc.models - {e}")
        issues.append(("models", str(e)))
    
    try:
        from backend.api.routes import futc_routes
        print("✅ backend.api.routes.futc_routes")
    except Exception as e:
        print(f"❌ backend.api.routes.futc_routes - {e}")
        issues.append(("futc_routes", str(e)))
    
    return issues

def check_flask_app():
    """Check if Flask app can be created"""
    print("\n🔍 Checking Flask App...")
    print("-" * 60)
    
    try:
        from backend.api.app import app, db
        print("✅ Flask app imported successfully")
        
        with app.app_context():
            # Check database connection
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            print(f"✅ Database connected ({len(tables)} tables)")
            
            # Check for FUTC tables
            futc_tables = [t for t in tables if t.startswith('futc_')]
            if len(futc_tables) == 4:
                print(f"✅ All 4 FUTC tables exist: {futc_tables}")
            else:
                print(f"⚠️  Only {len(futc_tables)} FUTC tables found: {futc_tables}")
                print("   Run: python create_futc_tables.py")
        
        return True
    except Exception as e:
        print(f"❌ Flask app error: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_routes():
    """Check if FUTC routes are registered"""
    print("\n🔍 Checking Routes...")
    print("-" * 60)
    
    try:
        from backend.api.app import app
        
        futc_routes = []
        other_routes = []
        
        for rule in app.url_map.iter_rules():
            if '/futc' in rule.rule:
                futc_routes.append(f"{rule.rule} [{','.join(rule.methods - {'HEAD', 'OPTIONS'})}]")
            else:
                other_routes.append(f"{rule.rule} [{','.join(rule.methods - {'HEAD', 'OPTIONS'})}]")
        
        if futc_routes:
            print(f"✅ Found {len(futc_routes)} FUTC routes:")
            for route in sorted(futc_routes):
                print(f"   {route}")
        else:
            print("❌ No FUTC routes found!")
            print("   Check if futc_bp is registered in app.py")
        
        print(f"\n📊 Total routes: {len(futc_routes) + len(other_routes)}")
        print(f"   - FUTC: {len(futc_routes)}")
        print(f"   - Other: {len(other_routes)}")
        
        return len(futc_routes) > 0
    except Exception as e:
        print(f"❌ Route check error: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_orchestrator():
    """Check if orchestrator can be instantiated"""
    print("\n🔍 Checking Orchestrator...")
    print("-" * 60)
    
    try:
        from backend.api.app import app
        from backend.futc.orchestrator import get_orchestrator
        
        with app.app_context():
            orchestrator = get_orchestrator()
            print(f"✅ Orchestrator created")
            print(f"   Agents: {list(orchestrator.agents.keys())}")
            
            # Try to initialize a test user
            result = orchestrator.initialize_user({
                'user_agent': 'DiagnosticScript/1.0',
                'language': 'en-US'
            })
            
            if result['success']:
                print(f"✅ Test user created: {result['user_uuid'][:16]}...")
                print(f"   Initial credits: {result['credit_balance']}")
                print(f"   Trust level: {result['trust_level']}")
                return True
            else:
                print(f"❌ User creation failed: {result.get('error')}")
                return False
                
    except Exception as e:
        print(f"❌ Orchestrator error: {e}")
        import traceback
        traceback.print_exc()
        return False

def check_frontend_files():
    """Check if frontend FUTC files exist"""
    print("\n🔍 Checking Frontend Files...")
    print("-" * 60)
    
    files = {
        'FUTC Client SDK': 'frontend/static/js/futc-client.js',
        'FUTC CSS': 'frontend/static/css/futc.css',
        'Chat JavaScript': 'frontend/static/js/chat.js'
    }
    
    all_exist = True
    for name, path in files.items():
        if os.path.exists(path):
            size = os.path.getsize(path)
            print(f"✅ {name}: {path} ({size:,} bytes)")
        else:
            print(f"❌ {name}: {path} - NOT FOUND")
            all_exist = False
    
    return all_exist

def main():
    """Run all diagnostic checks"""
    print("=" * 60)
    print("🏥 FUTC INTEGRATION DIAGNOSTIC")
    print("=" * 60)
    
    results = []
    
    # Check imports
    import_issues = check_imports()
    results.append(("Imports", len(import_issues) == 0))
    
    # Check Flask app
    flask_ok = check_flask_app()
    results.append(("Flask App", flask_ok))
    
    # Check routes
    routes_ok = check_routes()
    results.append(("Routes", routes_ok))
    
    # Check orchestrator
    orchestrator_ok = check_orchestrator()
    results.append(("Orchestrator", orchestrator_ok))
    
    # Check frontend files
    frontend_ok = check_frontend_files()
    results.append(("Frontend Files", frontend_ok))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 DIAGNOSTIC SUMMARY")
    print("=" * 60)
    
    for name, status in results:
        icon = "✅" if status else "❌"
        print(f"{icon} {name}")
    
    all_passed = all(status for _, status in results)
    
    if all_passed:
        print("\n🎉 All checks passed! Ready to start server.")
        print("\nTo start the server:")
        print("  python backend/api/app.py")
        print("\nThen visit:")
        print("  http://localhost:5001")
        return 0
    else:
        print("\n⚠️  Some checks failed. Fix issues above before starting.")
        
        # Provide specific guidance
        if import_issues:
            print("\n💡 Import Issues Found:")
            for module, error in import_issues:
                print(f"   - {module}: {error}")
        
        return 1

if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n⚠️  Diagnostic interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

"""
FUTC Database Migration Script
Creates all FUTC tables in the database.
"""

from backend.api.app import app
from backend.database import db
from backend.futc.models import AnonymousUser, CreditTransaction, TrustScore, LedgerBlock

def create_tables():
    """Create FUTC database tables."""
    with app.app_context():
        # Create all tables
        db.create_all()
        
        print("✅ Database tables created successfully!")
        print("\n📋 FUTC Tables:")
        print("   - futc_anonymous_users")
        print("   - futc_credit_transactions")
        print("   - futc_trust_scores")
        print("   - futc_ledger_blocks")
        
        # Verify tables exist
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        
        print(f"\n📊 Total tables in database: {len(tables)}")
        print("\n🗂️  All tables:")
        for table in sorted(tables):
            prefix = "   🔹 FUTC: " if table.startswith('futc_') else "   • Core: "
            print(f"{prefix}{table}")
        
        # Count FUTC tables
        futc_tables = [t for t in tables if t.startswith('futc_')]
        core_tables = [t for t in tables if not t.startswith('futc_')]
        
        print(f"\n✅ Summary:")
        print(f"   Core tables: {len(core_tables)}")
        print(f"   FUTC tables: {len(futc_tables)}")
        print(f"   Total: {len(tables)}")

if __name__ == '__main__':
    print("🚀 Starting FUTC database migration...\n")
    try:
        create_tables()
        print("\n✨ Migration completed successfully!")
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        raise

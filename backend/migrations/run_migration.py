#!/usr/bin/env python3
"""
Migration Script: Add Payment Verification Fields
==================================================
Adds one-time verification tracking fields to the AnonymousUser model.

Usage:
    python backend/migrations/run_migration.py

This script will:
1. Connect to the database using SQLAlchemy
2. Add 6 new columns to futc_anonymous_users table
3. Create indexes for performance
4. Display migration results
"""

import sys
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent.parent
sys.path.insert(0, str(backend_path))

from database import db
from api.app import create_app
from sqlalchemy import text

def run_migration():
    """Execute the migration to add payment verification fields."""
    
    print("🔧 Starting database migration...")
    print("=" * 60)
    
    # Create Flask app context
    app = create_app()
    
    with app.app_context():
        try:
            # Check if columns already exist
            result = db.session.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'futc_anonymous_users' 
                AND column_name = 'is_payment_verified'
            """))
            
            if result.fetchone():
                print("⚠️  Migration already applied - columns exist")
                print("Skipping migration...")
                return True
            
            print("📝 Adding verification tracking columns...")
            
            # Add columns
            migrations = [
                "ALTER TABLE futc_anonymous_users ADD COLUMN is_payment_verified BOOLEAN DEFAULT FALSE NOT NULL",
                "ALTER TABLE futc_anonymous_users ADD COLUMN verification_date TIMESTAMP",
                "ALTER TABLE futc_anonymous_users ADD COLUMN verified_card_last4 VARCHAR(4)",
                "ALTER TABLE futc_anonymous_users ADD COLUMN verified_face_hash VARCHAR(64)",
                "ALTER TABLE futc_anonymous_users ADD COLUMN face_verified BOOLEAN DEFAULT FALSE NOT NULL",
                "ALTER TABLE futc_anonymous_users ADD COLUMN card_verified BOOLEAN DEFAULT FALSE NOT NULL"
            ]
            
            for migration_sql in migrations:
                db.session.execute(text(migration_sql))
                print(f"   ✅ {migration_sql.split('ADD COLUMN')[1].split()[0]}")
            
            print("\n📊 Creating performance indexes...")
            
            # Create indexes
            indexes = [
                "CREATE INDEX idx_payment_verified ON futc_anonymous_users(is_payment_verified)",
                "CREATE INDEX idx_verification_date ON futc_anonymous_users(verification_date)"
            ]
            
            for index_sql in indexes:
                try:
                    db.session.execute(text(index_sql))
                    print(f"   ✅ {index_sql.split('INDEX')[1].split('ON')[0].strip()}")
                except Exception as e:
                    if "already exists" in str(e):
                        print(f"   ⏭️  Index already exists")
                    else:
                        raise
            
            # Commit changes
            db.session.commit()
            
            print("\n" + "=" * 60)
            print("✅ Migration completed successfully!")
            
            # Display stats
            result = db.session.execute(text("""
                SELECT 
                    COUNT(*) as total_users,
                    COUNT(CASE WHEN is_payment_verified = TRUE THEN 1 END) as verified_users
                FROM futc_anonymous_users
            """))
            
            stats = result.fetchone()
            print(f"\n📊 Database Stats:")
            print(f"   Total Users: {stats[0]}")
            print(f"   Verified Users: {stats[1]}")
            print(f"   Unverified Users: {stats[0] - stats[1]}")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Migration failed: {e}")
            db.session.rollback()
            return False

if __name__ == '__main__':
    success = run_migration()
    sys.exit(0 if success else 1)

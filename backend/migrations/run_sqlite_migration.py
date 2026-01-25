#!/usr/bin/env python3
"""
SQLite Migration: Add Payment Verification Fields
==================================================
Adds one-time verification tracking to AnonymousUser table.

This script works with SQLite (the default database).
"""

import sqlite3
import sys
from pathlib import Path

# Database path - check multiple possible locations
BASE_DIR = Path(__file__).parent.parent.parent
POSSIBLE_DB_PATHS = [
    BASE_DIR / 'instance' / 'ai_fitness_coach.db',
    BASE_DIR / 'backend' / 'api' / 'instance' / 'ai_fitness_coach.db',
    BASE_DIR / 'backend' / 'database' / 'fitness_coach.db',
]

# Find the actual database
DB_PATH = None
for path in POSSIBLE_DB_PATHS:
    if path.exists():
        DB_PATH = path
        break

if DB_PATH is None:
    # Use the first path as default (will be created)
    DB_PATH = POSSIBLE_DB_PATHS[0]

def run_migration():
    """Execute the migration."""
    
    print("=" * 70)
    print("🔧 SQLite Migration: Add Payment Verification Fields")
    print("=" * 70)
    print(f"\n📂 Database: {DB_PATH}")
    
    if not DB_PATH.exists():
        print(f"\n❌ Database not found at: {DB_PATH}")
        print("   Make sure Flask backend has been run at least once.")
        return False
    
    try:
        # Connect to database
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Check if columns already exist
        cursor.execute("PRAGMA table_info(futc_anonymous_users)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'is_payment_verified' in columns:
            print("\n⚠️  Migration already applied!")
            print("   Columns already exist in database.")
            
            # Show stats
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(CASE WHEN is_payment_verified = 1 THEN 1 END) as verified
                FROM futc_anonymous_users
            """)
            total, verified = cursor.fetchone()
            print(f"\n📊 Current Stats:")
            print(f"   Total Users: {total}")
            print(f"   Verified Users: {verified}")
            print(f"   Unverified Users: {total - verified}")
            
            conn.close()
            return True
        
        print("\n📝 Adding columns...")
        
        # Add columns (SQLite doesn't support multiple ADD COLUMN in one statement)
        migrations = [
            "ALTER TABLE futc_anonymous_users ADD COLUMN is_payment_verified BOOLEAN DEFAULT 0 NOT NULL",
            "ALTER TABLE futc_anonymous_users ADD COLUMN verification_date TIMESTAMP",
            "ALTER TABLE futc_anonymous_users ADD COLUMN verified_card_last4 VARCHAR(4)",
            "ALTER TABLE futc_anonymous_users ADD COLUMN verified_face_hash VARCHAR(64)",
            "ALTER TABLE futc_anonymous_users ADD COLUMN face_verified BOOLEAN DEFAULT 0 NOT NULL",
            "ALTER TABLE futc_anonymous_users ADD COLUMN card_verified BOOLEAN DEFAULT 0 NOT NULL"
        ]
        
        for migration_sql in migrations:
            column_name = migration_sql.split('ADD COLUMN')[1].split()[0]
            cursor.execute(migration_sql)
            print(f"   ✅ {column_name}")
        
        print("\n📊 Creating indexes...")
        
        # Create indexes
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_payment_verified 
            ON futc_anonymous_users(is_payment_verified)
        """)
        print("   ✅ idx_payment_verified")
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_verification_date 
            ON futc_anonymous_users(verification_date)
        """)
        print("   ✅ idx_verification_date")
        
        # Commit changes
        conn.commit()
        
        print("\n" + "=" * 70)
        print("✅ Migration completed successfully!")
        print("=" * 70)
        
        # Show stats
        cursor.execute("SELECT COUNT(*) FROM futc_anonymous_users")
        total = cursor.fetchone()[0]
        print(f"\n📊 Database Stats:")
        print(f"   Total Users: {total}")
        print(f"   All users set to unverified (is_payment_verified = 0)")
        
        conn.close()
        return True
        
    except sqlite3.OperationalError as e:
        if "no such table" in str(e):
            print(f"\n❌ Table 'futc_anonymous_users' not found!")
            print("   Run the Flask backend first to create tables:")
            print("   cd backend && python api/app.py")
        else:
            print(f"\n❌ Database error: {e}")
        return False
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        return False

if __name__ == '__main__':
    success = run_migration()
    
    if success:
        print("\n🎉 Next Steps:")
        print("   1. Restart Flask backend to load updated schema")
        print("   2. Test first-time user flow (see QUICKSTART_ONE_TIME_VERIFICATION.md)")
        print("   3. Test returning user flow (should skip verification)")
    else:
        print("\n⚠️  Please fix the issues above and try again.")
    
    sys.exit(0 if success else 1)

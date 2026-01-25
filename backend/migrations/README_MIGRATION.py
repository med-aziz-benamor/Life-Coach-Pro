"""
Simple Migration Script: Add Payment Verification Fields
=========================================================
Run this after starting your Flask app to add verification columns.

Usage:
    1. Start Flask backend: python backend/api/app.py
    2. In Python console or new terminal:
       >>> from backend.database import db
       >>> from backend.api.app import app
       >>> with app.app_context():
       ...     from sqlalchemy import text
       ...     db.session.execute(text("ALTER TABLE futc_anonymous_users ADD COLUMN is_payment_verified BOOLEAN DEFAULT FALSE"))
       ...     db.session.execute(text("ALTER TABLE futc_anonymous_users ADD COLUMN verification_date TIMESTAMP"))
       ...     db.session.execute(text("ALTER TABLE futc_anonymous_users ADD COLUMN verified_card_last4 VARCHAR(4)"))
       ...     db.session.execute(text("ALTER TABLE futc_anonymous_users ADD COLUMN verified_face_hash VARCHAR(64)"))
       ...     db.session.execute(text("ALTER TABLE futc_anonymous_users ADD COLUMN face_verified BOOLEAN DEFAULT FALSE"))
       ...     db.session.execute(text("ALTER TABLE futc_anonymous_users ADD COLUMN card_verified BOOLEAN DEFAULT FALSE"))
       ...     db.session.commit()
       ...     print("✅ Migration completed!")

OR run this SQL directly in your database client:
"""

SQL_MIGRATION = """
-- Add payment verification fields
ALTER TABLE futc_anonymous_users ADD COLUMN is_payment_verified BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE futc_anonymous_users ADD COLUMN verification_date TIMESTAMP;
ALTER TABLE futc_anonymous_users ADD COLUMN verified_card_last4 VARCHAR(4);
ALTER TABLE futc_anonymous_users ADD COLUMN verified_face_hash VARCHAR(64);
ALTER TABLE futc_anonymous_users ADD COLUMN face_verified BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE futc_anonymous_users ADD COLUMN card_verified BOOLEAN DEFAULT FALSE NOT NULL;

-- Create indexes
CREATE INDEX idx_payment_verified ON futc_anonymous_users(is_payment_verified);
CREATE INDEX idx_verification_date ON futc_anonymous_users(verification_date);
"""

print("=" * 80)
print("Database Migration: Add Payment Verification Fields")
print("=" * 80)
print("\nOption 1: Run SQL directly in your database client:")
print(SQL_MIGRATION)
print("\nOption 2: The columns will be automatically created when Flask app starts")
print("          if you use db.create_all() in your app initialization.")
print("\nOption 3: Wait for first verification - the backend will handle missing columns")
print("=" * 80)

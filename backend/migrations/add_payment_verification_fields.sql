-- Migration: Add payment verification fields to futc_anonymous_users table
-- Purpose: Enable one-time payment verification (verify once, skip on subsequent purchases)
-- Date: 2026-01-25

-- Add verification tracking columns
ALTER TABLE futc_anonymous_users ADD COLUMN IF NOT EXISTS is_payment_verified BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE futc_anonymous_users ADD COLUMN IF NOT EXISTS verification_date TIMESTAMP;
ALTER TABLE futc_anonymous_users ADD COLUMN IF NOT EXISTS verified_card_last4 VARCHAR(4);
ALTER TABLE futc_anonymous_users ADD COLUMN IF NOT EXISTS verified_face_hash VARCHAR(64);
ALTER TABLE futc_anonymous_users ADD COLUMN IF NOT EXISTS face_verified BOOLEAN DEFAULT FALSE NOT NULL;
ALTER TABLE futc_anonymous_users ADD COLUMN IF NOT EXISTS card_verified BOOLEAN DEFAULT FALSE NOT NULL;

-- Create index on is_payment_verified for faster queries
CREATE INDEX IF NOT EXISTS idx_payment_verified ON futc_anonymous_users(is_payment_verified);
CREATE INDEX IF NOT EXISTS idx_verification_date ON futc_anonymous_users(verification_date);

-- Display migration info
SELECT 
    'Migration completed successfully' as status,
    COUNT(*) as total_users,
    COUNT(CASE WHEN is_payment_verified = TRUE THEN 1 END) as verified_users
FROM futc_anonymous_users;

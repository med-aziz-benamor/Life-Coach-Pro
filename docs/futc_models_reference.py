"""
FUTC Database Models - REFERENCE DOCUMENTATION
================================================
⚠️  THIS FILE IS FOR REFERENCE ONLY - DO NOT IMPORT ⚠️

The active FUTC models are located in: backend/futc/models.py

This file provides reference documentation for the database schema.
Use backend/futc/models.py for actual implementation.

SQLAlchemy models for First-Use Trust Credits system.

This module defines the database schema for:
- Anonymous user identities
- Credit transactions
- Trust score history
- Blockchain-inspired ledger

DIFFERENCES FROM ACTIVE VERSION:
- This uses standalone db = SQLAlchemy() (NOT integrated)
- Active version uses: from backend.database import db
- Table names: 'anonymous_users' vs 'futc_anonymous_users' (active)
- Foreign keys reference different table names

For integration, always use: from backend.futc.models import AnonymousUser, ...
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
import hashlib
import json

db = SQLAlchemy()


class AnonymousUser(db.Model):
    """
    Represents an anonymous user identified by browser fingerprint.
    
    Stores credit balance, trust metrics, and identity confidence.
    No personally identifiable information is collected.
    """
    __tablename__ = 'anonymous_users'
    
    id = db.Column(db.Integer, primary_key=True)
    user_uuid = db.Column(db.String(36), unique=True, nullable=False, index=True)
    fingerprint_hash = db.Column(db.String(64), index=True)
    
    # Credit management
    credit_balance = db.Column(db.Integer, default=50, nullable=False)
    total_credits_granted = db.Column(db.Integer, default=50, nullable=False)
    total_credits_consumed = db.Column(db.Integer, default=0, nullable=False)
    
    # Trust metrics
    trust_score = db.Column(db.Float, default=50.0, nullable=False)
    trust_level = db.Column(db.String(10), default='MEDIUM', nullable=False)  # HIGH/MEDIUM/LOW
    
    # Identity metadata
    identity_confidence = db.Column(db.Float, default=80.0, nullable=False)
    abuse_flags = db.Column(db.Integer, default=0, nullable=False)
    is_blocked = db.Column(db.Boolean, default=False, nullable=False)
    
    # Session tracking
    session_count = db.Column(db.Integer, default=1, nullable=False)
    first_visit = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_activity = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    transactions = db.relationship('CreditTransaction', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    trust_history = db.relationship('TrustScore', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<AnonymousUser {self.user_uuid} | Credits: {self.credit_balance} | Trust: {self.trust_score:.1f}>'
    
    def to_dict(self):
        """Serialize user data for API responses."""
        return {
            'user_uuid': self.user_uuid,
            'credit_balance': self.credit_balance,
            'trust_score': round(self.trust_score, 2),
            'trust_level': self.trust_level,
            'identity_confidence': round(self.identity_confidence, 2),
            'session_count': self.session_count,
            'first_visit': self.first_visit.isoformat(),
            'last_activity': self.last_activity.isoformat(),
            'is_blocked': self.is_blocked
        }
    
    def update_activity(self):
        """Update last activity timestamp."""
        self.last_activity = datetime.utcnow()
    
    def increment_session(self):
        """Increment session counter."""
        self.session_count += 1
        self.update_activity()


class CreditTransaction(db.Model):
    """
    Records every credit consumption event.
    
    Provides audit trail and enables usage analytics.
    Linked to ledger blocks for cryptographic verification.
    """
    __tablename__ = 'credit_transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_uuid = db.Column(db.String(36), db.ForeignKey('anonymous_users.user_uuid'), nullable=False, index=True)
    
    # Transaction details
    action_type = db.Column(db.String(50), nullable=False)  # 'ChatbotQuery', 'NutritionPlan', etc.
    credits_consumed = db.Column(db.Integer, nullable=False)
    balance_before = db.Column(db.Integer, nullable=False)
    balance_after = db.Column(db.Integer, nullable=False)
    
    # Context and metadata
    action_metadata = db.Column(db.JSON, default=dict)  # Store action-specific data
    complexity_level = db.Column(db.String(20))  # 'simple', 'complex', etc.
    
    # Timestamps
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Ledger integration
    ledger_block_id = db.Column(db.Integer, db.ForeignKey('ledger_blocks.id'))
    
    def __repr__(self):
        return f'<CreditTransaction {self.action_type} | -{self.credits_consumed} credits>'
    
    def to_dict(self):
        """Serialize transaction for API responses."""
        return {
            'id': self.id,
            'user_uuid': self.user_uuid,
            'action_type': self.action_type,
            'credits_consumed': self.credits_consumed,
            'balance_before': self.balance_before,
            'balance_after': self.balance_after,
            'timestamp': self.timestamp.isoformat(),
            'metadata': self.action_metadata
        }


class TrustScore(db.Model):
    """
    Tracks trust score changes over time.
    
    Each entry records what caused a trust score adjustment,
    enabling transparency and debugging of trust algorithms.
    """
    __tablename__ = 'trust_scores'
    
    id = db.Column(db.Integer, primary_key=True)
    user_uuid = db.Column(db.String(36), db.ForeignKey('anonymous_users.user_uuid'), nullable=False, index=True)
    
    # Score tracking
    score_before = db.Column(db.Float, nullable=False)
    score_after = db.Column(db.Float, nullable=False)
    score_delta = db.Column(db.Float, nullable=False)
    change_reason = db.Column(db.String(100), nullable=False)
    
    # Contributing factors
    interaction_quality = db.Column(db.Float, default=0.0)
    usage_consistency = db.Column(db.Float, default=0.0)
    feature_diversity = db.Column(db.Float, default=0.0)
    session_engagement = db.Column(db.Float, default=0.0)
    abuse_penalty = db.Column(db.Float, default=0.0)
    
    # Resulting trust level
    new_trust_level = db.Column(db.String(10))  # HIGH/MEDIUM/LOW
    
    # Timestamp
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f'<TrustScore {self.score_before:.1f} → {self.score_after:.1f} | {self.change_reason}>'
    
    def to_dict(self):
        """Serialize trust score change for API responses."""
        return {
            'id': self.id,
            'score_before': round(self.score_before, 2),
            'score_after': round(self.score_after, 2),
            'score_delta': round(self.score_delta, 2),
            'reason': self.change_reason,
            'new_level': self.new_trust_level,
            'timestamp': self.timestamp.isoformat(),
            'factors': {
                'interaction_quality': round(self.interaction_quality, 2),
                'usage_consistency': round(self.usage_consistency, 2),
                'feature_diversity': round(self.feature_diversity, 2),
                'session_engagement': round(self.session_engagement, 2),
                'abuse_penalty': round(self.abuse_penalty, 2)
            }
        }


class LedgerBlock(db.Model):
    """
    Blockchain-inspired immutable audit log.
    
    Each block contains multiple events and is cryptographically
    linked to the previous block via hash chaining.
    
    This is a proof-of-concept implementation with:
    - SHA-256 hashing for integrity
    - Append-only structure
    - No distributed consensus (single-server)
    - No cryptocurrency
    """
    __tablename__ = 'ledger_blocks'
    
    id = db.Column(db.Integer, primary_key=True)
    block_index = db.Column(db.Integer, unique=True, nullable=False, index=True)
    
    # Block data
    events = db.Column(db.JSON, nullable=False)  # List of events in this block
    event_count = db.Column(db.Integer, nullable=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Hash chain
    previous_hash = db.Column(db.String(64))
    current_hash = db.Column(db.String(64), unique=True, nullable=False)
    
    # Relationships
    transactions = db.relationship('CreditTransaction', backref='ledger_block', lazy='dynamic')
    
    def __repr__(self):
        return f'<LedgerBlock #{self.block_index} | {self.event_count} events | Hash: {self.current_hash[:16]}...>'
    
    @staticmethod
    def calculate_hash(block_index, events, timestamp, previous_hash):
        """
        Calculate SHA-256 hash for a block.
        
        Hash includes:
        - Block index
        - All events (JSON serialized)
        - Timestamp
        - Previous block's hash
        
        This creates a cryptographic chain where altering any
        past block invalidates all subsequent blocks.
        """
        block_data = {
            'index': block_index,
            'events': events,
            'timestamp': timestamp.isoformat(),
            'previous_hash': previous_hash
        }
        block_string = json.dumps(block_data, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    @classmethod
    def create_block(cls, events):
        """
        Create a new block and link it to the chain.
        
        Args:
            events (list): List of event dictionaries to include
            
        Returns:
            LedgerBlock: The newly created block
        """
        # Get previous block
        last_block = cls.query.order_by(cls.block_index.desc()).first()
        
        if last_block:
            new_index = last_block.block_index + 1
            previous_hash = last_block.current_hash
        else:
            # Genesis block
            new_index = 0
            previous_hash = '0' * 64
        
        # Create new block
        timestamp = datetime.utcnow()
        current_hash = cls.calculate_hash(new_index, events, timestamp, previous_hash)
        
        new_block = cls(
            block_index=new_index,
            events=events,
            event_count=len(events),
            created_at=timestamp,
            previous_hash=previous_hash,
            current_hash=current_hash
        )
        
        db.session.add(new_block)
        db.session.commit()
        
        return new_block
    
    def verify_integrity(self):
        """
        Verify that this block's hash is correct.
        
        Returns:
            bool: True if hash is valid, False otherwise
        """
        calculated_hash = self.calculate_hash(
            self.block_index,
            self.events,
            self.created_at,
            self.previous_hash
        )
        return calculated_hash == self.current_hash
    
    @classmethod
    def verify_chain(cls):
        """
        Verify the entire blockchain's integrity.
        
        Checks:
        1. Each block's hash is valid
        2. Each block correctly links to previous block
        
        Returns:
            dict: Verification results with details
        """
        blocks = cls.query.order_by(cls.block_index).all()
        
        results = {
            'valid': True,
            'total_blocks': len(blocks),
            'invalid_blocks': [],
            'broken_links': []
        }
        
        for i, block in enumerate(blocks):
            # Verify hash
            if not block.verify_integrity():
                results['valid'] = False
                results['invalid_blocks'].append({
                    'index': block.block_index,
                    'reason': 'Hash mismatch'
                })
            
            # Verify link to previous block
            if i > 0:
                prev_block = blocks[i - 1]
                if block.previous_hash != prev_block.current_hash:
                    results['valid'] = False
                    results['broken_links'].append({
                        'index': block.block_index,
                        'expected': prev_block.current_hash,
                        'actual': block.previous_hash
                    })
        
        return results
    
    def to_dict(self):
        """Serialize block for API responses."""
        return {
            'block_index': self.block_index,
            'event_count': self.event_count,
            'events': self.events,
            'created_at': self.created_at.isoformat(),
            'previous_hash': self.previous_hash,
            'current_hash': self.current_hash
        }


# Helper function for creating database tables
def init_futc_db(app):
    """
    Initialize FUTC database tables.
    
    Call this from your app initialization:
    >>> from models.futc_models import init_futc_db
    >>> init_futc_db(app)
    """
    db.init_app(app)
    with app.app_context():
        db.create_all()
        print("✅ FUTC database tables created successfully")

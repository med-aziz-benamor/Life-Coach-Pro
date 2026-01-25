"""
FUTC Agent Monitoring Routes
Real-time dashboard for multi-agent system
"""

from flask import Blueprint, jsonify, render_template, request
from backend.database import db
from backend.futc.models import AnonymousUser, CreditTransaction, TrustScore, LedgerBlock
from datetime import datetime, timedelta
from sqlalchemy import func, desc
import json

monitor_bp = Blueprint('monitor', __name__)


@monitor_bp.route('/agent-monitor')
def agent_monitor():
    """Render the agent monitoring dashboard"""
    return render_template('agent_monitor.html')


@monitor_bp.route('/api/futc/metrics')
def get_metrics():
    """Get system metrics for dashboard"""
    try:
        # Total users
        total_users = db.session.query(func.count(AnonymousUser.uuid)).scalar() or 0
        
        # Total transactions
        total_transactions = db.session.query(func.count(CreditTransaction.id)).scalar() or 0
        
        # Blocked users
        blocked_users = db.session.query(func.count(AnonymousUser.uuid)).filter(
            AnonymousUser.blocked == True
        ).scalar() or 0
        
        # Bot detections (users with abuse flags)
        bot_detections = db.session.query(func.count(AnonymousUser.uuid)).filter(
            AnonymousUser.abuse_flags > 0
        ).scalar() or 0
        
        return jsonify({
            'success': True,
            'total_users': total_users,
            'total_transactions': total_transactions,
            'blocked_users': blocked_users,
            'bot_detections': bot_detections
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@monitor_bp.route('/api/futc/events')
def get_events():
    """Get recent agent events from ledger"""
    try:
        limit = int(request.args.get('limit', 50))
        
        # Get recent ledger blocks
        blocks = LedgerBlock.query.order_by(desc(LedgerBlock.created_at)).limit(limit).all()
        
        events = []
        for block in blocks:
            event_data = json.loads(block.event_data) if isinstance(block.event_data, str) else block.event_data
            
            # Extract event information
            event = {
                'type': block.event_type,
                'timestamp': block.created_at.isoformat() if block.created_at else None,
                'description': generate_event_description(block.event_type, event_data),
                'data': event_data
            }
            events.append(event)
        
        return jsonify({
            'success': True,
            'events': events,
            'count': len(events)
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'events': []
        }), 500


@monitor_bp.route('/api/futc/user/<user_uuid>/timeline')
def get_user_timeline(user_uuid):
    """Get complete timeline for a specific user"""
    try:
        # Get user
        user = AnonymousUser.query.filter_by(uuid=user_uuid).first()
        if not user:
            return jsonify({'success': False, 'error': 'User not found'}), 404
        
        # Get all events for this user from ledger
        blocks = LedgerBlock.query.filter(
            LedgerBlock.event_data.like(f'%{user_uuid}%')
        ).order_by(LedgerBlock.created_at.desc()).all()
        
        timeline = []
        for block in blocks:
            event_data = json.loads(block.event_data) if isinstance(block.event_data, str) else block.event_data
            timeline.append({
                'type': block.event_type,
                'timestamp': block.created_at.isoformat(),
                'description': generate_event_description(block.event_type, event_data),
                'data': event_data
            })
        
        # Get user stats
        stats = {
            'credits': user.credits,
            'trust_score': user.trust_score,
            'abuse_flags': user.abuse_flags,
            'blocked': user.blocked,
            'total_transactions': db.session.query(func.count(CreditTransaction.id)).filter_by(
                user_uuid=user_uuid
            ).scalar() or 0
        }
        
        return jsonify({
            'success': True,
            'user': {
                'uuid': user.uuid,
                'fingerprint': user.fingerprint_hash[:16] + '...' if user.fingerprint_hash else None,
                'created_at': user.created_at.isoformat() if user.created_at else None
            },
            'stats': stats,
            'timeline': timeline
        }), 200
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


def generate_event_description(event_type, event_data):
    """Generate human-readable event descriptions"""
    
    descriptions = {
        'NewUserCreated': f"New user created with {event_data.get('initial_credits', 50)} initial credits",
        'ReturningUserTrusted': f"Returning user recognized (Trust: {event_data.get('trust_score', 'N/A')})",
        'ReturningUserWithFlags': f"Returning user with {event_data.get('abuse_flags', 0)} abuse flags",
        'CreditsConsumed': f"Consumed {event_data.get('credits_consumed', 0)} credits (Feature: {event_data.get('feature_name', 'unknown')})",
        'TrustUpdated': f"Trust score changed by {event_data.get('score_change', 0)} (Reason: {event_data.get('reason', 'N/A')})",
        'AbuseDetected': f"Abuse detected: {event_data.get('abuse_type', 'unknown')} (Suspicion: {event_data.get('suspicion_score', 'N/A')} points)",
        'UserBlocked': f"User blocked after {event_data.get('total_flags', 0)} abuse flags",
        'BotDetected': f"Bot behavior detected (Suspicion: {event_data.get('suspicion_score', 'N/A')} points)"
    }
    
    return descriptions.get(event_type, f"Event: {event_type}")

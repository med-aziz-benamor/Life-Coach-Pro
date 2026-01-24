"""
Authentication routes for user registration, login, logout
"""

from flask import Blueprint, request, jsonify, session
from datetime import datetime
from backend.database import db, User, UserProfile
from backend.auth import create_token, validate_password, validate_email, login_required, get_current_user

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['email', 'username', 'password']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        email = data['email'].lower().strip()
        username = data['username'].strip()
        password = data['password']
        
        # Validate email
        valid_email, email_msg = validate_email(email)
        if not valid_email:
            return jsonify({'error': email_msg}), 400
        
        # Validate password
        valid_password, password_msg = validate_password(password)
        if not valid_password:
            return jsonify({'error': password_msg}), 400
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already registered'}), 400
        
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already taken'}), 400
        
        # Create new user
        user = User(
            email=email,
            username=username
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Create profile with registration data
        profile = UserProfile(
            user_id=user.id,
            age=data.get('age'),
            gender=data.get('gender'),
            height=data.get('height'),
            weight=data.get('weight'),
            activity_level=data.get('activity_level'),
            goal=data.get('goal')
        )
        db.session.add(profile)
        db.session.commit()
        
        # Create session
        session['user_id'] = user.id
        session['username'] = user.username
        session['email'] = user.email
        
        # Create JWT token
        token = create_token(user.id, user.username)
        
        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'user': user.to_dict(),
            'token': token
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Registration failed: {str(e)}'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login user"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if 'email' not in data or 'password' not in data:
            return jsonify({'error': 'Email and password are required'}), 400
        
        email = data['email'].lower().strip()
        password = data['password']
        
        # Find user
        user = User.query.filter_by(email=email).first()
        
        if not user or not user.check_password(password):
            return jsonify({'error': 'Invalid email or password'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'Account is deactivated'}), 403
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # Create session
        session['user_id'] = user.id
        session['username'] = user.username
        session['email'] = user.email
        
        # Create JWT token
        token = create_token(user.id, user.username)
        
        # Get user profile
        profile = UserProfile.query.filter_by(user_id=user.id).first()
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'user': user.to_dict(),
            'profile': profile.to_dict() if profile else None,
            'token': token
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Login failed: {str(e)}'}), 500


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Logout user"""
    try:
        # Clear session
        session.clear()
        
        return jsonify({
            'success': True,
            'message': 'Logout successful'
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Logout failed: {str(e)}'}), 500


@auth_bp.route('/check', methods=['GET'])
def check_auth():
    """Check if user is authenticated"""
    user = get_current_user()
    
    if user:
        # Get full user data
        user_obj = User.query.get(user['user_id'])
        profile = UserProfile.query.filter_by(user_id=user['user_id']).first()
        
        return jsonify({
            'authenticated': True,
            'user': user_obj.to_dict() if user_obj else user,
            'profile': profile.to_dict() if profile else None
        }), 200
    
    return jsonify({
        'authenticated': False
    }), 200


@auth_bp.route('/profile', methods=['GET', 'PUT'])
@login_required
def user_profile():
    """Get or update user profile"""
    user = get_current_user()
    
    if request.method == 'GET':
        # Get profile
        profile = UserProfile.query.filter_by(user_id=user['user_id']).first()
        user_obj = User.query.get(user['user_id'])
        
        if not profile:
            return jsonify({'error': 'Profile not found'}), 404
        
        return jsonify({
            'success': True,
            'user': user_obj.to_dict() if user_obj else user,
            'profile': profile.to_dict()
        }), 200
    
    elif request.method == 'PUT':
        # Update profile
        try:
            data = request.get_json()
            profile = UserProfile.query.filter_by(user_id=user['user_id']).first()
            
            if not profile:
                profile = UserProfile(user_id=user['user_id'])
                db.session.add(profile)
            
            # Update fields
            updatable_fields = [
                'age', 'gender', 'height', 'weight', 'activity_level',
                'goal', 'target_weight', 'diet_type', 'allergies',
                'daily_calories', 'daily_protein', 'daily_carbs', 'daily_fat',
                'diabetes_risk', 'bmi'
            ]
            
            for field in updatable_fields:
                if field in data:
                    setattr(profile, field, data[field])
            
            profile.updated_at = datetime.utcnow()
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Profile updated successfully',
                'profile': profile.to_dict()
            }), 200
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Profile update failed: {str(e)}'}), 500


@auth_bp.route('/change-password', methods=['POST'])
@login_required
def change_password():
    """Change user password"""
    try:
        data = request.get_json()
        user = get_current_user()
        
        if 'current_password' not in data or 'new_password' not in data:
            return jsonify({'error': 'Current password and new password are required'}), 400
        
        user_obj = User.query.get(user['user_id'])
        
        # Verify current password
        if not user_obj.check_password(data['current_password']):
            return jsonify({'error': 'Current password is incorrect'}), 401
        
        # Validate new password
        valid, msg = validate_password(data['new_password'])
        if not valid:
            return jsonify({'error': msg}), 400
        
        # Update password
        user_obj.set_password(data['new_password'])
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Password changed successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Password change failed: {str(e)}'}), 500

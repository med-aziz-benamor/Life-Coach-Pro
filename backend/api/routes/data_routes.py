"""
Data persistence routes for nutrition, workout, health tracking
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, date, timedelta
from sqlalchemy import func
from backend.database import db, NutritionHistory, WorkoutHistory, HealthCheck, FoodScan, ChatHistory
from backend.auth import login_required, get_current_user
import json

data_bp = Blueprint('data', __name__, url_prefix='/api/data')


# ==================== NUTRITION HISTORY ====================

@data_bp.route('/nutrition', methods=['GET', 'POST'])
@login_required
def nutrition_history():
    """Get or save nutrition history"""
    user = get_current_user()
    
    if request.method == 'GET':
        # Get nutrition history with optional date filtering
        days = request.args.get('days', 30, type=int)
        start_date = date.today() - timedelta(days=days)
        
        history = NutritionHistory.query.filter(
            NutritionHistory.user_id == user['user_id'],
            NutritionHistory.date >= start_date
        ).order_by(NutritionHistory.date.desc()).all()
        
        return jsonify({
            'success': True,
            'data': [entry.to_dict() for entry in history],
            'count': len(history)
        }), 200
    
    elif request.method == 'POST':
        # Save new nutrition entry
        try:
            data_input = request.get_json()
            
            entry = NutritionHistory(
                user_id=user['user_id'],
                date=datetime.strptime(data_input.get('date', str(date.today())), '%Y-%m-%d').date(),
                calories=data_input.get('calories'),
                protein=data_input.get('protein'),
                carbs=data_input.get('carbs'),
                fat=data_input.get('fat'),
                meal_type=data_input.get('meal_type'),
                meal_description=data_input.get('meal_description'),
                cluster_id=data_input.get('cluster_id')
            )
            
            db.session.add(entry)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Nutrition entry saved',
                'data': entry.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Failed to save nutrition entry: {str(e)}'}), 500


@data_bp.route('/nutrition/<int:entry_id>', methods=['PUT', 'DELETE'])
@login_required
def nutrition_entry(entry_id):
    """Update or delete nutrition entry"""
    user = get_current_user()
    
    entry = NutritionHistory.query.filter_by(
        id=entry_id,
        user_id=user['user_id']
    ).first()
    
    if not entry:
        return jsonify({'error': 'Entry not found'}), 404
    
    if request.method == 'PUT':
        try:
            data_input = request.get_json()
            
            updatable_fields = ['calories', 'protein', 'carbs', 'fat', 'meal_type', 'meal_description']
            for field in updatable_fields:
                if field in data_input:
                    setattr(entry, field, data_input[field])
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Entry updated',
                'data': entry.to_dict()
            }), 200
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Update failed: {str(e)}'}), 500
    
    elif request.method == 'DELETE':
        try:
            db.session.delete(entry)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Entry deleted'
            }), 200
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Delete failed: {str(e)}'}), 500


@data_bp.route('/nutrition/stats', methods=['GET'])
@login_required
def nutrition_stats():
    """Get nutrition statistics and aggregates"""
    user = get_current_user()
    days = request.args.get('days', 30, type=int)
    start_date = date.today() - timedelta(days=days)
    
    # Get aggregate stats
    stats = db.session.query(
        func.avg(NutritionHistory.calories).label('avg_calories'),
        func.avg(NutritionHistory.protein).label('avg_protein'),
        func.avg(NutritionHistory.carbs).label('avg_carbs'),
        func.avg(NutritionHistory.fat).label('avg_fat'),
        func.count(NutritionHistory.id).label('total_entries')
    ).filter(
        NutritionHistory.user_id == user['user_id'],
        NutritionHistory.date >= start_date
    ).first()
    
    # Get daily totals
    daily_totals = db.session.query(
        NutritionHistory.date,
        func.sum(NutritionHistory.calories).label('total_calories'),
        func.sum(NutritionHistory.protein).label('total_protein'),
        func.sum(NutritionHistory.carbs).label('total_carbs'),
        func.sum(NutritionHistory.fat).label('total_fat')
    ).filter(
        NutritionHistory.user_id == user['user_id'],
        NutritionHistory.date >= start_date
    ).group_by(NutritionHistory.date).order_by(NutritionHistory.date.desc()).all()
    
    return jsonify({
        'success': True,
        'stats': {
            'avg_calories': round(stats.avg_calories, 2) if stats.avg_calories else 0,
            'avg_protein': round(stats.avg_protein, 2) if stats.avg_protein else 0,
            'avg_carbs': round(stats.avg_carbs, 2) if stats.avg_carbs else 0,
            'avg_fat': round(stats.avg_fat, 2) if stats.avg_fat else 0,
            'total_entries': stats.total_entries
        },
        'daily_totals': [
            {
                'date': day.date.isoformat(),
                'calories': int(day.total_calories or 0),
                'protein': round(day.total_protein or 0, 2),
                'carbs': round(day.total_carbs or 0, 2),
                'fat': round(day.total_fat or 0, 2)
            }
            for day in daily_totals
        ]
    }), 200


# ==================== WORKOUT HISTORY ====================

@data_bp.route('/workout', methods=['GET', 'POST'])
@login_required
def workout_history():
    """Get or save workout history"""
    user = get_current_user()
    
    if request.method == 'GET':
        days = request.args.get('days', 30, type=int)
        start_date = date.today() - timedelta(days=days)
        
        history = WorkoutHistory.query.filter(
            WorkoutHistory.user_id == user['user_id'],
            WorkoutHistory.date >= start_date
        ).order_by(WorkoutHistory.date.desc()).all()
        
        return jsonify({
            'success': True,
            'data': [entry.to_dict() for entry in history],
            'count': len(history)
        }), 200
    
    elif request.method == 'POST':
        try:
            data_input = request.get_json()
            
            entry = WorkoutHistory(
                user_id=user['user_id'],
                date=datetime.strptime(data_input.get('date', str(date.today())), '%Y-%m-%d').date(),
                workout_type=data_input.get('workout_type'),
                duration_minutes=data_input.get('duration_minutes'),
                intensity=data_input.get('intensity'),
                calories_burned=data_input.get('calories_burned'),
                equipment_used=json.dumps(data_input.get('equipment_used', [])),
                predicted_duration=data_input.get('predicted_duration'),
                actual_duration=data_input.get('actual_duration'),
                notes=data_input.get('notes')
            )
            
            db.session.add(entry)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Workout entry saved',
                'data': entry.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Failed to save workout: {str(e)}'}), 500


@data_bp.route('/workout/stats', methods=['GET'])
@login_required
def workout_stats():
    """Get workout statistics"""
    user = get_current_user()
    days = request.args.get('days', 30, type=int)
    start_date = date.today() - timedelta(days=days)
    
    stats = db.session.query(
        func.count(WorkoutHistory.id).label('total_workouts'),
        func.sum(WorkoutHistory.duration_minutes).label('total_minutes'),
        func.avg(WorkoutHistory.duration_minutes).label('avg_duration'),
        func.sum(WorkoutHistory.calories_burned).label('total_calories')
    ).filter(
        WorkoutHistory.user_id == user['user_id'],
        WorkoutHistory.date >= start_date
    ).first()
    
    # Get workout frequency by day
    daily_workouts = db.session.query(
        WorkoutHistory.date,
        func.count(WorkoutHistory.id).label('workout_count'),
        func.sum(WorkoutHistory.duration_minutes).label('total_duration')
    ).filter(
        WorkoutHistory.user_id == user['user_id'],
        WorkoutHistory.date >= start_date
    ).group_by(WorkoutHistory.date).order_by(WorkoutHistory.date.desc()).all()
    
    return jsonify({
        'success': True,
        'stats': {
            'total_workouts': stats.total_workouts or 0,
            'total_minutes': int(stats.total_minutes or 0),
            'avg_duration': round(stats.avg_duration or 0, 2),
            'total_calories': int(stats.total_calories or 0)
        },
        'daily_workouts': [
            {
                'date': day.date.isoformat(),
                'workout_count': day.workout_count,
                'total_duration': int(day.total_duration or 0)
            }
            for day in daily_workouts
        ]
    }), 200


# ==================== HEALTH CHECKS ====================

@data_bp.route('/health-check', methods=['GET', 'POST'])
@login_required
def health_checks():
    """Get or save health check results"""
    user = get_current_user()
    
    if request.method == 'GET':
        check_type = request.args.get('type')
        
        query = HealthCheck.query.filter_by(user_id=user['user_id'])
        
        if check_type:
            query = query.filter_by(check_type=check_type)
        
        checks = query.order_by(HealthCheck.date.desc()).limit(10).all()
        
        return jsonify({
            'success': True,
            'data': [check.to_dict() for check in checks],
            'count': len(checks)
        }), 200
    
    elif request.method == 'POST':
        try:
            data_input = request.get_json()
            
            check = HealthCheck(
                user_id=user['user_id'],
                check_type=data_input.get('check_type'),
                date=datetime.strptime(data_input.get('date', str(date.today())), '%Y-%m-%d').date(),
                health_score=data_input.get('health_score'),
                risk_level=data_input.get('risk_level'),
                metrics=json.dumps(data_input.get('metrics', {})),
                recommendations=json.dumps(data_input.get('recommendations', [])),
                anomalies_detected=data_input.get('anomalies_detected', False),
                anomaly_details=json.dumps(data_input.get('anomaly_details', {}))
            )
            
            db.session.add(check)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Health check saved',
                'data': check.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Failed to save health check: {str(e)}'}), 500


# ==================== FOOD SCANS ====================

@data_bp.route('/food-scan', methods=['GET', 'POST'])
@login_required
def food_scans():
    """Get or save food scan results"""
    user = get_current_user()
    
    if request.method == 'GET':
        days = request.args.get('days', 30, type=int)
        start_date = date.today() - timedelta(days=days)
        
        scans = FoodScan.query.filter(
            FoodScan.user_id == user['user_id'],
            FoodScan.date >= start_date
        ).order_by(FoodScan.date.desc()).all()
        
        return jsonify({
            'success': True,
            'data': [scan.to_dict() for scan in scans],
            'count': len(scans)
        }), 200
    
    elif request.method == 'POST':
        try:
            data_input = request.get_json()
            
            scan = FoodScan(
                user_id=user['user_id'],
                date=date.today(),
                image_path=data_input.get('image_path'),
                predicted_food=data_input.get('predicted_food'),
                confidence=data_input.get('confidence'),
                calories=data_input.get('calories'),
                protein=data_input.get('protein'),
                carbs=data_input.get('carbs'),
                fat=data_input.get('fat'),
                alternatives=json.dumps(data_input.get('alternatives', []))
            )
            
            db.session.add(scan)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Food scan saved',
                'data': scan.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Failed to save food scan: {str(e)}'}), 500


# ==================== CHAT HISTORY ====================

@data_bp.route('/chat', methods=['GET', 'POST'])
@login_required
def chat_history():
    """Get or save chat history"""
    user = get_current_user()
    
    if request.method == 'GET':
        session_id = request.args.get('session_id')
        limit = request.args.get('limit', 50, type=int)
        
        query = ChatHistory.query.filter_by(user_id=user['user_id'])
        
        if session_id:
            query = query.filter_by(session_id=session_id)
        
        chats = query.order_by(ChatHistory.created_at.desc()).limit(limit).all()
        
        return jsonify({
            'success': True,
            'data': [chat.to_dict() for chat in reversed(chats)],
            'count': len(chats)
        }), 200
    
    elif request.method == 'POST':
        try:
            data_input = request.get_json()
            
            chat = ChatHistory(
                user_id=user['user_id'],
                user_message=data_input.get('user_message'),
                bot_response=data_input.get('bot_response'),
                session_id=data_input.get('session_id')
            )
            
            db.session.add(chat)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'Chat saved',
                'data': chat.to_dict()
            }), 201
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Failed to save chat: {str(e)}'}), 500


# ==================== DASHBOARD DATA ====================

@data_bp.route('/dashboard', methods=['GET'])
@login_required
def dashboard_data():
    """Get comprehensive dashboard data"""
    user = get_current_user()
    days = request.args.get('days', 7, type=int)
    start_date = date.today() - timedelta(days=days)
    
    # Today's nutrition
    today_nutrition = db.session.query(
        func.sum(NutritionHistory.calories).label('calories'),
        func.sum(NutritionHistory.protein).label('protein'),
        func.sum(NutritionHistory.carbs).label('carbs'),
        func.sum(NutritionHistory.fat).label('fat')
    ).filter(
        NutritionHistory.user_id == user['user_id'],
        NutritionHistory.date == date.today()
    ).first()
    
    # Today's workout
    today_workout = db.session.query(
        func.sum(WorkoutHistory.duration_minutes).label('duration'),
        func.sum(WorkoutHistory.calories_burned).label('calories')
    ).filter(
        WorkoutHistory.user_id == user['user_id'],
        WorkoutHistory.date == date.today()
    ).first()
    
    # Weekly stats
    weekly_nutrition = NutritionHistory.query.filter(
        NutritionHistory.user_id == user['user_id'],
        NutritionHistory.date >= start_date
    ).count()
    
    weekly_workouts = WorkoutHistory.query.filter(
        WorkoutHistory.user_id == user['user_id'],
        WorkoutHistory.date >= start_date
    ).count()
    
    # Latest health check
    latest_health = HealthCheck.query.filter_by(
        user_id=user['user_id']
    ).order_by(HealthCheck.date.desc()).first()
    
    # Streak calculation
    streak = calculate_streak(user['user_id'])
    
    return jsonify({
        'success': True,
        'today': {
            'nutrition': {
                'calories': int(today_nutrition.calories or 0),
                'protein': round(today_nutrition.protein or 0, 2),
                'carbs': round(today_nutrition.carbs or 0, 2),
                'fat': round(today_nutrition.fat or 0, 2)
            },
            'workout': {
                'duration': int(today_workout.duration or 0),
                'calories_burned': int(today_workout.calories or 0)
            }
        },
        'weekly': {
            'nutrition_entries': weekly_nutrition,
            'workouts': weekly_workouts,
            'streak': streak
        },
        'health': latest_health.to_dict() if latest_health else None
    }), 200


def calculate_streak(user_id):
    """Calculate consecutive days of activity"""
    current_date = date.today()
    streak = 0
    
    while True:
        # Check if user has any activity on this date
        activity = db.session.query(
            func.count(NutritionHistory.id)
        ).filter(
            NutritionHistory.user_id == user_id,
            NutritionHistory.date == current_date
        ).scalar()
        
        if activity > 0:
            streak += 1
            current_date -= timedelta(days=1)
        else:
            break
    
    return streak

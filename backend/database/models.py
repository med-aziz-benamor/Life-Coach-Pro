"""
Database Models for Life Coach Pro
SQLAlchemy ORM models for user management and data persistence
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    """User authentication and profile model"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    profile = db.relationship('UserProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    nutrition_history = db.relationship('NutritionHistory', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    workout_history = db.relationship('WorkoutHistory', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    health_checks = db.relationship('HealthCheck', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    food_scans = db.relationship('FoodScan', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set user password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify user password"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'email': self.email,
            'username': self.username,
            'created_at': self.created_at.isoformat(),
            'last_login': self.last_login.isoformat(),
            'is_active': self.is_active
        }
    
    def __repr__(self):
        return f'<User {self.username}>'


class UserProfile(db.Model):
    """User profile with health and fitness data"""
    __tablename__ = 'user_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    
    # Basic Info
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))  # Male, Female, Other
    height = db.Column(db.Float)  # cm
    weight = db.Column(db.Float)  # kg
    
    # Activity & Goals
    activity_level = db.Column(db.String(20))  # Sedentary, Light, Moderate, Active, Very Active
    goal = db.Column(db.String(50))  # weight_loss, muscle_gain, maintenance, health
    target_weight = db.Column(db.Float)  # kg
    
    # Preferences
    diet_type = db.Column(db.String(20))  # standard, vegetarian, vegan, keto
    allergies = db.Column(db.Text)  # JSON string of allergies
    
    # Health Data
    diabetes_risk = db.Column(db.String(20))  # low, medium, high
    bmi = db.Column(db.Float)
    
    # Calculated Targets
    daily_calories = db.Column(db.Integer)
    daily_protein = db.Column(db.Float)
    daily_carbs = db.Column(db.Float)
    daily_fat = db.Column(db.Float)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert profile to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'age': self.age,
            'gender': self.gender,
            'height': self.height,
            'weight': self.weight,
            'activity_level': self.activity_level,
            'goal': self.goal,
            'target_weight': self.target_weight,
            'diet_type': self.diet_type,
            'diabetes_risk': self.diabetes_risk,
            'bmi': self.bmi,
            'daily_calories': self.daily_calories,
            'daily_protein': self.daily_protein,
            'daily_carbs': self.daily_carbs,
            'daily_fat': self.daily_fat,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<UserProfile user_id={self.user_id}>'


class NutritionHistory(db.Model):
    """Track daily nutrition calculations and meal logs"""
    __tablename__ = 'nutrition_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    
    # Nutrition Data
    calories = db.Column(db.Integer)
    protein = db.Column(db.Float)
    carbs = db.Column(db.Float)
    fat = db.Column(db.Float)
    
    # Meal Details (optional)
    meal_type = db.Column(db.String(20))  # breakfast, lunch, dinner, snack
    meal_description = db.Column(db.Text)
    
    # Cluster Assignment
    cluster_id = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'calories': self.calories,
            'protein': self.protein,
            'carbs': self.carbs,
            'fat': self.fat,
            'meal_type': self.meal_type,
            'meal_description': self.meal_description,
            'cluster_id': self.cluster_id,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<NutritionHistory user_id={self.user_id} date={self.date}>'


class WorkoutHistory(db.Model):
    """Track workout duration predictions and actual workouts"""
    __tablename__ = 'workout_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    
    # Workout Data
    workout_type = db.Column(db.String(50))  # cardio, strength, mixed
    duration_minutes = db.Column(db.Integer)
    intensity = db.Column(db.String(20))  # low, moderate, high
    calories_burned = db.Column(db.Integer)
    
    # Equipment Used
    equipment_used = db.Column(db.Text)  # JSON string
    
    # Prediction vs Actual
    predicted_duration = db.Column(db.Integer)
    actual_duration = db.Column(db.Integer)
    
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'workout_type': self.workout_type,
            'duration_minutes': self.duration_minutes,
            'intensity': self.intensity,
            'calories_burned': self.calories_burned,
            'equipment_used': self.equipment_used,
            'predicted_duration': self.predicted_duration,
            'actual_duration': self.actual_duration,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<WorkoutHistory user_id={self.user_id} date={self.date}>'


class HealthCheck(db.Model):
    """Track health assessments (diabetes, anomaly detection)"""
    __tablename__ = 'health_checks'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    check_type = db.Column(db.String(30))  # diabetes, anomaly, general
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    
    # Health Metrics
    health_score = db.Column(db.Float)
    risk_level = db.Column(db.String(20))  # low, medium, high, critical
    
    # Detailed Results (JSON)
    metrics = db.Column(db.Text)  # JSON string of all metrics
    recommendations = db.Column(db.Text)  # JSON string of recommendations
    
    # Anomaly Detection
    anomalies_detected = db.Column(db.Boolean, default=False)
    anomaly_details = db.Column(db.Text)  # JSON string
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'check_type': self.check_type,
            'date': self.date.isoformat(),
            'health_score': self.health_score,
            'risk_level': self.risk_level,
            'anomalies_detected': self.anomalies_detected,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<HealthCheck user_id={self.user_id} type={self.check_type}>'


class FoodScan(db.Model):
    """Track food scanner results"""
    __tablename__ = 'food_scans'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow, index=True)
    
    # Scan Data
    image_path = db.Column(db.String(255))
    predicted_food = db.Column(db.String(100))
    confidence = db.Column(db.Float)
    
    # Nutrition from scan
    calories = db.Column(db.Integer)
    protein = db.Column(db.Float)
    carbs = db.Column(db.Float)
    fat = db.Column(db.Float)
    
    # Alternative predictions (JSON)
    alternatives = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat(),
            'predicted_food': self.predicted_food,
            'confidence': self.confidence,
            'calories': self.calories,
            'protein': self.protein,
            'carbs': self.carbs,
            'fat': self.fat,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<FoodScan user_id={self.user_id} food={self.predicted_food}>'


class ChatHistory(db.Model):
    """Track AI coach chat conversations"""
    __tablename__ = 'chat_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    # Chat Data
    user_message = db.Column(db.Text, nullable=False)
    bot_response = db.Column(db.Text, nullable=False)
    
    # Metadata
    session_id = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_message': self.user_message,
            'bot_response': self.bot_response,
            'created_at': self.created_at.isoformat()
        }
    
    def __repr__(self):
        return f'<ChatHistory user_id={self.user_id}>'


# Helper function to initialize database
def init_db(app):
    """Initialize database with app context"""
    db.init_app(app)
    with app.app_context():
        try:
            # Import FUTC models to register them with SQLAlchemy
            from backend.futc.models import AnonymousUser, CreditTransaction, TrustScore, LedgerBlock

            db.create_all()
            print("✅ Database tables created successfully!")
            print("✅ FUTC tables: futc_anonymous_users, futc_credit_transactions, futc_trust_scores, futc_ledger_blocks")
        except Exception as e:
            # Tables may already exist from another worker - this is OK
            print(f"⚠️  Database initialization: {e}")
            pass

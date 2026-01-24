"""
Configuration management for AI Fitness Coach Platform
Loads environment variables and provides configuration classes
"""

import os
from datetime import timedelta
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Base configuration class"""
    
    # Application Settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    PORT = int(os.getenv('PORT', 5001))
    
    # Database Configuration
    DATABASE_URL = os.getenv('DATABASE_URL', f'sqlite:///{BASE_DIR}/backend/database/fitness_coach.db')
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # JWT Configuration
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-secret-key-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 3600)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(seconds=int(os.getenv('JWT_REFRESH_TOKEN_EXPIRES', 2592000)))
    JWT_TOKEN_LOCATION = ['headers']
    JWT_HEADER_NAME = 'Authorization'
    JWT_HEADER_TYPE = 'Bearer'
    
    # API Keys
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
    HUGGINGFACE_API_KEY = os.getenv('HUGGINGFACE_API_KEY', '')
    
    # Model Paths
    MODEL_BASE_PATH = os.getenv('MODEL_BASE_PATH', str(BASE_DIR / 'data' / 'models'))
    ANOMALY_MODEL_PATH = os.getenv('ANOMALY_MODEL_PATH', str(BASE_DIR / 'data' / 'models' / 'anomaly_detector.pkl'))
    RECOMMENDER_MODEL_PATH = os.getenv('RECOMMENDER_MODEL_PATH', str(BASE_DIR / 'data' / 'models' / 'exercise_recommender.pkl'))
    IMAGE_MODEL_PATH = os.getenv('IMAGE_MODEL_PATH', str(BASE_DIR / 'data' / 'models' / 'image_recognition_model.h5'))
    
    # CORS Settings
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000,http://localhost:5001').split(',')
    
    # Rate Limiting
    RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'True').lower() == 'true'
    RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 60))
    RATE_LIMIT_PER_HOUR = int(os.getenv('RATE_LIMIT_PER_HOUR', 1000))
    
    # File Upload Settings
    MAX_UPLOAD_SIZE = int(os.getenv('MAX_UPLOAD_SIZE', 10485760))  # 10MB
    ALLOWED_EXTENSIONS = set(os.getenv('ALLOWED_EXTENSIONS', 'jpg,jpeg,png,gif').split(','))
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', str(BASE_DIR / 'uploads'))
    
    # Email Configuration
    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'True').lower() == 'true'
    MAIL_USERNAME = os.getenv('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER', 'noreply@fitnesscoach.com')
    
    # Redis Configuration
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', str(BASE_DIR / 'logs' / 'app.log'))
    LOG_MAX_BYTES = int(os.getenv('LOG_MAX_BYTES', 10485760))  # 10MB
    LOG_BACKUP_COUNT = int(os.getenv('LOG_BACKUP_COUNT', 5))
    
    # Security Settings
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'True').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = os.getenv('SESSION_COOKIE_HTTPONLY', 'True').lower() == 'true'
    SESSION_COOKIE_SAMESITE = os.getenv('SESSION_COOKIE_SAMESITE', 'Lax')
    PERMANENT_SESSION_LIFETIME = timedelta(seconds=int(os.getenv('PERMANENT_SESSION_LIFETIME', 86400)))
    
    # Feature Flags
    ENABLE_CHAT = os.getenv('ENABLE_CHAT', 'True').lower() == 'true'
    ENABLE_SCANNER = os.getenv('ENABLE_SCANNER', 'True').lower() == 'true'
    ENABLE_HEALTH_CHECK = os.getenv('ENABLE_HEALTH_CHECK', 'True').lower() == 'true'
    ENABLE_WORKOUT_PLANNER = os.getenv('ENABLE_WORKOUT_PLANNER', 'True').lower() == 'true'
    ENABLE_NUTRITION_CALC = os.getenv('ENABLE_NUTRITION_CALC', 'True').lower() == 'true'
    ENABLE_DASHBOARD = os.getenv('ENABLE_DASHBOARD', 'True').lower() == 'true'
    
    # AI Model Configuration
    AI_MODEL_PROVIDER = os.getenv('AI_MODEL_PROVIDER', 'huggingface')
    AI_MODEL_NAME = os.getenv('AI_MODEL_NAME', 'mistralai/Mistral-7B-Instruct-v0.2')
    AI_MAX_TOKENS = int(os.getenv('AI_MAX_TOKENS', 500))
    AI_TEMPERATURE = float(os.getenv('AI_TEMPERATURE', 0.7))
    USE_RAG = os.getenv('USE_RAG', 'True').lower() == 'true'
    
    # Monitoring
    SENTRY_DSN = os.getenv('SENTRY_DSN', '')
    GOOGLE_ANALYTICS_ID = os.getenv('GOOGLE_ANALYTICS_ID', '')


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = True
    SESSION_COOKIE_SECURE = False


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SQLALCHEMY_ECHO = False
    SESSION_COOKIE_SECURE = True
    
    # Enforce stronger requirements in production
    @classmethod
    def validate(cls):
        """Validate production configuration"""
        errors = []
        
        if cls.SECRET_KEY == 'dev-secret-key-change-in-production':
            errors.append("SECRET_KEY must be changed in production")
        
        if cls.JWT_SECRET_KEY == 'jwt-secret-key-change-in-production':
            errors.append("JWT_SECRET_KEY must be changed in production")
        
        if 'sqlite' in cls.DATABASE_URL.lower():
            errors.append("SQLite should not be used in production. Use PostgreSQL.")
        
        if not cls.OPENAI_API_KEY and not cls.HUGGINGFACE_API_KEY:
            errors.append("At least one AI API key must be configured")
        
        if errors:
            raise ValueError(f"Production configuration errors: {', '.join(errors)}")


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    DEBUG = True
    DATABASE_URL = 'sqlite:///:memory:'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Get configuration based on FLASK_ENV"""
    env = os.getenv('FLASK_ENV', 'development')
    return config.get(env, config['default'])

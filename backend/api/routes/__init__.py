"""
API Routes Package
==================
Contains all Flask blueprint route definitions.

Available blueprints:
- auth_routes: Authentication endpoints (register, login, logout)
- data_routes: Data management endpoints (nutrition, workout, health checks)
- futc_routes: First-Use Trust Credits endpoints (FUTC system)
"""

__version__ = '1.0.0'

# Import blueprints for easy access
from backend.api.routes.auth_routes import auth_bp
from backend.api.routes.data_routes import data_bp
from backend.api.routes.futc_routes import futc_bp

__all__ = [
    'auth_bp',
    'data_bp',
    'futc_bp'
]

# Routes package
from app.routes.main import main_bp
from app.routes.auth import auth_bp
from app.routes.properties import properties_bp
from app.routes.sales import sales_bp
from app.routes.requests import requests_bp
from app.routes.admin import admin_bp

__all__ = [
    'main_bp',
    'auth_bp',
    'properties_bp',
    'sales_bp',
    'requests_bp',
    'admin_bp'
]

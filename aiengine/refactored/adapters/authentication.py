"""
Authentication and Authorization Utilities
"""

import logging
import hashlib
import secrets
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class AuthManager:
    """Simple authentication manager for services"""
    
    def __init__(self):
        self.api_keys = {}  # In production, use a secure key store
        self.sessions = {}
        logger.info("AuthManager initialized")
    
    def create_api_key(self, service_name: str, permissions: list = None) -> str:
        """Create API key for a service"""
        api_key = secrets.token_urlsafe(32)
        self.api_keys[api_key] = {
            'service_name': service_name,
            'permissions': permissions or ['read', 'write'],
            'created_at': datetime.now().isoformat()
        }
        logger.info(f"Created API key for service: {service_name}")
        return api_key
    
    def validate_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Validate API key"""
        return self.api_keys.get(api_key)
    
    def create_session(self, user_id: str, metadata: Dict[str, Any] = None) -> str:
        """Create session token"""
        session_token = secrets.token_urlsafe(32)
        self.sessions[session_token] = {
            'user_id': user_id,
            'created_at': datetime.now(),
            'expires_at': datetime.now() + timedelta(hours=24),
            'metadata': metadata or {}
        }
        return session_token
    
    def validate_session(self, session_token: str) -> Optional[Dict[str, Any]]:
        """Validate session token"""
        session = self.sessions.get(session_token)
        if session and session['expires_at'] > datetime.now():
            return session
        return None
    
    def hash_password(self, password: str) -> str:
        """Hash password"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password"""
        return self.hash_password(password) == hashed


def require_auth(func):
    """Decorator for requiring authentication"""
    def wrapper(*args, **kwargs):
        # In production, implement proper auth checking
        return func(*args, **kwargs)
    return wrapper

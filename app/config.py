"""MiniLMS Application Configuration"""
import os
import secrets
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Use environment secret key; generate a secure random one if missing in dev
    _env_secret = os.getenv('FLASK_SECRET_KEY')
    SECRET_KEY = _env_secret if _env_secret and _env_secret != 'replace_with_a_random_private_string' else secrets.token_hex(32)

    ENV = os.getenv('FLASK_ENV', 'development').lower()
    DB_HOST = os.getenv('DB_HOST', '127.0.0.1')
    DB_PORT = int(os.getenv('DB_PORT', 3306))
    DB_USER = os.getenv('DB_USER', 'root' if ENV != 'production' else '')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'minilms_db')
    TEST_DB_NAME = os.getenv('TEST_DB_NAME', 'minilms_test_db')
    PORT = int(os.getenv('PORT', 5000))

    # Demonstration mode security flag: must be explicitly true for 1-click viva switching
    DEMO_MODE = os.getenv('DEMO_MODE', 'false').lower() in ('true', '1', 'yes', 'on')
    DEMO_USER_PASSWORD = os.getenv('DEMO_USER_PASSWORD', '')

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 86400  # 24 hours

    @classmethod
    def validate_production_settings(cls):
        """Enforce safe configuration when running in production mode."""
        if getattr(cls, 'ENV', 'development') == 'production':
            if not cls.DB_USER or cls.DB_USER.lower() == 'root':
                raise RuntimeError("Unsafe production configuration: DB_USER must be a least-privilege non-root account.")
            if not cls.DB_PASSWORD:
                raise RuntimeError("Unsafe production configuration: DB_PASSWORD must be explicitly configured.")
            env_secret = os.getenv('FLASK_SECRET_KEY', '')
            if not env_secret or env_secret == 'replace_with_a_random_private_string':
                raise RuntimeError("Unsafe production configuration: FLASK_SECRET_KEY must be explicitly set.")
            if cls.DEMO_MODE:
                raise RuntimeError("Unsafe production configuration: DEMO_MODE cannot be enabled in production.")

class TestConfig(Config):
    TESTING = True
    ENV = 'testing'
    DB_NAME = os.getenv('TEST_DB_NAME', 'minilms_test_db')
    DEMO_MODE = False

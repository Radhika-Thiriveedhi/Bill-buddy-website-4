from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "billbuddy-dev-secret-key-change-in-prod")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'billbuddy.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # 8 MB upload limit
    UPLOAD_FOLDER = str(BASE_DIR / "uploads")
    PROFILE_PHOTOS_FOLDER = str(BASE_DIR / "uploads" / "profile_photos")
    RECEIPTS_FOLDER = str(BASE_DIR / "uploads" / "receipts")
    EXPORTS_REPORTS_FOLDER = str(BASE_DIR / "exports" / "reports")
    EXPORTS_STATEMENTS_FOLDER = str(BASE_DIR / "exports" / "statements")
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
    ALLOWED_RECEIPT_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "pdf"}
    DEFAULT_CURRENCY = "INR"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    AUTO_SEED_DEMO = False

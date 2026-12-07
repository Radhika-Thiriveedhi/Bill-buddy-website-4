import os
import sys
from pathlib import Path
import pytest

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from config import TestConfig
from extensions import db
from app.models import User


@pytest.fixture
def app():
    application = create_app(TestConfig)
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def users(app):
    u1 = User(name="Alice Rao", email="alice@test.com", role="member", default_currency="INR")
    u1.set_password("Pass@123")
    u2 = User(name="Bob Nair", email="bob@test.com", role="member", default_currency="INR")
    u2.set_password("Pass@123")
    u3 = User(name="Charlie Das", email="charlie@test.com", role="member", default_currency="INR")
    u3.set_password("Pass@123")
    admin = User(name="Admin User", email="admin@test.com", role="admin", default_currency="INR")
    admin.set_password("Admin@123")
    db.session.add_all([u1, u2, u3, admin])
    db.session.commit()
    return {"alice": u1, "bob": u2, "charlie": u3, "admin": admin}


def login_as(client, email: str, password: str = "Pass@123"):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )

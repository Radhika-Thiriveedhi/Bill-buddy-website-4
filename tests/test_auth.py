from app.models import User
from tests.conftest import login_as


def test_register_and_login_flow(client, app):
    res = client.post(
        "/register",
        data={
            "name": "Priya Menon",
            "email": "priya@example.com",
            "phone": "9876543210",
            "default_currency": "INR",
            "password": "secret123",
            "confirm_password": "secret123",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Overview" in res.data

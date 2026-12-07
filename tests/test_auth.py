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

    user = User.query.filter_by(email="priya@example.com").first()
    assert user is not None
    assert user.check_password("secret123")

    client.get("/logout", follow_redirects=True)
    bad = client.post("/login", data={"email": "priya@example.com", "password": "wrong"})
    assert bad.status_code == 401


def test_admin_route_access_control(client, users):
    login_as(client, "alice@test.com")
    res = client.get("/admin/")
    assert res.status_code == 403

    client.get("/logout", follow_redirects=True)
    login_as(client, "admin@test.com", "Admin@123")
    res_admin = client.get("/admin/")
    assert res_admin.status_code == 200
    assert b"Platform Admin Dashboard" in res_admin.data


def test_public_health_and_stats_endpoints(client, users):
    assert client.get("/about").status_code == 200
    h = client.get("/health")
    assert h.status_code == 200
    assert h.get_json() == {"status": "ok", "service": "BillBuddy"}

    s = client.get("/api/stats")
    assert s.status_code == 200
    assert s.get_json()["users"] >= 4


def test_admin_user_toggle_and_self_guard(client, users):
    login_as(client, "admin@test.com", "Admin@123")
    res_self = client.post(f"/admin/users/{users['admin'].id}/toggle", follow_redirects=True)
    assert b"cannot deactivate your own" in res_self.data
    assert users["admin"].is_active is True

    res_bob = client.post(f"/admin/users/{users['bob'].id}/toggle", follow_redirects=True)
    assert res_bob.status_code == 200
    assert users["bob"].is_active is False


def test_admin_role_change_and_invalid_role_guard(client, users):
    login_as(client, "admin@test.com", "Admin@123")
    res_self = client.post(f"/admin/users/{users['admin'].id}/role", data={"role": "member"}, follow_redirects=True)
    assert b"cannot change your own" in res_self.data

    res_bad = client.post(f"/admin/users/{users['charlie'].id}/role", data={"role": "superuser"}, follow_redirects=True)
    assert b"Invalid role" in res_bad.data

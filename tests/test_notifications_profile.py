from extensions import db
from app.models import Group, GroupMember, Notification
from app.services import create_notification, send_payment_reminder
from tests.conftest import login_as


def test_notifications_and_payment_reminder_flow(client, users):
    grp = Group(name="Weekend Villa", group_type="Friends Trip", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
    ])
    db.session.commit()

    send_payment_reminder(grp, users["alice"], users["bob"], 150000)
    create_notification(users["bob"].id, "Welcome", "Check your pending reminder", category="system", commit=True)

    login_as(client, "bob@test.com")
    res = client.get("/notifications/")
    assert res.status_code == 200
    assert b"Payment reminder from Alice Rao" in res.data

    unread = Notification.query.filter_by(user_id=users["bob"].id, is_read=False).count()
    assert unread == 2

    res_all = client.post("/notifications/read-all", follow_redirects=True)
    assert res_all.status_code == 200
    assert Notification.query.filter_by(user_id=users["bob"].id, is_read=False).count() == 0


def test_profile_update_and_password_change(client, users):
    login_as(client, "alice@test.com")
    res = client.post(
        "/profile/edit",
        data={
            "form_action": "profile",
            "name": "Alice Rao Updated",
            "phone": "+91 90000 12345",
            "bio": "Flatmate organizer",
            "default_currency": "USD",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Alice Rao Updated" in res.data

    res_pwd = client.post(
        "/settings",
        data={
            "form_action": "password",
            "current_password": "Pass@123",
            "new_password": "NewPass@456",
            "confirm_password": "NewPass@456",
        },
        follow_redirects=True,
    )
    assert res_pwd.status_code == 200
    assert users["alice"].check_password("NewPass@456")


def test_notifications_unread_count_api(client, users):
    assert client.get("/notifications/api/unread-count", follow_redirects=False).status_code == 302
    create_notification(users["bob"].id, "Split Alert", "New grocery bill added", category="expense", commit=True)

    login_as(client, "bob@test.com")
    res = client.get("/notifications/api/unread-count")
    assert res.status_code == 200
    assert res.get_json()["unread_count"] == 1


def test_forgot_password_resets_login_credentials(client, users):
    res = client.post("/forgot-password", data={
        "email": "charlie@test.com",
        "new_password": "ResetPass@999",
        "confirm_password": "ResetPass@999",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Password updated" in res.data
    assert users["charlie"].check_password("ResetPass@999")

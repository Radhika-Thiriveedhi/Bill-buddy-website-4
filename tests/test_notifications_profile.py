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

from extensions import db
from app.models import Group, GroupMember
from tests.conftest import login_as


def test_add_invite_and_remove_members(client, users):
    grp = Group(name="Office Team", group_type="Office Team", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"))
    db.session.commit()

    login_as(client, "alice@test.com")
    # Direct add Bob
    res = client.post(
        f"/groups/{grp.id}/invite",
        data={"email": "bob@test.com", "role": "member", "add_mode": "direct"},
        follow_redirects=True,
    )
    assert res.status_code == 200
    bob_gm = GroupMember.query.filter_by(group_id=grp.id, user_id=users["bob"].id).first()
    assert bob_gm is not None and bob_gm.status == "active"

    # Invite Charlie (needs accept)
    client.post(
        f"/groups/{grp.id}/invite",
        data={"email": "charlie@test.com", "role": "member", "add_mode": "invite"},
        follow_redirects=True,
    )
    charlie_gm = GroupMember.query.filter_by(group_id=grp.id, user_id=users["charlie"].id).first()
    assert charlie_gm.status == "invited"

    # Regular member Bob cannot invite others
    client.get("/logout", follow_redirects=True)
    login_as(client, "bob@test.com")
    assert client.get(f"/groups/{grp.id}/invite").status_code == 403

    # Charlie accepts invite
    client.get("/logout", follow_redirects=True)
    login_as(client, "charlie@test.com")
    client.post(f"/invitations/{charlie_gm.id}/accept", follow_redirects=True)
    db.session.refresh(charlie_gm)
    assert charlie_gm.status == "active"

    # Organizer removes Bob when settled
    client.get("/logout", follow_redirects=True)
    login_as(client, "alice@test.com")
    client.post(f"/groups/{grp.id}/members/{users['bob'].id}/remove", follow_redirects=True)
    db.session.refresh(bob_gm)
    assert bob_gm.status == "left"


def test_member_invite_duplicate_and_unknown_email_guards(client, users):
    grp = Group(name="Music Jam", group_type="Other", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"))
    db.session.commit()

    login_as(client, "alice@test.com")
    unknown = client.post(
        f"/groups/{grp.id}/invite",
        data={"email": "nobody@test.com", "role": "member", "add_mode": "direct"},
        follow_redirects=True,
    )
    assert b"No registered BillBuddy user" in unknown.data

    dup = client.post(
        f"/groups/{grp.id}/invite",
        data={"email": "alice@test.com", "role": "organizer", "add_mode": "direct"},
        follow_redirects=True,
    )
    assert b"already an active member" in dup.data

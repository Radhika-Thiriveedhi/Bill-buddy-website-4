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

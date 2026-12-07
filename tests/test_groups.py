from extensions import db
from app.models import Group, GroupMember
from tests.conftest import login_as


def test_create_edit_and_permission_for_group(client, users):
    login_as(client, "alice@test.com")
    res = client.post(
        "/groups/create",
        data={
            "name": "Roommates - Indiranagar",
            "group_type": "Roommates",
            "description": "Shared flat bills",
            "currency": "INR",
            "budget_limit": "20000.00",
            "simplify_debts": "y",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Roommates - Indiranagar" in res.data

    grp = Group.query.filter_by(name="Roommates - Indiranagar").first()
    assert grp is not None
    assert grp.budget_limit_paise == 2000000
    gm = GroupMember.query.filter_by(group_id=grp.id, user_id=users["alice"].id).first()
    assert gm.role == "organizer"

    # Non-member cannot view group
    client.get("/logout", follow_redirects=True)
    login_as(client, "bob@test.com")
    forbidden = client.get(f"/groups/{grp.id}")
    assert forbidden.status_code == 403


def test_group_balances_route_enforces_membership(client, users):
    grp = Group(name="Goa Retreat", group_type="Friends Trip", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"))
    db.session.commit()

    login_as(client, "bob@test.com")
    assert client.get(f"/balances/group/{grp.id}").status_code == 403

    client.get("/logout", follow_redirects=True)
    login_as(client, "alice@test.com")
    assert client.get(f"/balances/group/{grp.id}").status_code == 200


def test_groups_api_summary_and_visibility(client, users):
    grp = Group(name="Roadtrip", group_type="Friends Trip", currency="INR", created_by=users["alice"].id)
    arch = Group(name="Old Flat", group_type="Roommates", currency="INR", is_archived=True, created_by=users["alice"].id)
    db.session.add_all([grp, arch])
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=arch.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="invited"),
    ])
    db.session.commit()

    login_as(client, "alice@test.com")
    res = client.get("/groups/api/summary")
    assert res.status_code == 200
    data = res.get_json()
    assert data["active_count"] == 1
    assert data["archived_count"] == 1
    assert data["groups"][0]["name"] == "Roadtrip"

    client.get("/logout", follow_redirects=True)
    login_as(client, "bob@test.com")
    bob_data = client.get("/groups/api/summary").get_json()
    assert bob_data["invited_count"] == 1
    assert bob_data["active_count"] == 0


def test_group_archive_restore_and_custom_category_routes(client, users):
    from app.models import Category
    grp = Group(name="Study Club", group_type="Other", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"))
    db.session.commit()

    login_as(client, "alice@test.com")
    client.post(f"/groups/{grp.id}/categories", data={"name": "Books & Notes", "icon": "bi-receipt"}, follow_redirects=True)
    assert Category.query.filter_by(group_id=grp.id, name="Books & Notes").first() is not None

    client.post(f"/groups/{grp.id}/archive", follow_redirects=True)
    db.session.refresh(grp)
    assert grp.is_archived is True

    client.post(f"/groups/{grp.id}/archive", follow_redirects=True)
    db.session.refresh(grp)
    assert grp.is_archived is False

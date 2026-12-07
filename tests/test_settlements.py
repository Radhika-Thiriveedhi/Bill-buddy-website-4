from extensions import db
from app.models import Group, GroupMember
from app.services import compute_group_ledger, create_expense, record_settlement


def test_settlement_updates_outstanding_balances(app, users):
    grp = Group(name="Weekend", group_type="Weekend Shopping", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
    ])
    db.session.commit()

    create_expense(
        group=grp,
        actor=users["alice"],
        paid_by_id=users["alice"].id,
        title="Groceries",
        original_amount_paise=200000,
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[users["alice"].id, users["bob"].id],
    )

    assert compute_group_ledger(grp.id)["net_balances"][users["bob"].id] == -100000

    record_settlement(
        group=grp,
        actor=users["bob"],
        sender_id=users["bob"].id,
        receiver_id=users["alice"].id,
        amount_paise=100000,
        payment_method="upi",
        notes="Settled via UPI",
    )

    ledger = compute_group_ledger(grp.id)
    assert ledger["net_balances"][users["bob"].id] == 0
    assert ledger["net_balances"][users["alice"].id] == 0
    assert ledger["simplified_transfers"] == []


def test_settlements_page_list_and_filter(client, users):
    from tests.conftest import login_as
    grp = Group(name="Team Outing", group_type="Office Team", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"))
    db.session.commit()

    login_as(client, "alice@test.com")
    assert client.get("/settlements/").status_code == 200
    assert client.get(f"/settlements/?group_id={grp.id}").status_code == 200


def test_settlements_api_overview_and_guard(client, users):
    from tests.conftest import login_as
    grp = Group(name="Ski House", group_type="Friends Trip", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
    ])
    db.session.commit()

    create_expense(
        group=grp,
        actor=users["alice"],
        paid_by_id=users["alice"].id,
        title="Cabin Rental",
        original_amount_paise=400000,
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[users["alice"].id, users["bob"].id],
    )

    login_as(client, "bob@test.com")
    before = client.get(f"/settlements/api/overview?group_id={grp.id}").get_json()
    assert before["settlement_count"] == 0
    assert before["pending_transfer_count"] == 1

    record_settlement(grp, users["bob"], users["bob"].id, users["alice"].id, 200000, "bank")
    after = client.get(f"/settlements/api/overview?group_id={grp.id}").get_json()
    assert after["settlement_count"] == 1
    assert after["total_settled_paise"] == 200000
    assert after["pending_transfer_count"] == 0

    client.get("/logout", follow_redirects=True)
    login_as(client, "charlie@test.com")
    assert client.get(f"/settlements/api/overview?group_id={grp.id}").status_code == 403

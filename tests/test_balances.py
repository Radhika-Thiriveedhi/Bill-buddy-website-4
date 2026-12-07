from extensions import db
from app.models import Group, GroupMember
from app.services import compute_group_ledger, create_expense, simplify_debts


def test_balance_calculation_example(app, users):
    grp = Group(name="Trip", group_type="Friends Trip", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
        GroupMember(group_id=grp.id, user_id=users["charlie"].id, role="member", status="active"),
    ])
    db.session.commit()

    # Alice pays ₹3,000 for 3 people -> Bob owes Alice ₹1,000, Charlie owes Alice ₹1,000
    create_expense(
        group=grp,
        actor=users["alice"],
        paid_by_id=users["alice"].id,
        title="Dinner",
        original_amount_paise=300000,
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[users["alice"].id, users["bob"].id, users["charlie"].id],
    )

    ledger = compute_group_ledger(grp.id)
    assert ledger["net_balances"][users["alice"].id] == 200000
    assert ledger["net_balances"][users["bob"].id] == -100000
    assert ledger["net_balances"][users["charlie"].id] == -100000
    assert len(ledger["simplified_transfers"]) == 2


def test_circular_debt_simplifies_to_zero_transfers(app, users):
    grp = Group(name="Cycle", group_type="Other", currency="INR", simplify_debts=True, created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
        GroupMember(group_id=grp.id, user_id=users["charlie"].id, role="member", status="active"),
    ])
    db.session.commit()

    # A pays 1000 split with B (B owes A 500)
    create_expense(grp, users["alice"], users["alice"].id, "T1", 100000, "INR", "1", "equal", [users["alice"].id, users["bob"].id])
    # B pays 1000 split with C (C owes B 500)
    create_expense(grp, users["bob"], users["bob"].id, "T2", 100000, "INR", "1", "equal", [users["bob"].id, users["charlie"].id])
    # C pays 1000 split with A (A owes C 500)
    create_expense(grp, users["charlie"], users["charlie"].id, "T3", 100000, "INR", "1", "equal", [users["charlie"].id, users["alice"].id])

    ledger = compute_group_ledger(grp.id)
    assert ledger["net_balances"][users["alice"].id] == 0
    assert ledger["net_balances"][users["bob"].id] == 0
    assert ledger["net_balances"][users["charlie"].id] == 0
    assert ledger["simplified_transfers"] == []
    assert simplify_debts({1: 0, 2: 0, 3: 0}) == []


def test_dashboard_api_summary_auth_and_totals(client, users):
    from tests.conftest import login_as
    assert client.get("/dashboard/api/summary", follow_redirects=False).status_code == 302

    login_as(client, "alice@test.com")
    res = client.get("/dashboard/api/summary")
    assert res.status_code == 200
    body = res.get_json()
    assert "net_balance_paise" in body and "group_count" in body


def test_balances_api_overview(client, users):
    from tests.conftest import login_as
    assert client.get("/balances/api/overview", follow_redirects=False).status_code == 302

    login_as(client, "bob@test.com")
    res = client.get("/balances/api/overview")
    assert res.status_code == 200
    assert res.get_json()["net_balance_paise"] == 0

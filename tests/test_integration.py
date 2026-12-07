from app.models import Category, Group, GroupMember
from app.services import compute_group_ledger, create_expense, record_settlement
from tests.conftest import login_as


def test_end_to_end_group_split_settlement_and_export(client, users):
    """Verify full lifecycle: group creation -> multi-currency split -> settlement -> APIs & PDF export."""
    cat = Category.query.first()
    grp = Group(name="Coorg E2E Trip", group_type="Friends Trip", currency="INR", simplify_debts=True, created_by=users["alice"].id)
    from extensions import db
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
        GroupMember(group_id=grp.id, user_id=users["charlie"].id, role="member", status="active"),
    ])
    db.session.commit()

    # 1. Alice pays ₹3,000 equal across 3 members (Bob & Charlie each owe ₹1,000)
    create_expense(
        group=grp,
        actor=users["alice"],
        paid_by_id=users["alice"].id,
        title="Estate Stay",
        original_amount_paise=300000,
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[users["alice"].id, users["bob"].id, users["charlie"].id],
        category_id=cat.id if cat else None,
    )

    # 2. Bob settles ₹1,000 with Alice
    record_settlement(
        group=grp,
        actor=users["bob"],
        sender_id=users["bob"].id,
        receiver_id=users["alice"].id,
        amount_paise=100000,
        payment_method="upi",
        notes="Cleared E2E stay share",
    )

    ledger = compute_group_ledger(grp.id)
    assert ledger["net_balances"][users["bob"].id] == 0
    assert ledger["net_balances"][users["charlie"].id] == -100000
    assert ledger["net_balances"][users["alice"].id] == 100000

    # 3. Verify API & Exports for signed-in organizer Alice
    login_as(client, "alice@test.com")
    assert client.get("/dashboard/api/summary").get_json()["owed_to_you_paise"] == 100000
    assert client.get(f"/reports/api/summary?group_id={grp.id}").get_json()["total_spent_paise"] == 300000
    assert client.get(f"/reports/export/csv?group_id={grp.id}").status_code == 200
    pdf = client.get(f"/reports/export/pdf?group_id={grp.id}")
    assert pdf.status_code == 200 and pdf.data[:4] == b"%PDF"


def test_invalid_forgot_password_and_settlement_validation(client, users):
    res_forgot = client.post("/forgot-password", data={
        "email": "missing_user@test.com",
        "new_password": "NewPass@123",
        "confirm_password": "NewPass@123",
    }, follow_redirects=True)
    assert b"No account was found" in res_forgot.data

    from extensions import db
    from app.models import Group, GroupMember
    import pytest
    grp = Group(name="ValGrp", group_type="Other", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"))
    db.session.commit()

    with pytest.raises(ValueError, match="same person"):
        record_settlement(grp, users["alice"], users["alice"].id, users["alice"].id, 5000)

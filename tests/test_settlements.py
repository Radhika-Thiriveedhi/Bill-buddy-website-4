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

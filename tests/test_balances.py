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

from datetime import date
from extensions import db
from app.models import Expense, Group, GroupMember
from tests.conftest import login_as


def test_create_edit_and_delete_expense(client, users):
    grp = Group(name="Flat 4B", group_type="Roommates", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
    ])
    db.session.commit()

    login_as(client, "alice@test.com")
    res = client.post(
        "/expenses/add",
        data={
            "group_id": grp.id,
            "title": "Electricity Bill",
            "amount": "1500.00",
            "currency": "INR",
            "exchange_rate": "1.0000",
            "paid_by": users["alice"].id,
            "category_id": 0,
            "split_type": "equal",
            "expense_date": date.today().isoformat(),
            "participants": [str(users["alice"].id), str(users["bob"].id)],
        },
        follow_redirects=True,

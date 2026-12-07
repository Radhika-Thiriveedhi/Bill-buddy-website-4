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
    )
    assert res.status_code == 200
    exp = Expense.query.filter_by(title="Electricity Bill").first()
    assert exp is not None
    assert exp.amount_paise == 150000
    assert len(exp.splits) == 2

    # Edit expense
    res_edit = client.post(
        f"/expenses/{exp.id}/edit",
        data={
            "group_id": grp.id,
            "title": "Electricity & Water",
            "amount": "2000.00",
            "currency": "INR",
            "exchange_rate": "1.0000",
            "paid_by": users["alice"].id,
            "category_id": 0,
            "split_type": "equal",
            "expense_date": date.today().isoformat(),
            "participants": [str(users["alice"].id), str(users["bob"].id)],
        },
        follow_redirects=True,
    )
    assert res_edit.status_code == 200
    db.session.refresh(exp)
    assert exp.title == "Electricity & Water"
    assert exp.amount_paise == 200000

    # Delete expense
    res_del = client.post(f"/expenses/{exp.id}/delete", follow_redirects=True)
    assert res_del.status_code == 200
    assert Expense.query.filter_by(id=exp.id).first() is None

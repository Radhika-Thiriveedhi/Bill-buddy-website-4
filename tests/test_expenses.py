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


def test_expenses_api_summary_and_group_members_endpoint(client, users):
    grp = Group(name="Sprint Coffee", group_type="Office Team", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
    ])
    db.session.add(
        Expense(
            group_id=grp.id,
            paid_by=users["alice"].id,
            created_by=users["alice"].id,
            title="Pour Over Beans",
            amount_paise=85000,
            original_amount_paise=85000,
            currency="INR",
            exchange_rate="1.0000",
            split_type="equal",
            expense_date=date.today(),
        )
    )
    db.session.commit()

    login_as(client, "alice@test.com")
    res = client.get(f"/expenses/api/summary?group_id={grp.id}")
    assert res.status_code == 200
    assert res.get_json()["expense_count"] == 1
    assert res.get_json()["total_amount_paise"] == 85000

    gm_api = client.get(f"/expenses/api/group/{grp.id}/members")
    assert gm_api.status_code == 200
    assert len(gm_api.get_json()["members"]) == 2

    client.get("/logout", follow_redirects=True)
    login_as(client, "charlie@test.com")
    assert client.get(f"/expenses/api/summary?group_id={grp.id}").status_code == 403


def test_recurring_repeat_report_and_search_filter(client, users):
    from app.models import ActivityLog
    grp = Group(name="Lease Group", group_type="Roommates", currency="INR", created_by=users["alice"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add_all([
        GroupMember(group_id=grp.id, user_id=users["alice"].id, role="organizer", status="active"),
        GroupMember(group_id=grp.id, user_id=users["bob"].id, role="member", status="active"),
    ])
    db.session.commit()

    login_as(client, "alice@test.com")
    client.post(
        "/expenses/add",
        data={
            "group_id": grp.id,
            "title": "Broadband Fiber",
            "amount": "999.00",
            "currency": "INR",
            "exchange_rate": "1.0000",
            "paid_by": users["alice"].id,
            "category_id": 0,
            "split_type": "equal",
            "expense_date": date.today().isoformat(),
            "is_recurring": "y",
            "recurrence_interval": "monthly",
            "participants": [str(users["alice"].id), str(users["bob"].id)],
        },
        follow_redirects=True,
    )
    orig = Expense.query.filter_by(title="Broadband Fiber").first()
    assert orig is not None and orig.is_recurring is True

    rep_res = client.post(f"/expenses/{orig.id}/repeat", follow_redirects=True)
    assert rep_res.status_code == 200
    assert Expense.query.filter_by(group_id=grp.id).count() == 2

    flag_res = client.post(
        f"/expenses/{orig.id}/report",
        data={"reason": "Verify router fee split"},
        follow_redirects=True,
    )
    assert flag_res.status_code == 200
    assert ActivityLog.query.filter_by(entity_id=orig.id, is_reported=True).first() is not None

    search_res = client.get("/expenses/?q=Broadband")
    assert search_res.status_code == 200 and b"Broadband Fiber" in search_res.data

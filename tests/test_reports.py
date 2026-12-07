from extensions import db
from app.models import Category, Group, GroupMember
from app.services import create_expense
from tests.conftest import login_as


def test_reports_csv_and_pdf_exports(client, users):
    cat = Category.query.first()
    grp = Group(name="Family", group_type="Family Expenses", currency="INR", created_by=users["alice"].id)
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
        title="Monthly Internet",
        original_amount_paise=90000,
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[users["alice"].id, users["bob"].id],
        category_id=cat.id if cat else None,
    )

    login_as(client, "alice@test.com")
    r_html = client.get("/reports/")
    assert r_html.status_code == 200
    assert b"Monthly Expense Trend" in r_html.data

    r_csv = client.get(f"/reports/export/csv?group_id={grp.id}")
    assert r_csv.status_code == 200
    assert b"Monthly Internet" in r_csv.data

    r_pdf = client.get(f"/reports/export/pdf?group_id={grp.id}")
    assert r_pdf.status_code == 200
    assert r_pdf.data[:4] == b"%PDF"


def test_reports_and_admin_api_summaries(client, users):
    login_as(client, "alice@test.com")
    rep = client.get("/reports/api/summary")
    assert rep.status_code == 200
    assert "total_spent_paise" in rep.get_json()
    assert client.get("/admin/api/summary").status_code == 403

    client.get("/logout", follow_redirects=True)
    login_as(client, "admin@test.com", "Admin@123")
    adm = client.get("/admin/api/summary")
    assert adm.status_code == 200
    assert adm.get_json()["total_users"] >= 4


def test_monthly_category_reports_and_dashboard_render(client, users):
    login_as(client, "alice@test.com")
    assert client.get("/dashboard").status_code == 200
    assert client.get("/reports/monthly").status_code == 200
    assert client.get("/reports/categories").status_code == 200


def test_build_reports_data_empty_and_year_filtering(app, users):
    from datetime import date
    from app.services.report_service import build_reports_data

    empty_rep = build_reports_data(users["charlie"].id)
    assert empty_rep["total_spent_paise"] == 0
    assert empty_rep["expense_count"] == 0

    current_yr = date.today().year
    grp = Group(name="Annual Audit", group_type="Other", currency="INR", created_by=users["charlie"].id)
    db.session.add(grp)
    db.session.flush()
    db.session.add(GroupMember(group_id=grp.id, user_id=users["charlie"].id, role="organizer", status="active"))
    db.session.commit()

    create_expense(
        group=grp,
        actor=users["charlie"],
        paid_by_id=users["charlie"].id,
        title="Archive Storage",
        original_amount_paise=45000,
        currency="INR",
        exchange_rate="1.0000",
        split_type="equal",
        participant_ids=[users["charlie"].id],
        expense_date=date(current_yr, 6, 15),
    )

    yr_hit = build_reports_data(users["charlie"].id, group_id=grp.id, year=current_yr)
    yr_miss = build_reports_data(users["charlie"].id, group_id=grp.id, year=current_yr - 5)
    assert yr_hit["total_spent_paise"] == 45000
    assert yr_miss["total_spent_paise"] == 0

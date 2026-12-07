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

from flask import Blueprint, render_template
from flask_login import current_user, login_required
from app.models import ActivityLog, Expense, Group, GroupMember, Settlement
from app.services import build_reports_data, get_user_balance_overview

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def home():
    overview = get_user_balance_overview(current_user.id)
    group_ids = [c["group"].id for c in overview["group_cards"]]

    recent_expenses = []
    recent_activity = []
    recent_settlements = []
    pending_invites = (
        GroupMember.query.filter_by(user_id=current_user.id, status="invited")
        .join(Group)
        .all()
    )

    if group_ids:
        recent_expenses = (
            Expense.query.filter(Expense.group_id.in_(group_ids))
            .order_by(Expense.expense_date.desc(), Expense.id.desc())

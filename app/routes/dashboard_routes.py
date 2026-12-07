from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required
from app.models import ActivityLog, Expense, Group, GroupMember, Settlement
from app.services import build_reports_data, get_user_balance_overview

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def home():
    """Render personalized dashboard overview with recent expenses, invites, and charts."""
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
            .limit(6)
            .all()
        )
        recent_settlements = (
            Settlement.query.filter(Settlement.group_id.in_(group_ids))
            .order_by(Settlement.settlement_date.desc(), Settlement.id.desc())
            .limit(5)
            .all()
        )
        recent_activity = (
            ActivityLog.query.filter(ActivityLog.group_id.in_(group_ids))
            .order_by(ActivityLog.created_at.desc())
            .limit(8)
            .all()
        )

    chart_data = build_reports_data(current_user.id)

    return render_template(
        "dashboard/dashboard.html",
        overview=overview,
        recent_expenses=recent_expenses,
        recent_settlements=recent_settlements,
        recent_activity=recent_activity,
        pending_invites=pending_invites,
        chart_data=chart_data,
    )


@dashboard_bp.route("/dashboard/api/summary")
@login_required
def api_summary():
    """Return authenticated member balance overview and group count as JSON."""
    overview = get_user_balance_overview(current_user.id)
    return jsonify({
        "group_count": len(overview["group_cards"]),
        "total_group_expenses_paise": overview["total_group_expenses_paise"],
        "owed_to_you_paise": overview["owed_to_you_paise"],
        "you_owe_paise": overview["you_owe_paise"],
        "net_balance_paise": overview["net_balance_paise"],
    })

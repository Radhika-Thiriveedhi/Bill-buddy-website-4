from datetime import datetime, timedelta, timezone
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from extensions import db
from app.models import ActivityLog, Expense, Group, Settlement, User
from app.services import log_activity
from app.utils import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@admin_required
def dashboard():
    thirty_days_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=30)
    active_user_ids = {
        row[0]
        for row in db.session.query(ActivityLog.user_id)
        .filter(ActivityLog.created_at >= thirty_days_ago)
        .distinct()
        .all()
    }
    stats = {
        "total_users": User.query.count(),
        "active_users": max(len(active_user_ids), User.query.filter_by(is_active=True).count()),
        "total_groups": Group.query.count(),
        "total_expenses": Expense.query.count(),
        "total_expense_volume_paise": db.session.query(
            db.func.coalesce(db.func.sum(Expense.amount_paise), 0)
        ).scalar(),
        "total_settlements": Settlement.query.count(),
        "open_reports": ActivityLog.query.filter_by(is_reported=True, report_resolved=False).count(),
    }

    users = User.query.order_by(User.created_at.desc()).all()
    groups = Group.query.order_by(Group.created_at.desc()).all()
    reported_logs = (
        ActivityLog.query.filter_by(is_reported=True)
        .order_by(ActivityLog.report_resolved.asc(), ActivityLog.created_at.desc())
        .all()
    )
    recent_logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(25).all()

    return render_template(
        "dashboard/admin_dashboard.html",
        stats=stats,
        users=users,
        groups=groups,
        reported_logs=reported_logs,
        recent_logs=recent_logs,
    )


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user_active(user_id):
    user = db.session.get(User, user_id)
    if not user:
        flash("User not found.", "warning")
        return redirect(url_for("admin.dashboard"))
    if user.id == current_user.id:

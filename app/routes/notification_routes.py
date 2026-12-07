from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from app.models import GroupMember, Notification
from app.services import mark_all_read, mark_notification_read

notification_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notification_bp.route("/")
@login_required
def list_notifications():
    items = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.is_read.asc(), Notification.created_at.desc())
        .limit(80)
        .all()
    )
    pending_invites = GroupMember.query.filter_by(user_id=current_user.id, status="invited").all()
    return render_template(

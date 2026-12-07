from flask import Blueprint, flash, jsonify, redirect, render_template, url_for
from flask_login import current_user, login_required
from app.models import GroupMember, Notification
from app.services import get_unread_count, mark_all_read, mark_notification_read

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
        "notifications/notifications.html",
        notifications=items,
        pending_invites=pending_invites,
    )


@notification_bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def read_one(notification_id):
    mark_notification_read(notification_id, current_user.id)
    return redirect(url_for("notifications.list_notifications"))


@notification_bp.route("/read-all", methods=["POST"])
@login_required
def read_all():
    count = mark_all_read(current_user.id)
    flash(f"Marked {count} notification(s) as read.", "info")
    return redirect(url_for("notifications.list_notifications"))


@notification_bp.route("/api/unread-count")
@login_required
def api_unread_count():
    """Return unread notification count for authenticated user as JSON."""
    return jsonify({"unread_count": get_unread_count(current_user.id)})

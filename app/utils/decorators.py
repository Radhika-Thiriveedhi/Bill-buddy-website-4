from functools import wraps
from flask import abort
from flask_login import current_user, login_required
from extensions import db
from app.models import Group, GroupMember


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return fn(*args, **kwargs)

    return wrapper


def get_group_or_404(group_id: int) -> Group:
    group = db.session.get(Group, group_id)
    if not group:
        abort(404)
    return group


def require_group_member(group_id: int) -> tuple[Group, GroupMember]:
    group = get_group_or_404(group_id)
    if current_user.is_admin:
        member = group.get_member(current_user.id)
        if member:
            return group, member
        # Admins can inspect groups if needed, but if a route explicitly requires membership,
        # let non-member non-admins get 403.
        abort(403)
    member = group.get_member(current_user.id)
    if not member:
        abort(403)
    return group, member


def require_group_organizer(group_id: int) -> tuple[Group, GroupMember]:
    group, member = require_group_member(group_id)
    if member.role != "organizer" and not current_user.is_admin:
        abort(403)
    return group, member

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

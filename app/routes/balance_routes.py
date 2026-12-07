from flask import Blueprint, render_template
from flask_login import current_user, login_required
from app.services import compute_group_ledger, get_user_balance_overview
from app.utils import require_group_member

balance_bp = Blueprint("balances", __name__, url_prefix="/balances")


@balance_bp.route("/")
@login_required
def balances():
    overview = get_user_balance_overview(current_user.id)
    return render_template("balances/balances.html", overview=overview)


@balance_bp.route("/me")
@login_required
def my_balances():
    overview = get_user_balance_overview(current_user.id)
    return render_template("balances/my_balances.html", overview=overview)


@balance_bp.route("/group/<int:group_id>")
@login_required
def group_balances(group_id):
    group, membership = require_group_member(group_id)
    ledger = compute_group_ledger(group_id)
    return render_template(
        "balances/group_balances.html",
        group=group,
        membership=membership,
        ledger=ledger,
    )

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from extensions import db
from app.forms import SettlementForm
from app.models import Group, GroupMember, Settlement, User
from app.services import compute_group_ledger, record_settlement, send_payment_reminder
from app.utils import require_group_member, to_paise

settlement_bp = Blueprint("settlements", __name__, url_prefix="/settlements")


def _get_active_groups(user_id: int) -> list[Group]:
    return (
        Group.query.join(GroupMember)
        .filter(
            GroupMember.user_id == user_id,
            GroupMember.status == "active",
            Group.is_archived.is_(False),
        )
        .order_by(Group.name.asc())
        .all()
    )


def _populate_settlement_choices(form: SettlementForm, groups: list[Group], selected_group: Group):
    form.group_id.choices = [(g.id, f"{g.name} ({g.currency})") for g in groups]
    members = sorted([gm.user for gm in selected_group.active_members()], key=lambda u: u.name.lower())
    member_choices = [(u.id, u.name) for u in members]
    form.sender_id.choices = member_choices
    form.receiver_id.choices = member_choices


@settlement_bp.route("/")
@login_required
def list_settlements():
    groups = _get_active_groups(current_user.id)
    group_ids = [g.id for g in groups]
    filter_group_id = request.args.get("group_id", type=int)

    query = (
        Settlement.query.filter(Settlement.group_id.in_(group_ids))
        if group_ids
        else Settlement.query.filter(False)
    )
    if filter_group_id and filter_group_id in group_ids:
        query = query.filter(Settlement.group_id == filter_group_id)

    settlements = query.order_by(Settlement.settlement_date.desc(), Settlement.id.desc()).all()

    suggested = []
    for g in groups:
        if filter_group_id and g.id != filter_group_id:
            continue
        ledger = compute_group_ledger(g.id)
        for tr in ledger.get("active_transfers", []):
            suggested.append({"group": g, **tr})

    return render_template(
        "settlements/settlements.html",
        settlements=settlements,
        groups=groups,
        filter_group_id=filter_group_id,
        suggested=suggested,
    )


@settlement_bp.route("/record", methods=["GET", "POST"])
@login_required
def record_settlement_view():
    groups = _get_active_groups(current_user.id)
    if not groups:
        flash("Join or create a group before recording a settlement.", "info")
        return redirect(url_for("groups.create_group"))

    pre_group_id = request.values.get("group_id", type=int) or groups[0].id
    selected_group = next((g for g in groups if g.id == pre_group_id), groups[0])


from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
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

    form = SettlementForm(group_id=selected_group.id)
    _populate_settlement_choices(form, groups, selected_group)

    if request.method == "GET":
        if request.args.get("sender_id", type=int):
            form.sender_id.data = request.args.get("sender_id", type=int)
        else:
            form.sender_id.data = current_user.id
        if request.args.get("receiver_id", type=int):
            form.receiver_id.data = request.args.get("receiver_id", type=int)
        if request.args.get("amount"):
            try:
                form.amount.data = float(request.args.get("amount"))
            except ValueError:
                pass

    if form.validate_on_submit():
        selected_group, _ = require_group_member(form.group_id.data)
        _populate_settlement_choices(form, groups, selected_group)
        try:
            amt_paise = to_paise(form.amount.data)
            settlement = record_settlement(
                group=selected_group,
                actor=current_user,
                sender_id=form.sender_id.data,
                receiver_id=form.receiver_id.data,
                amount_paise=amt_paise,
                payment_method=form.payment_method.data,
                settlement_date=form.settlement_date.data,
                notes=form.notes.data,
            )
            flash("Settlement recorded and balances updated.", "success")
            return redirect(url_for("settlements.settlement_details", settlement_id=settlement.id))
        except ValueError as exc:
            flash(str(exc), "danger")

    ledger = compute_group_ledger(selected_group.id)
    return render_template(
        "settlements/record_settlement.html",
        form=form,
        groups=groups,
        selected_group=selected_group,
        suggested=ledger.get("active_transfers", []),
    )


@settlement_bp.route("/<int:settlement_id>")
@login_required
def settlement_details(settlement_id):
    settlement = db.session.get(Settlement, settlement_id)
    if not settlement:
        abort(404)
    group, membership = require_group_member(settlement.group_id)
    return render_template(
        "settlements/settlement_details.html",
        settlement=settlement,
        group=group,
        membership=membership,
    )


@settlement_bp.route("/remind", methods=["POST"])
@login_required
def remind_member():
    group_id = request.form.get("group_id", type=int)
    debtor_id = request.form.get("debtor_id", type=int)
    amount_paise = request.form.get("amount_paise", type=int) or 0
    group, _ = require_group_member(group_id)
    debtor = db.session.get(User, debtor_id)
    if not debtor or not group.get_member(debtor.id):
        flash("Member not found in this group.", "warning")
        return redirect(url_for("balances.balances"))
    if amount_paise <= 0:
        flash("No positive balance to remind about.", "info")
        return redirect(url_for("balances.group_balances", group_id=group.id))
    send_payment_reminder(group, current_user, debtor, amount_paise)
    flash(f"Payment reminder sent to {debtor.name}.", "success")
    return redirect(request.referrer or url_for("balances.group_balances", group_id=group.id))


@settlement_bp.route("/api/overview")
@login_required
def api_settlements_overview():
    """Return JSON settlement metrics and pending transfer counts for accessible groups."""
    group_id = request.args.get("group_id", type=int)
    if group_id:
        require_group_member(group_id)
        target_ids = [group_id]
    else:
        target_ids = [g.id for g in _get_active_groups(current_user.id)]

    settlements = Settlement.query.filter(Settlement.group_id.in_(target_ids)).all() if target_ids else []
    total_settled_paise = sum(s.amount_paise for s in settlements)
    pending_transfers = 0
    for gid in target_ids:
        ledger = compute_group_ledger(gid)
        pending_transfers += len(ledger.get("active_transfers", []))

    return jsonify({
        "group_id": group_id,
        "settlement_count": len(settlements),
        "total_settled_paise": total_settled_paise,
        "pending_transfer_count": pending_transfers,
    })

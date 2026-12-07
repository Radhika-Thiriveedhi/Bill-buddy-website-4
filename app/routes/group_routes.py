from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from extensions import db
from app.forms import CustomCategoryForm, GroupForm
from app.models import ActivityLog, Category, Expense, Group, GroupMember, Settlement
from app.services import compute_group_ledger, log_activity
from app.utils import from_paise, require_group_member, require_group_organizer, to_paise

group_bp = Blueprint("groups", __name__, url_prefix="/groups")


@group_bp.route("/")
@login_required
def my_groups():
    memberships = (
        GroupMember.query.filter_by(user_id=current_user.id)
        .join(Group)
        .order_by(Group.is_archived.asc(), Group.created_at.desc())
        .all()
    )
    active_cards = []
    invited_cards = []
    archived_cards = []

    for gm in memberships:
        if gm.status == "invited":
            invited_cards.append(gm)
            continue
        if gm.status != "active":
            continue
        ledger = compute_group_ledger(gm.group_id)
        card = {
            "group": gm.group,
            "role": gm.role,
            "member_count": len(gm.group.active_members()),
            "total_expenses_paise": ledger.get("total_expenses_paise", 0),
            "user_net_paise": ledger.get("net_balances", {}).get(current_user.id, 0),
        }
        if gm.group.is_archived:
            archived_cards.append(card)
        else:
            active_cards.append(card)

    return render_template(
        "groups/my_groups.html",
        active_cards=active_cards,
        invited_cards=invited_cards,
        archived_cards=archived_cards,
    )


@group_bp.route("/create", methods=["GET", "POST"])
@login_required
def create_group():
    form = GroupForm(currency=current_user.default_currency)
    if form.validate_on_submit():
        budget_paise = to_paise(form.budget_limit.data) if form.budget_limit.data else None
        group = Group(
            name=form.name.data.strip(),
            group_type=form.group_type.data,
            description=form.description.data.strip() if form.description.data else None,
            currency=form.currency.data,
            budget_limit_paise=budget_paise,
            simplify_debts=form.simplify_debts.data,
            created_by=current_user.id,
        )
        db.session.add(group)
        db.session.flush()

        # Creator becomes the group organizer
        membership = GroupMember(
            group_id=group.id,
            user_id=current_user.id,
            role="organizer",
            status="active",
        )
        db.session.add(membership)
        log_activity(
            user_id=current_user.id,
            group_id=group.id,
            action="Created group",
            details=f"Created '{group.name}' ({group.group_type})",
            entity_type="group",
            entity_id=group.id,
        )
        db.session.commit()
        flash(f"Group '{group.name}' created. You are the Group Organizer.", "success")
        return redirect(url_for("groups.group_details", group_id=group.id))
    return render_template("groups/create_group.html", form=form)


@group_bp.route("/<int:group_id>")
@login_required
def group_details(group_id):
    group, membership = require_group_member(group_id)
    ledger = compute_group_ledger(group_id)
    expenses = (
        Expense.query.filter_by(group_id=group_id)
        .order_by(Expense.expense_date.desc(), Expense.id.desc())
        .all()
    )
    settlements = (
        Settlement.query.filter_by(group_id=group_id)
        .order_by(Settlement.settlement_date.desc(), Settlement.id.desc())
        .all()
    )
    timeline = (
        ActivityLog.query.filter_by(group_id=group_id)
        .order_by(ActivityLog.created_at.desc())

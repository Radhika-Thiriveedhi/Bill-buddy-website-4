from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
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
        .limit(15)
        .all()
    )
    categories = Category.query.filter(
        (Category.is_default.is_(True)) | (Category.group_id == group_id)
    ).all()
    category_form = CustomCategoryForm()

    # Budget progress for current month
    from datetime import date

    today = date.today()
    month_start = today.replace(day=1)
    month_spent_paise = sum(e.amount_paise for e in expenses if e.expense_date >= month_start)
    budget_pct = (
        min(100, round(month_spent_paise / group.budget_limit_paise * 100, 1))
        if group.budget_limit_paise
        else None
    )

    return render_template(
        "groups/group_details.html",
        group=group,
        membership=membership,
        ledger=ledger,
        expenses=expenses,
        settlements=settlements,
        timeline=timeline,
        categories=categories,
        category_form=category_form,
        month_spent_paise=month_spent_paise,
        budget_pct=budget_pct,
    )


@group_bp.route("/<int:group_id>/edit", methods=["GET", "POST"])
@login_required
def edit_group(group_id):
    group, membership = require_group_organizer(group_id)
    form = GroupForm(obj=group)
    if request.method == "GET" and group.budget_limit_paise is not None:
        form.budget_limit.data = from_paise(group.budget_limit_paise)

    if form.validate_on_submit():
        group.name = form.name.data.strip()
        group.group_type = form.group_type.data
        group.description = form.description.data.strip() if form.description.data else None
        group.currency = form.currency.data
        group.budget_limit_paise = to_paise(form.budget_limit.data) if form.budget_limit.data else None
        group.simplify_debts = form.simplify_debts.data
        log_activity(
            user_id=current_user.id,
            group_id=group.id,
            action="Updated group settings",
            details=f"Updated settings for '{group.name}'",
            entity_type="group",
            entity_id=group.id,
        )
        db.session.commit()
        flash("Group settings updated.", "success")
        return redirect(url_for("groups.group_details", group_id=group.id))
    return render_template("groups/edit_group.html", form=form, group=group)


@group_bp.route("/<int:group_id>/archive", methods=["POST"])
@login_required
def toggle_archive(group_id):
    group, _ = require_group_organizer(group_id)
    group.is_archived = not group.is_archived
    state = "Archived" if group.is_archived else "Restored"
    log_activity(
        user_id=current_user.id,
        group_id=group.id,
        action=f"{state} group",
        details=f"{state} '{group.name}'",
        entity_type="group",
        entity_id=group.id,
    )
    db.session.commit()
    flash(f"Group '{group.name}' has been {state.lower()}.", "info")
    return redirect(url_for("groups.my_groups"))


@group_bp.route("/<int:group_id>/categories", methods=["POST"])
@login_required
def add_category(group_id):
    group, _ = require_group_organizer(group_id)
    form = CustomCategoryForm()
    if form.validate_on_submit():
        cat = Category(
            name=form.name.data.strip(),
            icon=form.icon.data,
            color="#1B6B50",
            is_default=False,
            group_id=group.id,
        )
        db.session.add(cat)
        log_activity(
            user_id=current_user.id,
            group_id=group.id,
            action="Added custom category",
            details=f"Created category '{cat.name}'",
            entity_type="group",
            entity_id=group.id,
        )
        db.session.commit()
        flash(f"Category '{cat.name}' added to {group.name}.", "success")
    else:
        flash("Please provide a valid category name.", "warning")
    return redirect(url_for("groups.group_details", group_id=group.id))


@group_bp.route("/api/summary")
@login_required
def api_groups_summary():
    """Return JSON summary of active, invited, and archived groups for the current user."""
    memberships = (
        GroupMember.query.filter_by(user_id=current_user.id)
        .join(Group)
        .order_by(Group.created_at.desc())
        .all()
    )
    active_groups = []
    archived_count = 0
    invited_count = 0
    for gm in memberships:
        if gm.status == "invited":
            invited_count += 1
        elif gm.status == "active":
            if gm.group.is_archived:
                archived_count += 1
            else:
                active_groups.append({
                    "id": gm.group.id,
                    "name": gm.group.name,
                    "currency": gm.group.currency,
                    "role": gm.role,
                    "member_count": len(gm.group.active_members()),
                })
    return jsonify({
        "active_count": len(active_groups),
        "archived_count": archived_count,
        "invited_count": invited_count,
        "groups": active_groups,
    })
